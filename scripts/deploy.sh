#!/usr/bin/env bash
# deploy.sh — single-host, dev + prod dual-instance deploy for EchoValley API.
#
# Stages (each can be invoked separately):
#   check      Probe MariaDB / MinIO / nginx / ssh — read-only.
#   release    Upload API/Admin artifacts and install a Python 3.8 virtualenv.
#   db         Create databases + users (idempotent).
#   mc         Create MinIO buckets + service accounts (idempotent).
#   env        Write /etc/echovalley/api-{dev,prod}.env (chmod 600).
#   nginx      Install /etc/nginx/conf.d/echovalley.conf, then nginx -t and reload.
#   systemd    Install unit files, daemon-reload, enable --now.
#   migrate    Apply versioned SQL migrations to dev and prod.
#   verify     systemctl status, curl /health, dump summary.
#   all        Run check + release + db + mc + env + migrate + nginx + systemd + verify.
#
# Modes:
#   (default)  dry-run. Prints every command it would execute; no writes.
#   --apply    actually run the destructive parts.
#   --domain D required for nginx and env stages (not for db/mc/migrate).
#   --ecs-host H defaults to 8.129.88.195.
#   --ssh-key  K defaults to ~/.ssh/echovalley-ecs-dev.
#   -y         overwrite systemd unit / nginx config when one already exists with
#              different contents.
#
# Sensitive inputs are read interactively (never via --flag, to avoid shell
# history / ps leakage): MySQL root password, MinIO admin password.
#
# Generated keys (printed ONCE on first run, then never shown again):
#   * SECRET_KEY, JWT_SECRET_KEY (per env file, dev / prod different)
#   * ADMIN_PASSWORD (default admin user, prod)
#   * DB_PASSWORD (dev / prod MySQL users)
#   * MinIO access/secret for four service accounts:
#       dev-readonly, dev-write, prod-readonly, prod-write
#
# The script writes the per-env files with chmod 600.
#
# Exit codes:
#   0  full success
#   1  fatal error (cannot recover without operator)
#   2  partial failure (some stage failed but next stages still possible)

set -euo pipefail

# -------- defaults --------

ECS_HOST="${ECS_HOST:-8.129.88.195}"
SSH_KEY="${SSH_KEY:-$HOME/.ssh/echovalley-ecs-dev}"
SSH_USER="${SSH_USER:-root}"
SSH_PORT="${SSH_PORT:-22}"
DOMAIN=""

DB_USER_DEV="echovalley_dev"
DB_USER_PROD="echovalley_prod"
DB_NAME_DEV="echovalley_dev"
DB_NAME_PROD="echovalley_prod"

BUCKET_DEV="echovalley-dev"
BUCKET_PROD="echovalley-prod"

MINIO_API_USER_DEV_WRITE="echovalley-dev-write"
MINIO_API_USER_DEV_READ="echovalley-dev-readonly"
MINIO_API_USER_PROD_WRITE="echovalley-prod-write"
MINIO_API_USER_PROD_READ="echovalley-prod-readonly"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
API_SOURCE="$(cd "${SCRIPT_DIR}/.." && pwd)"
ADMIN_SOURCE="$(cd "${API_SOURCE}/../echovalley-admin" 2>/dev/null && pwd || true)"
API_BIN="/opt/echovalley/api"
API_VENV="${API_BIN}/.venv"

APPLY=0
FORCE_STAGE=""
PRINT_SECRETS=0
OVERWRITE_CONFIG=0

STAGE_TRACE=()
GENERATED_SECRETS=""

# Generated credentials shared across stages in one invocation.
DB_PWD_DEV=""
DB_PWD_PROD=""
MINIO_DEV_W_KEY=""
MINIO_DEV_W_SEC=""
MINIO_DEV_R_KEY=""
MINIO_DEV_R_SEC=""
MINIO_PROD_W_KEY=""
MINIO_PROD_W_SEC=""
MINIO_PROD_R_KEY=""
MINIO_PROD_R_SEC=""
DEV_SECRET=""
DEV_JWT=""
DEV_ADMIN_PWD=""
PROD_SECRET=""
PROD_JWT=""
PROD_ADMIN_PWD=""

