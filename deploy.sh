#!/bin/bash
set -euo pipefail

DEPLOY_TARGET="root@47.110.93.137"
DEPLOY_DIR="/opt/recruit-bot-v5"
TIMESTAMP=$(date +%Y%m%d-%H%M)
BRANCH=$(git rev-parse --abbrev-ref HEAD 2>/dev/null || echo "unknown")

echo "=== TalentMatch Deploy v$TIMESTAMP ($BRANCH) ==="

# 1. Build frontend
echo "→ Building frontend..."
cd "$(dirname "$0")/frontend/react-app"
npm run build 2>&1 | tail -2
cd "$(dirname "$0")"

# 2. Deploy backend
echo "→ Deploying backend..."
BACKEND_DIRS="main.py app storage bot agents matching pipelines resume_parser job_parser tracking data_collection notify training scripts"
for d in $BACKEND_DIRS; do
  [ -e "$d" ] && rsync -avz --delete --exclude='__pycache__' --exclude='.env' --exclude='venv' --exclude='.venv' \
    "$d" "$DEPLOY_TARGET:$DEPLOY_DIR/" 2>&1 | tail -1
done

# 3. Deploy frontend
echo "→ Deploying frontend dist..."
rsync -avz --delete frontend/react-app/dist/ "$DEPLOY_TARGET:$DEPLOY_DIR/frontend/react-dist/" 2>&1 | tail -2

# 4. Restart
echo "→ Restarting service..."
ssh "$DEPLOY_TARGET" "systemctl restart recruit-bot && sleep 5"

# 5. Health check
echo "→ Health check..."
HEALTH=$(ssh "$DEPLOY_TARGET" "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8878/health" 2>/dev/null || echo "failed")
if [ "$HEALTH" = "200" ]; then
  echo "✅ Deploy OK (HTTP $HEALTH)"
  git tag "deploy-$TIMESTAMP" 2>/dev/null && echo "→ Tagged deploy-$TIMESTAMP" || echo "→ Tag skipped"
else
  echo "❌ Health check failed (HTTP $HEALTH)"
  ssh "$DEPLOY_TARGET" "journalctl -u recruit-bot --no-pager -n 10" 2>/dev/null | tail -5
  exit 1
fi
