#!/usr/bin/env bash
# ==============================================================
# 猎头简历智能解析系统 v6 · 一键部署脚本
# 目标服务器: 47.110.93.137 (阿里云 ECS) → yorkteam.cn
# 使用方法: ./deploy.sh
# 要求: 先在前端目录 npm run build
# ==============================================================
set -e

SERVER="root@47.110.93.137"
REMOTE_DIR="/opt/recruit-bot-v5"
LOCAL_SRC="/Users/ashley/Documents/简历的工作信息/recruit-system"
SSH_KEY="$HOME/.ssh/id_rsa"
for key in "$SSH_KEY" "$HOME/.ssh/id_ed25519"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; done
done
SSH_OPTS="-o StrictHostKeyChecking=no -i $SSH_KEY"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)

echo "🚀 TalentMatch v6 · 部署脚本 (${TIMESTAMP})"

# Step 1: 构建前端
echo ""
echo "📦 Step 1: 构建前端..."
cd $LOCAL_SRC/frontend/react-app
npx vite build 2>&1 | tail -3

# Step 2: 构建后端部署包 (不含 large dirs)
echo ""
echo "📦 Step 2: 打包后端代码..."
cd $LOCAL_SRC
tar czf /tmp/recruit-deploy-${TIMESTAMP}.tar.gz \
  --exclude='__pycache__' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='node_modules' \
  --exclude='.git' \
  --exclude='*.bak' \
  --exclude='*.bak2' \
  --exclude='._*' \
  --exclude='.DS_Store' \
  --exclude='data/chromadb' \
  --exclude='training/*.pkl' \
  --exclude='training/*.csv' \
  --exclude='training/*.json' \
  bot/ matching/ storage/ agents/ app/ pipelines/ resume_parser/ job_parser/ \
  tracking/ notify/ data_collection/ training/ scripts/ tests/ main.py

# Step 3: 上传到服务器
echo ""
echo "📤 Step 3: 上传到服务器..."
scp $SSH_OPTS /tmp/recruit-deploy-${TIMESTAMP}.tar.gz $SERVER:$REMOTE_DIR/
scp $SSH_OPTS -r $LOCAL_SRC/frontend/react-app/dist $SERVER:$REMOTE_DIR/frontend/react-dist.new

# Step 4: 服务器上解压并部署
echo ""
echo "🔄 Step 4: 部署到服务器..."
ssh $SSH_OPTS $SERVER "
  cd $REMOTE_DIR
  
  # 备份旧代码
  [ -f main.py ] && cp main.py main.py.\${TIMESTAMP}.bak || true
  
  # 解压新代码 (保留 data/ 和 .env)
  tar xzf recruit-deploy-\${TIMESTAMP}.tar.gz --overwrite
  
  # 替换前端
  rm -rf frontend/react-dist
  mv frontend/react-dist.new frontend/react-dist
  
  # 修复权限
  find frontend/react-dist -name '._*' -type f -delete 2>/dev/null || true
  
  # 重启服务
  systemctl restart recruit-bot
  sleep 2
"

# Step 5: 验证
echo ""
echo "✅ Step 5: 验证部署..."
sleep 2
HTTP_CODE=$(ssh $SSH_OPTS $SERVER "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8878/health")
HEALTH=$(ssh $SSH_OPTS $SERVER "curl -s http://127.0.0.1:8878/health")
echo "  Health: $HTTP_CODE — $HEALTH"

# Git tag
cd $LOCAL_SRC
git tag -f "deploy-${TIMESTAMP}" 2>/dev/null || true

echo ""
echo "🎉 部署完成! (deploy-${TIMESTAMP})"
echo "  URL: https://yorkteam.cn"
echo "  API: http://127.0.0.1:8878"