# -------- arg parsing --------

usage() {
    cat <<USAGE
usage: $0 [--apply] [--domain D] [--ecs-host H] [--ssh-key K]
           [--ssh-user U] [--print-secrets] [--force-stage=NAME]
           [-y] [stage]

stages: check | release | db | mc | env | nginx | systemd | migrate | verify | all

default mode is dry-run (prints commands without executing). pass
--apply to actually run the destructive parts.
USAGE
}

while [[ $# -gt 0 ]]; do
    case "$1" in
        --apply) APPLY=1 ;;
        --domain) DOMAIN="$2"; shift ;;
        --ecs-host) ECS_HOST="$2"; shift ;;
        --ssh-key) SSH_KEY="$2"; shift ;;
        --ssh-user) SSH_USER="$2"; shift ;;
        --print-secrets) PRINT_SECRETS=1 ;;
        --force-stage=*) FORCE_STAGE="${1#*=}" ;;
        -y) OVERWRITE_CONFIG=1 ;;
        -h|--help) usage; exit 0 ;;
        check|release|db|mc|env|nginx|systemd|migrate|verify|all) STAGE_TRACE+=("$1") ;;
        *) echo "unknown arg: $1" >&2; usage; exit 1 ;;
    esac
    shift
done

[[ ${#STAGE_TRACE[@]} -eq 0 ]] && STAGE_TRACE=("all")

# -------- helpers --------

log() { printf '[%s] %s\n' "$(date '+%H:%M:%S')" "$*" >&2; }

run_ssh() {
    local label="$1"; shift
    log "ssh@${ECS_HOST} :: $label"
    if [[ "$APPLY" -eq 1 ]]; then
        ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            -o ConnectTimeout=10 \
            "${SSH_USER}@${ECS_HOST}" "$@"
    else
        log "  (dry-run) ssh $*"
    fi
}

# -------- release stage --------

stage_release() {
    log "== stage: release =="
    local api_archive admin_archive
    api_archive=$(mktemp -t echovalley-api)
    admin_archive=$(mktemp -t echovalley-admin)

    tar -C "$API_SOURCE" \
        --exclude='.git' --exclude='.venv' --exclude='.env*' --exclude='__pycache__' \
        --exclude='.pytest_cache' --exclude='.omc' -czf "$api_archive" .

    if [[ -z "$ADMIN_SOURCE" || ! -f "$ADMIN_SOURCE/package.json" ]]; then
        log "ERROR: admin repository not found next to API repository"
        rm -f "$api_archive" "$admin_archive"
        return 1
    fi
    if [[ ! -f "$ADMIN_SOURCE/dist/index.html" ]]; then
        log "ERROR: admin dist missing; run npm run build in $ADMIN_SOURCE first"
        rm -f "$api_archive" "$admin_archive"
        return 1
    fi
    tar -C "$ADMIN_SOURCE/dist" -czf "$admin_archive" .

    if [[ "$APPLY" -eq 1 ]]; then
        push_file "$api_archive" /tmp/echovalley-api.tar.gz 0600
        push_file "$admin_archive" /tmp/echovalley-admin.tar.gz 0600
        run_ssh "install release" \
            "set -e; id echovalley >/dev/null 2>&1 || useradd --system --home /opt/echovalley --shell /sbin/nologin echovalley; command -v python3.8 >/dev/null || { dnf module enable -y python38; dnf install -y python38 python38-pip; }; mkdir -p $API_BIN /opt/echovalley/admin-dist/admin; tar -xzf /tmp/echovalley-api.tar.gz -C $API_BIN; tar -xzf /tmp/echovalley-admin.tar.gz -C /opt/echovalley/admin-dist/admin; python3.8 -m venv --clear $API_VENV; $API_VENV/bin/python -m pip install --upgrade pip; $API_VENV/bin/python -m pip install -r $API_BIN/requirements.txt; chown -R echovalley:echovalley /opt/echovalley; rm -f /tmp/echovalley-api.tar.gz /tmp/echovalley-admin.tar.gz"
    else
        log "  (dry-run) would upload API source and pre-built admin dist"
    fi
    rm -f "$api_archive" "$admin_archive"
    log "== release done =="
}

push_file() {
    local local_path="$1"
    local remote_path="$2"
    local mode="${3:-0644}"
    log "scp :: $local_path -> ${ECS_HOST}:$remote_path (mode $mode)"
    if [[ "$APPLY" -eq 1 ]]; then
        ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "${SSH_USER}@${ECS_HOST}" "mkdir -p \"\$(dirname \"$remote_path\")\""
        scp -i "$SSH_KEY" -P "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "$local_path" "${SSH_USER}@${ECS_HOST}:$remote_path"
        ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "${SSH_USER}@${ECS_HOST}" "chmod $mode \"$remote_path\""
    fi
}

read_secret() {
    local label="$1"
    local value
    read -rs -p "$label: " value < /dev/tty
    echo
    log "  (received $label)"
    printf '%s' "$value"
}

gen_secret() {
    openssl rand -base64 48
}

mark_stage() {
    local stage="$1"
    if [[ "$APPLY" -eq 1 ]]; then
        run_ssh "mark stage $stage" "echo \"$stage=done\" >> /var/lib/echovalley-deploy.state"
    fi
}

stage_done() {
    local stage="$1"
    [[ -n "$FORCE_STAGE" ]] && [[ "$FORCE_STAGE" == "$stage" ]] && return 1
    if [[ "$APPLY" -eq 0 ]]; then
        return 1
    fi
    ssh -i "$SSH_KEY" -p "$SSH_PORT" \
        -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
        "${SSH_USER}@${ECS_HOST}" \
        "test -f /var/lib/echovalley-deploy.state && grep -q \"^${stage}=done\$\" /var/lib/echovalley-deploy.state" 2>/dev/null
}

# -------- check stage --------

stage_check() {
    log "== stage: check =="

    if ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            -o ConnectTimeout=10 -o BatchMode=yes \
            "${SSH_USER}@${ECS_HOST}" true 2>/dev/null; then
        local kernel
        kernel=$(ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "${SSH_USER}@${ECS_HOST}" 'uname -r')
        log "  ssh: OK (kernel $kernel)"
    else
        log "  ssh: FAIL — cannot reach ${SSH_USER}@${ECS_HOST}:${SSH_PORT}"
        return 1
    fi

    local os
    os=$(ssh -i "$SSH_KEY" -p "$SSH_PORT" \
        -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
        "${SSH_USER}@${ECS_HOST}" \
        'awk -F= "/^NAME/{print \$2; exit}" /etc/os-release 2>/dev/null')
    log "  os: ${os:-unknown}"

    run_ssh "mysql client check" \
        "command -v mysql >/dev/null && mysql --version || echo 'missing mysql client'"

    run_ssh "mc check" \
        "command -v mc >/dev/null && mc --version || echo 'missing mc'"

    run_ssh "nginx check" "nginx -v 2>&1 || echo 'nginx not installed'"

    run_ssh "api repo present" "[ -d $API_BIN ] && echo present || echo missing"

    if [[ -n "$DOMAIN" ]]; then
        run_ssh "tls cert present" \
            "ls -la /etc/nginx/ssl/${DOMAIN}.crt /etc/nginx/ssl/${DOMAIN}.key 2>/dev/null || echo 'no tls cert at /etc/nginx/ssl/${DOMAIN}.{crt,key}'"
    fi

    log "== check done =="
}

# -------- db stage --------

stage_db() {
    log "== stage: db =="
    if stage_done db; then
        log "  already done; skipping (use --force-stage=db to re-run)"
        return 0
    fi

    run_ssh "install mysql client" \
        "command -v mysql >/dev/null || dnf install -y mysql"

    if [[ "$APPLY" -eq 0 ]]; then
        log "  (dry-run) will prompt for MySQL root password interactively"
        return 0
    fi

    local MYSQL_ROOT_PWD
    MYSQL_ROOT_PWD=$(read_secret "MySQL root password")

    if ! MYSQL_PWD="$MYSQL_ROOT_PWD" run_ssh "mysql ping" \
        "MYSQL_PWD='$MYSQL_ROOT_PWD' mysql -uroot -e 'SELECT 1'"; then
        log "  MySQL ping failed; check credentials"
        return 1
    fi

    DB_PWD_DEV=$(gen_secret | head -c 32)
    DB_PWD_PROD=$(gen_secret | head -c 32)

    local sql
    sql=$(cat <<EOF
CREATE DATABASE IF NOT EXISTS \`$DB_NAME_DEV\`  DEFAULT CHARACTER SET utf8mb4;
CREATE DATABASE IF NOT EXISTS \`$DB_NAME_PROD\` DEFAULT CHARACTER SET utf8mb4;
CREATE USER IF NOT EXISTS '$DB_USER_DEV'@'localhost'  IDENTIFIED BY '$DB_PWD_DEV';
CREATE USER IF NOT EXISTS '$DB_USER_PROD'@'localhost' IDENTIFIED BY '$DB_PWD_PROD';
ALTER USER '$DB_USER_DEV'@'localhost' IDENTIFIED BY '$DB_PWD_DEV';
ALTER USER '$DB_USER_PROD'@'localhost' IDENTIFIED BY '$DB_PWD_PROD';
GRANT ALL ON \`$DB_NAME_DEV\`.*  TO '$DB_USER_DEV'@'localhost';
GRANT ALL ON \`$DB_NAME_PROD\`.* TO '$DB_USER_PROD'@'localhost';
FLUSH PRIVILEGES;
EOF
)

    GENERATED_SECRETS+=$'\n'"=== DB user passwords ==="$'\n'
    GENERATED_SECRETS+="  ${DB_USER_DEV}:  ${DB_PWD_DEV}"$'\n'
    GENERATED_SECRETS+="  ${DB_USER_PROD}: ${DB_PWD_PROD}"$'\n'

    run_ssh "create databases + users" \
        "MYSQL_PWD='$MYSQL_ROOT_PWD' mysql -uroot <<<\"$sql\""

    mark_stage db
    log "== db done =="
}

# -------- mc stage (MinIO) --------

stage_mc() {
    log "== stage: mc =="
    if stage_done mc; then
        log "  already done; skipping"
        return 0
    fi

    run_ssh "install mc if missing" \
        "command -v mc >/dev/null || (curl -sO https://dl.min.io/client/mc/release/linux-amd64/mc && install -m 0755 mc /usr/local/bin/mc && rm -f mc)"

    if [[ "$APPLY" -eq 0 ]]; then
        log "  (dry-run) will prompt for MinIO admin credentials, create buckets + service accounts"
        return 0
    fi

    local MINIO_ADMIN MINIO_PWD MINIO_ENDPOINT
    read -rp "MinIO admin username: " MINIO_ADMIN; echo
    MINIO_PWD=$(read_secret "MinIO admin password")
    read -rp "MinIO endpoint URL (e.g. http://127.0.0.1:9000): " MINIO_ENDPOINT; echo

    log "  aliasing local mc -> ${MINIO_ENDPOINT}"
    run_ssh "mc alias set local" \
        "mc alias set local $MINIO_ENDPOINT '$MINIO_ADMIN' '$MINIO_PWD'"

    run_ssh "create buckets" \
        "mc mb --ignore-existing local/$BUCKET_DEV && mc mb --ignore-existing local/$BUCKET_PROD"

    local policies_dir="/etc/echovalley/minio-policies"
    run_ssh "create policies dir" "mkdir -p $policies_dir"

    run_ssh "write dev-write policy" "cat > $policies_dir/dev-write.json" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": ["s3:*"], "Resource": ["arn:aws:s3:::$BUCKET_DEV", "arn:aws:s3:::$BUCKET_DEV/*"]}]
}
EOF

    run_ssh "write dev-readonly policy" "cat > $policies_dir/dev-readonly.json" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": ["s3:Get*", "s3:List*"], "Resource": ["arn:aws:s3:::$BUCKET_DEV", "arn:aws:s3:::$BUCKET_DEV/*"]}]
}
EOF

    run_ssh "write prod-write policy" "cat > $policies_dir/prod-write.json" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": ["s3:*"], "Resource": ["arn:aws:s3:::$BUCKET_PROD", "arn:aws:s3:::$BUCKET_PROD/*"]}]
}
EOF

    run_ssh "write prod-readonly policy" "cat > $policies_dir/prod-readonly.json" <<EOF
{
  "Version": "2012-10-17",
  "Statement": [{"Effect": "Allow", "Action": ["s3:Get*", "s3:List*"], "Resource": ["arn:aws:s3:::$BUCKET_PROD", "arn:aws:s3:::$BUCKET_PROD/*"]}]
}
EOF

    run_ssh "import policies" \
        "for p in dev-write dev-readonly prod-write prod-readonly; do
             mc admin policy info local \${p}-policy >/dev/null 2>&1 || mc admin policy create local \${p}-policy $policies_dir/\${p}.json
         done"

    for user in "$MINIO_API_USER_DEV_WRITE" "$MINIO_API_USER_DEV_READ" "$MINIO_API_USER_PROD_WRITE" "$MINIO_API_USER_PROD_READ"; do
        run_ssh "ensure user $user" \
            "mc admin user info local '$user' >/dev/null 2>&1 || mc admin user add local '$user' 'placeholder-set-via-svcacct'"
    done

    local user policy_label ak_var sk_var
    for user in "$MINIO_API_USER_DEV_WRITE" "$MINIO_API_USER_DEV_READ" "$MINIO_API_USER_PROD_WRITE" "$MINIO_API_USER_PROD_READ"; do
        case "$user" in
            *dev-write)   policy_label="dev-write-policy";   ak_var="MINIO_DEV_W_KEY";   sk_var="MINIO_DEV_W_SEC" ;;
            *dev-readonly) policy_label="dev-readonly-policy"; ak_var="MINIO_DEV_R_KEY";   sk_var="MINIO_DEV_R_SEC" ;;
            *prod-write)  policy_label="prod-write-policy";  ak_var="MINIO_PROD_W_KEY";  sk_var="MINIO_PROD_W_SEC" ;;
            *prod-readonly) policy_label="prod-readonly-policy"; ak_var="MINIO_PROD_R_KEY"; sk_var="MINIO_PROD_R_SEC" ;;
        esac

        local existing
        existing=$(ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "${SSH_USER}@${ECS_HOST}" \
            "mc admin user svcacct ls local '$user' --json 2>/dev/null | head -n1 || true")
        if [[ -z "$existing" || "$existing" == "null" ]]; then
            local svcc
            svcc=$(ssh -i "$SSH_KEY" -p "$SSH_PORT" \
                -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
                "${SSH_USER}@${ECS_HOST}" \
                "mc admin user svcacct add local '$user' --name '${user}-svc' --policy $policy_label --json 2>&1")
            log "  generated svcacct for $user"
            local ak sk
            ak=$(printf '%s' "$svcc" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('accessKey',''))" 2>/dev/null || echo "")
            sk=$(printf '%s' "$svcc" | python3 -c "import json,sys; d=json.load(sys.stdin); print(d.get('secretKey',''))" 2>/dev/null || echo "")
            if [[ -z "$ak" ]]; then
                log "  ERROR: could not parse access key for $user; please record manually."
                continue
            fi
            case "$ak_var" in
                MINIO_DEV_W_KEY)   MINIO_DEV_W_KEY="$ak";   MINIO_DEV_W_SEC="$sk" ;;
                MINIO_DEV_R_KEY)   MINIO_DEV_R_KEY="$ak";   MINIO_DEV_R_SEC="$sk" ;;
                MINIO_PROD_W_KEY)  MINIO_PROD_W_KEY="$ak";  MINIO_PROD_W_SEC="$sk" ;;
                MINIO_PROD_R_KEY)  MINIO_PROD_R_KEY="$ak";  MINIO_PROD_R_SEC="$sk" ;;
            esac
            GENERATED_SECRETS+=$'\n'"  MINIO ${user} access_key=${ak}"$'\n'
            GENERATED_SECRETS+="                secret_key=${sk}"$'\n'
        else
            log "  svcacct for $user present; not regenerating (use --force-stage=mc to recreate)"
        fi
    done

    mark_stage mc
    log "== mc done =="
}

# -------- env stage --------

stage_env() {
    log "== stage: env =="
    if stage_done env; then
        log "  already done; skipping"
        return 0
    fi
    [[ -z "$DOMAIN" ]] && { log "ERROR: --domain is required for env stage"; return 1; }

    if [[ "$APPLY" -eq 0 ]]; then
        log "  (dry-run) will write /etc/echovalley/api-{dev,prod}.env (chmod 600) with generated SECRET_KEY / JWT_SECRET_KEY / ADMIN_PASSWORD"
        log "  (dry-run) DB and MinIO credentials come from db and mc stages; run those first."
        return 0
    fi

    [[ -z "$DEV_SECRET" ]] && DEV_SECRET=$(gen_secret)
    [[ -z "$PROD_SECRET" ]] && PROD_SECRET=$(gen_secret)
    [[ -z "$DEV_JWT" ]] && DEV_JWT=$(gen_secret)
    [[ -z "$PROD_JWT" ]] && PROD_JWT=$(gen_secret)
    [[ -z "$DEV_ADMIN_PWD" ]] && DEV_ADMIN_PWD=$(gen_secret | head -c 16)
    [[ -z "$PROD_ADMIN_PWD" ]] && PROD_ADMIN_PWD=$(gen_secret | head -c 16)

    GENERATED_SECRETS+=$'\n'"=== API generated secrets (one-time) ==="$'\n'
    GENERATED_SECRETS+="  dev SECRET_KEY=${DEV_SECRET}"$'\n'
    GENERATED_SECRETS+="  dev JWT_SECRET_KEY=${DEV_JWT}"$'\n'
    GENERATED_SECRETS+="  dev ADMIN_PASSWORD=${DEV_ADMIN_PWD}"$'\n'
    GENERATED_SECRETS+="  prod SECRET_KEY=${PROD_SECRET}"$'\n'
    GENERATED_SECRETS+="  prod JWT_SECRET_KEY=${PROD_JWT}"$'\n'
    GENERATED_SECRETS+="  prod ADMIN_PASSWORD=${PROD_ADMIN_PWD}"$'\n'

    if [[ -z "$DB_PWD_DEV" || -z "$DB_PWD_PROD" ]]; then
        log "  DB stage credentials unavailable in this invocation; enter the existing values"
        DB_PWD_DEV=$(read_secret "${DB_USER_DEV} password")
        DB_PWD_PROD=$(read_secret "${DB_USER_PROD} password")
    fi
    if [[ -z "$MINIO_DEV_W_KEY" || -z "$MINIO_PROD_W_KEY" ]]; then
        log "  MinIO stage credentials unavailable in this invocation; enter the existing write service accounts"
        read -rp "Development MinIO access key: " MINIO_DEV_W_KEY
        MINIO_DEV_W_SEC=$(read_secret "Development MinIO secret key")
        read -rp "Production MinIO access key: " MINIO_PROD_W_KEY
        MINIO_PROD_W_SEC=$(read_secret "Production MinIO secret key")
    fi

    local dev_env_content prod_env_content
    dev_env_content=$(cat <<EOF
APP_ENV=development

DATABASE_URL=mysql+pymysql://${DB_USER_DEV}:${DB_PWD_DEV}@127.0.0.1:3306/${DB_NAME_DEV}?charset=utf8mb4

MINIO_ENDPOINT=127.0.0.1:9000
MINIO_PUBLIC_ENDPOINT=https://${DOMAIN}
MINIO_ACCESS_KEY=${MINIO_DEV_W_KEY}
MINIO_SECRET_KEY=${MINIO_DEV_W_SEC}
MINIO_SECURE=False
MINIO_BUCKET_NAME=${BUCKET_DEV}
MINIO_REGION=us-east-1

SECRET_KEY=${DEV_SECRET}
JWT_SECRET_KEY=${DEV_JWT}

TTS_PROVIDER=minimax

DEBUG=true
INIT_MOCK_DATA=true

CORS_ORIGINS=https://${DOMAIN},http://localhost:3000,http://127.0.0.1:3000
ADMIN_USERNAME=admin
ADMIN_PASSWORD=${DEV_ADMIN_PWD}
EOF
)

    prod_env_content=$(cat <<EOF
APP_ENV=production

DATABASE_URL=mysql+pymysql://${DB_USER_PROD}:${DB_PWD_PROD}@127.0.0.1:3306/${DB_NAME_PROD}?charset=utf8mb4

MINIO_ENDPOINT=127.0.0.1:9000
MINIO_PUBLIC_ENDPOINT=https://${DOMAIN}
MINIO_ACCESS_KEY=${MINIO_PROD_W_KEY}
MINIO_SECRET_KEY=${MINIO_PROD_W_SEC}
MINIO_SECURE=False
MINIO_BUCKET_NAME=${BUCKET_PROD}
MINIO_REGION=us-east-1

SECRET_KEY=${PROD_SECRET}
JWT_SECRET_KEY=${PROD_JWT}

TTS_PROVIDER=minimax

DEBUG=false
INIT_MOCK_DATA=false

CORS_ORIGINS=https://${DOMAIN}
ADMIN_USERNAME=admin
ADMIN_PASSWORD=${PROD_ADMIN_PWD}
EOF
)

    local tmp_dev tmp_prod
    tmp_dev=$(mktemp); printf '%s\n' "$dev_env_content" > "$tmp_dev"
    tmp_prod=$(mktemp); printf '%s\n' "$prod_env_content" > "$tmp_prod"

    push_file "$tmp_dev" "/etc/echovalley/api-dev.env" 0600
    push_file "$tmp_prod" "/etc/echovalley/api-prod.env" 0600

    rm -f "$tmp_dev" "$tmp_prod"

    mark_stage env
    log "== env done =="
}

# -------- nginx stage --------

stage_nginx() {
    log "== stage: nginx =="
    if stage_done nginx; then
        log "  already done; skipping"
        return 0
    fi
    [[ -z "$DOMAIN" ]] && { log "ERROR: --domain required"; return 1; }

    run_ssh "verify tls cert" \
        "test -f /etc/nginx/ssl/${DOMAIN}.crt && test -f /etc/nginx/ssl/${DOMAIN}.key || { echo 'TLS cert missing — scp it first'; exit 1; }"

    local local_conf
    local_conf="$(dirname "$0")/../docs/deployment/echovalley-nginx.conf"
    if [[ ! -f "$local_conf" ]]; then
        log "ERROR: nginx config template not found at $local_conf"
        return 1
    fi

    local remote_path="/etc/nginx/conf.d/echovalley.conf"
    local tmp_conf
    tmp_conf=$(mktemp)
    sed "s/example.com/${DOMAIN}/g" "$local_conf" > "$tmp_conf"

    if [[ "$APPLY" -eq 1 ]]; then
        local exists=0
        if ssh -i "$SSH_KEY" -p "$SSH_PORT" \
            -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
            "${SSH_USER}@${ECS_HOST}" "test -f $remote_path" 2>/dev/null; then
            exists=1
        fi

        if [[ "$exists" -eq 1 ]]; then
            local tmp_remote_diff
            tmp_remote_diff=$(mktemp)
            scp -i "$SSH_KEY" -P "$SSH_PORT" \
                -o IdentitiesOnly=yes -o StrictHostKeyChecking=accept-new \
                "${SSH_USER}@${ECS_HOST}:$remote_path" "$tmp_remote_diff" 2>/dev/null
            if diff -q "$tmp_conf" "$tmp_remote_diff" >/dev/null 2>&1; then
                log "  nginx config unchanged"
            else
                log "  nginx config differs from local template"
                if [[ "$OVERWRITE_CONFIG" -eq 1 ]]; then
                    log "  -y passed, overwriting"
                    push_file "$tmp_conf" "$remote_path" 0644
                else
                    log "  skip overwrite (use -y to overwrite)"
                fi
            fi
            rm -f "$tmp_remote_diff"
        else
            push_file "$tmp_conf" "$remote_path" 0644
        fi
        rm -f "$tmp_conf"

        run_ssh "nginx -t" "nginx -t"
        run_ssh "nginx reload" "nginx -s reload 2>&1 || systemctl reload nginx"
    else
        log "  (dry-run) would push nginx config to /etc/nginx/conf.d/echovalley.conf and reload"
        rm -f "$tmp_conf"
    fi

    mark_stage nginx
    log "== nginx done =="
}

# -------- systemd stage --------

stage_systemd() {
    log "== stage: systemd =="
    if stage_done systemd; then
        log "  already done; skipping"
        return 0
    fi

    local dev_unit prod_unit
    dev_unit="$(dirname "$0")/../docs/deployment/echovalley-api-dev.service"
    prod_unit="$(dirname "$0")/../docs/deployment/echovalley-api-prod.service"

    push_file "$dev_unit" "/etc/systemd/system/echovalley-api-dev.service" 0644
    push_file "$prod_unit" "/etc/systemd/system/echovalley-api-prod.service" 0644

    if [[ "$APPLY" -eq 1 ]]; then
        run_ssh "daemon-reload" "systemctl daemon-reload"
        run_ssh "enable --now dev" "systemctl enable --now echovalley-api-dev.service"
        run_ssh "enable --now prod" "systemctl enable --now echovalley-api-prod.service"
        sleep 2
        run_ssh "status dev" "systemctl is-active echovalley-api-dev.service || true"
        run_ssh "status prod" "systemctl is-active echovalley-api-prod.service || true"
    fi

    mark_stage systemd
    log "== systemd done =="
}

# -------- migrate stage --------

stage_migrate() {
    log "== stage: migrate =="
    if stage_done migrate; then
        log "  already done; skipping"
        return 0
    fi

    run_ssh "migrate dev" \
        "cd $API_BIN && set -a && . /etc/echovalley/api-dev.env && set +a && $API_VENV/bin/python scripts/migrate.py"
    run_ssh "migrate prod" \
        "cd $API_BIN && set -a && . /etc/echovalley/api-prod.env && set +a && $API_VENV/bin/python scripts/migrate.py"

    mark_stage migrate
    log "== migrate done =="
}

# -------- verify stage --------

stage_verify() {
    log "== stage: verify =="

    run_ssh "is-active dev" "systemctl is-active --quiet echovalley-api-dev.service"
    run_ssh "is-active prod" "systemctl is-active --quiet echovalley-api-prod.service"
    run_ssh "curl dev health" "curl --fail --silent --show-error http://127.0.0.1:8001/health >/dev/null"
    run_ssh "curl prod health" "curl --fail --silent --show-error http://127.0.0.1:8002/health >/dev/null"

    log "== verify done =="
}

# -------- dispatcher --------

run_stage() {
    case "$1" in
        check)    stage_check ;;
        release)  stage_release ;;
        db)       stage_db ;;
        mc)       stage_mc ;;
        env)      stage_env ;;
        nginx)    stage_nginx ;;
        systemd)  stage_systemd ;;
        migrate)  stage_migrate ;;
        verify)   stage_verify ;;
        all)
            stage_check || return
            stage_release || return
            stage_db || return
            stage_mc || return
            stage_env || return
            stage_migrate || return
            stage_nginx || return
            stage_systemd || return
            stage_verify || return
            ;;
        *) echo "unknown stage: $1" >&2; return 1 ;;
    esac
}

main() {
    if [[ "$APPLY" -eq 0 ]]; then
        log "DRY-RUN mode (no destructive commands will execute). pass --apply to execute."
    else
        log "APPLY mode"
    fi

    local rc=0
    for stage in "${STAGE_TRACE[@]}"; do
        if ! run_stage "$stage"; then
            log "stage $stage failed"
            rc=2
            break
        fi
    done

    if [[ -n "$GENERATED_SECRETS" ]]; then
        log ""
        log "================================================================"
        log "GENERATED SECRETS (write these down NOW; not re-printable):"
        log "================================================================"
        printf '%s\n' "$GENERATED_SECRETS"
        log "================================================================"
    fi

    log "final rc=$rc"
    return $rc
}

main "$@"
