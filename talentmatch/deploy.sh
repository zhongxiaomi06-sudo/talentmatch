#!/usr/bin/env bash
# TalentMatch · 一键部署
set -e

SERVER="root@47.110.93.137"
REMOTE_DIR="/opt/recruit-bot-v5"
LOCAL_SRC="/Users/ashley/Documents/简历的工作信息/talentmatch"
SSH_KEY="$HOME/.ssh/id_ed25519"
SSH_OPTS="-o StrictHostKeyChecking=no -i $SSH_KEY"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)

echo "🚀 TalentMatch 部署 (${TIMESTAMP}) → ${SERVER}"

# Step 1: 构建前端
if [ -d "$LOCAL_SRC/frontend/react-app" ]; then
    echo "📦 构建前端..."
    cd "$LOCAL_SRC/frontend/react-app"
    npx vite build 2>&1 | tail -3 || echo "⚠️ 前端构建跳过"
fi

# Step 2: 打包后端
echo "📦 打包..."
cd "$LOCAL_SRC"
tar czf "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz" \
  --exclude='__pycache__' --exclude='.venv' --exclude='venv' \
  --exclude='node_modules' --exclude='.git' --exclude='*.bak' \
  --exclude='.DS_Store' --exclude='._*' --exclude='data/chromadb' --exclude='data/sqlite' \
  --exclude='frontend/react-app/node_modules' \
  --exclude='frontend/react-dist' \
  --exclude='AGENTS.md' --exclude='verify.sh' --exclude='conflict-check.sh' --exclude='deploy.sh' \
  --exclude='docs' --exclude='*.tar.gz' \
  . 2>/dev/null

# Step 3: 上传
echo "📤 上传..."
scp $SSH_OPTS "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz" "$SERVER:$REMOTE_DIR/"

# Step 4: 服务器端解压+重启
echo "🔄 部署..."
ssh $SSH_OPTS "$SERVER" "
  cd $REMOTE_DIR
  cp main.py main.py.bak.${TIMESTAMP} 2>/dev/null || true
  tar xzf recruit-deploy-${TIMESTAMP}.tar.gz 2>/dev/null
  find . -type d -name __pycache__ -not -path '*/venv/*' -exec rm -rf {} + 2>/dev/null
  find . -name '*.pyc' -not -path '*/venv/*' -delete 2>/dev/null
  echo "🗄️  Running DB migrations..."
  python3 scripts/migrate_v7_3.py || echo "⚠️  migrate_v7_3 exited with code $?"
  python3 scripts/migrate_v7_4.py || echo "⚠️  migrate_v7_4 exited with code $?"
  systemctl restart recruit-bot
  sleep 2
"

# Step 5: 上传前端（如果构建了）
if [ -d "$LOCAL_SRC/frontend/react-app/dist" ]; then
    echo "🎨 部署前端..."
    rsync -avz --delete -e "ssh $SSH_OPTS" \
      "$LOCAL_SRC/frontend/react-app/dist/" \
      "$SERVER:/opt/talentmatch/frontend/react-dist/" 2>&1 | tail -1
    ssh $SSH_OPTS "$SERVER" "nginx -s reload" 2>/dev/null || true
fi

# Step 6: 验证
echo "✅ 验证..."
HTTP=$(ssh $SSH_OPTS "$SERVER" "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8878/health")
echo "  Health: $HTTP"

rm -f "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz"
echo "🎉 完成"
