#!/usr/bin/env bash
# Run as root on the ECS after the release stage. Secrets never leave the host.
set -euo pipefail

DOMAIN="${1:?usage: bootstrap_remote.sh DOMAIN}"
API_DIR=/opt/echovalley/api
VENV="$API_DIR/.venv"

db_root=$(docker exec mariadb sh -lc 'printf %s "${MARIADB_ROOT_PASSWORD:-${MYSQL_ROOT_PASSWORD:-}}"')
minio_user=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' minio | sed -n 's/^MINIO_ROOT_USER=//p' | head -n1)
minio_password=$(docker inspect -f '{{range .Config.Env}}{{println .}}{{end}}' minio | sed -n 's/^MINIO_ROOT_PASSWORD=//p' | head -n1)
[[ -n "$db_root" && -n "$minio_user" && -n "$minio_password" ]]

dev_db_password=$(openssl rand -hex 24)
prod_db_password=$(openssl rand -hex 24)
dev_secret=$(openssl rand -hex 48)
prod_secret=$(openssl rand -hex 48)
dev_jwt=$(openssl rand -hex 48)
prod_jwt=$(openssl rand -hex 48)
initial_admin_password=$(openssl rand -base64 18 | tr -d '/+=')

sql=$(cat <<SQL
CREATE DATABASE IF NOT EXISTS echovalley_dev DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE DATABASE IF NOT EXISTS echovalley_prod DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'echovalley_dev'@'172.17.0.1' IDENTIFIED BY '${dev_db_password}';
CREATE USER IF NOT EXISTS 'echovalley_prod'@'172.17.0.1' IDENTIFIED BY '${prod_db_password}';
ALTER USER 'echovalley_dev'@'172.17.0.1' IDENTIFIED BY '${dev_db_password}';
ALTER USER 'echovalley_prod'@'172.17.0.1' IDENTIFIED BY '${prod_db_password}';
GRANT ALL ON echovalley_dev.* TO 'echovalley_dev'@'172.17.0.1';
GRANT ALL ON echovalley_prod.* TO 'echovalley_prod'@'172.17.0.1';
FLUSH PRIVILEGES;
SQL
)
docker exec -e MYSQL_PWD="$db_root" mariadb mariadb -uroot -e "$sql"

install -d -m 0700 /etc/echovalley
cat > /etc/echovalley/api-dev.env <<EOF
APP_ENV=development
DATABASE_URL=mysql+pymysql://echovalley_dev:${dev_db_password}@127.0.0.1:3306/echovalley_dev?charset=utf8mb4
MINIO_ENDPOINT=127.0.0.1:9000
MINIO_PUBLIC_ENDPOINT=https://${DOMAIN}
MINIO_ACCESS_KEY=${minio_user}
MINIO_SECRET_KEY=${minio_password}
MINIO_SECURE=false
MINIO_BUCKET_NAME=echovalley-dev
MINIO_REGION=us-east-1
SECRET_KEY=${dev_secret}
JWT_SECRET_KEY=${dev_jwt}
TTS_PROVIDER=minimax
DEBUG=true
INIT_MOCK_DATA=false
CORS_ORIGINS=https://${DOMAIN},http://localhost:3000,http://127.0.0.1:3000
ADMIN_USERNAME=admin
ADMIN_PASSWORD=${initial_admin_password}
EOF
cat > /etc/echovalley/api-prod.env <<EOF
APP_ENV=production
DATABASE_URL=mysql+pymysql://echovalley_prod:${prod_db_password}@127.0.0.1:3306/echovalley_prod?charset=utf8mb4
MINIO_ENDPOINT=127.0.0.1:9000
MINIO_PUBLIC_ENDPOINT=https://${DOMAIN}
MINIO_ACCESS_KEY=${minio_user}
MINIO_SECRET_KEY=${minio_password}
MINIO_SECURE=false
MINIO_BUCKET_NAME=echovalley-prod
MINIO_REGION=us-east-1
SECRET_KEY=${prod_secret}
JWT_SECRET_KEY=${prod_jwt}
TTS_PROVIDER=minimax
DEBUG=false
INIT_MOCK_DATA=false
CORS_ORIGINS=https://${DOMAIN}
ADMIN_USERNAME=admin
ADMIN_PASSWORD=${initial_admin_password}
EOF
chmod 0600 /etc/echovalley/api-dev.env /etc/echovalley/api-prod.env

cd "$API_DIR"
set -a; . /etc/echovalley/api-dev.env; set +a
"$VENV/bin/python" scripts/migrate.py --baseline-through 009_student_answers.sql
set -a; . /etc/echovalley/api-prod.env; set +a
"$VENV/bin/python" scripts/migrate.py
INITIAL_ADMIN_PASSWORD="$initial_admin_password" "$VENV/bin/python" scripts/create_admin.py

cat > /root/echovalley-initial-admin.txt <<EOF
URL=https://${DOMAIN}/admin/
username=admin
password=${initial_admin_password}
EOF
chmod 0600 /root/echovalley-initial-admin.txt
echo "bootstrap complete; initial login stored at /root/echovalley-initial-admin.txt"
