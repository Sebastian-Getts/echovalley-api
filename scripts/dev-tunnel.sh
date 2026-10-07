#!/usr/bin/env bash
set -euo pipefail

instance_host="8.129.88.195"
instance_user="root"
identity_file="${HOME}/.ssh/echovalley-ecs-dev"
# Keep the SSH control socket out of ~/.ssh — some sandboxes refuse to
# bind Unix sockets under the user's home directory. /tmp is fine.
control_socket="/tmp/echovalley-dev-tunnel.sock"
target="${instance_user}@${instance_host}"

ssh_options=(
  -i "${identity_file}"
  -o IdentitiesOnly=yes
  -o ControlPath="${control_socket}"
)

case "${1:-start}" in
  start)
    if ssh "${ssh_options[@]}" -O check "${target}" >/dev/null 2>&1; then
      echo "EchoValley development tunnel is already running."
      exit 0
    fi
    ssh -f -N -M "${ssh_options[@]}" \
      -o ExitOnForwardFailure=yes \
      -o ServerAliveInterval=30 \
      -o ServerAliveCountMax=3 \
      -L 127.0.0.1:13306:127.0.0.1:3306 \
      -L 127.0.0.1:19000:127.0.0.1:9000 \
      "${target}"
    echo "Tunnel started: MariaDB 127.0.0.1:13306, MinIO 127.0.0.1:19000"
    ;;
  stop)
    ssh "${ssh_options[@]}" -O exit "${target}"
    ;;
  status)
    ssh "${ssh_options[@]}" -O check "${target}"
    ;;
  *)
    echo "Usage: $0 {start|stop|status}" >&2
    exit 2
    ;;
esac
