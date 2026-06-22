#!/usr/bin/env bash
#
# Deploy the F1 bot to the Oracle server.
#
# Syncs the application code to the server and restarts the systemd service.
# By default it does NOT touch the server's .env or live database — those are
# managed on the server. Use flags to override.
#
# Usage:
#   ./deploy.sh                 # sync code + restart service
#   ./deploy.sh --env           # also push local .env (overwrites server's)
#   ./deploy.sh --logs          # after deploy, tail the service logs
#   ./deploy.sh --env --logs
#
# Override connection details via env vars if they change:
#   SSH_KEY   path to the private key
#   SSH_HOST  user@host
#
set -euo pipefail

SSH_KEY="${SSH_KEY:-C:\\Users\\karra\\Downloads\\ssh-key-2026-06-18.key}"
SSH_HOST="${SSH_HOST:-ubuntu@92.5.21.50}"
REMOTE_DIR="${REMOTE_DIR:-/home/ubuntu/f1}"
SERVICE="${SERVICE:-f1bot}"

# Move to the repo root (directory of this script) so paths are stable.
cd "$(dirname "$0")"

PUSH_ENV=0
TAIL_LOGS=0
for arg in "$@"; do
  case "$arg" in
    --env)  PUSH_ENV=1 ;;
    --logs) TAIL_LOGS=1 ;;
    *) echo "Unknown option: $arg" >&2; exit 2 ;;
  esac
done

SSH=(ssh -i "$SSH_KEY" -o StrictHostKeyChecking=accept-new "$SSH_HOST")

# Files to send. The live database and caches are deliberately excluded so a
# redeploy never clobbers server-side state (news dedup, race cache, etc.).
TAR_INCLUDE=(bot requirements.txt CLAUDE.md)
[ "$PUSH_ENV" -eq 1 ] && TAR_INCLUDE+=(.env)

echo ">> Syncing code to $SSH_HOST:$REMOTE_DIR"
tar \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='venv' \
  --exclude='.venv' \
  --exclude='.git' \
  --exclude='.claude' \
  -czf - "${TAR_INCLUDE[@]}" \
  | "${SSH[@]}" "mkdir -p '$REMOTE_DIR' && tar -xzf - -C '$REMOTE_DIR'"

echo ">> Installing any new dependencies"
"${SSH[@]}" "cd '$REMOTE_DIR' && ./venv/bin/pip install -q -r requirements.txt"

echo ">> Restarting $SERVICE"
"${SSH[@]}" "sudo systemctl restart '$SERVICE' && sleep 5 && systemctl is-active '$SERVICE'"

echo ">> Deployed. Service status:"
"${SSH[@]}" "sudo systemctl status '$SERVICE' --no-pager | head -6"

if [ "$TAIL_LOGS" -eq 1 ]; then
  echo ">> Tailing logs (Ctrl-C to stop)"
  "${SSH[@]}" "sudo journalctl -u '$SERVICE' -f"
fi
