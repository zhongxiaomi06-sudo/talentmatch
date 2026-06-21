#!/usr/bin/env bash
# ==============================================================
# TalentMatch v6 · 一键部署脚本
# 目标服务器: 47.110.93.137 (yorkteam.cn)
# 使用方法: ./deploy.sh
# 要求: 先在前端目录 npm run build（如果有前端改动）
# ==============================================================
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

SERVER="root@47.110.93.137"
REMOTE_DIR="/opt/recruit-bot-v5"
LOCAL_SRC="/Users/ashley/Documents/简历的工作信息/talentmatch"
SSH_KEY="$HOME/.ssh/id_rsa"
for key in "$SSH_KEY" "$HOME/.ssh/id_ed25519"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; done
fi
SSH_OPTS="-o StrictHostKeyChecking=no -i $SSH_KEY"
TIMESTAMP=$(date +%Y%m%d-%H%M%S)

echo "🚀 TalentMatch v6 · 部署脚本 (${TIMESTAMP})"
echo "   目标: ${SERVER}:${REMOTE_DIR}"

# Step 1: 构建前端
if [ -d "$LOCAL_SRC/frontend/react-app" ]; then
    echo ""
    echo "📦 Step 1: 构建前端..."
    cd "$LOCAL_SRC/frontend/react-app"
    if npx vite build 2>&1 | tail -5; then
        echo -e "  ${GREEN}✅ 前端构建完成${NC}"
    else
        echo -e "  ${YELLOW}⚠️  前端构建失败，跳过前端部署${NC}"
    fi
else
    echo ""
    echo "📦 Step 1: 无前端目录，跳过"
fi

# Step 2: 打包后端代码
echo ""
echo "📦 Step 2: 打包后端代码..."
cd "$LOCAL_SRC"
tar czf "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz" \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='.venv' \
  --exclude='venv' \
  --exclude='node_modules' \
  --exclude='.git' \
  --exclude='*.bak' \
  --exclude='*.bak2' \
  --exclude='._*' \
  --exclude='.DS_Store' \
  --exclude='data/chromadb' \
  --exclude='data/sqlite' \
  --exclude='data/uploads' \
  --exclude='frontend/react-app/node_modules' \
  --exclude='frontend/react-app/dist' \
  --exclude='training/*.pkl' \
  --exclude='training/*.csv' \
  --exclude='training/*.json' \
  --exclude='docs' \
  --exclude='*.tar.gz' \
  bot/ matching/ storage/ agents/ app/ pipelines/ resume_parser/ \
  job_parser/ tracking/ notify/ data_collection/ training/ scripts/ \
  tests/ main.py constants.py 2>/dev/null
echo -e "  ${GREEN}✅ 打包完成${NC}"

# Step 3: 上传到服务器
echo ""
echo "📤 Step 3: 上传到服务器..."
scp $SSH_OPTS "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz" "$SERVER:$REMOTE_DIR/"
echo -e "  ${GREEN}✅ 上传完成${NC}"

# Step 4: 服务器上部署
echo ""
echo "🔄 Step 4: 服务器部署..."
ssh $SSH_OPTS "$SERVER" /bin/bash << REMOTE_SCRIPT
set -e
cd $REMOTE_DIR

# 备份旧代码
echo "  备份旧代码..."
cp main.py "main.py.${TIMESTAMP}.bak" 2>/dev/null || true

# 解压新代码
echo "  解压新代码..."
tar xzf "recruit-deploy-${TIMESTAMP}.tar.gz" --overwrite

# 清理残留的 ._ 文件
find . -name '._*' -type f -delete 2>/dev/null || true

# 重启服务
echo "  重启 recruit-bot 服务..."
systemctl restart recruit-bot
sleep 2
REMOTE_SCRIPT

echo -e "  ${GREEN}✅ 后端部署完成${NC}"

# Step 5: 部署前端（如果有构建产物）
if [ -d "$LOCAL_SRC/frontend/react-app/dist" ]; then
    echo ""
    echo "🎨 Step 5: 部署前端..."
    scp $SSH_OPTS -r "$LOCAL_SRC/frontend/react-app/dist/" "$SERVER:$REMOTE_DIR/frontend/react-dist.new"
    ssh $SSH_OPTS "$SERVER" "
        cd $REMOTE_DIR
        rm -rf frontend/react-dist
        mv frontend/react-dist.new frontend/react-dist
        find frontend/react-dist -name '._*' -type f -delete 2>/dev/null || true
        echo '  前端已替换'
    "
    echo -e "  ${GREEN}✅ 前端部署完成${NC}"
else
    echo ""
    echo "🎨 Step 5: 无前端构建产物，跳过"
fi

# Step 6: 快速验证
echo ""
echo "✅ Step 6: 快速验证..."
sleep 2
HTTP_CODE=$(ssh $SSH_OPTS "$SERVER" "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8878/health" 2>/dev/null || echo "000")
if [ "$HTTP_CODE" = "200" ]; then
    echo -e "  ${GREEN}✅ Health check: 200 OK${NC}"
else
    echo -e "  ${RED}❌ Health check 返回 $HTTP_CODE (期望 200)${NC}"
fi

# Cleanup local temp
rm -f "/tmp/recruit-deploy-${TIMESTAMP}.tar.gz"

echo ""
echo "🎉 部署完成! (deploy-${TIMESTAMP})"
echo "  URL: https://yorkteam.cn"
echo "  API: http://127.0.0.1:8878"
echo ""
echo "  运行验证: bash verify.sh --skip-deploy"
