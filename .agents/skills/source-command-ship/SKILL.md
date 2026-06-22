---
name: "source-command-ship"
description: "一键部署流水线：pytest → npm build → deploy.sh → verify.sh。当用户需要部署、上线、发布时使用。"
---

# source-command-ship

Use this skill when the user asks to run the migrated source command `ship`.

## Command Template

# /ship — 一键部署流水线

> 目标服务器: `47.110.93.137` (yorkteam.cn)
> SSH 密钥: 自动探测 `~/.ssh/id_ed25519` → `~/.ssh/id_rsa`

## 命令

```bash
# 在 talentmatch/ 目录执行
cd /Users/ashley/Documents/简历的工作信息/talentmatch

# Step 1: 测试
echo "=== [1/4] 运行测试 ==="
python -m pytest tests/ --tb=short -q 2>&1 || { echo "❌ 测试失败，停止部署"; exit 1; }

# Step 2: 构建前端
echo "=== [2/4] 构建前端 ==="
cd frontend/react-app && npm run build 2>&1 && cd ../.. || { echo "❌ 前端构建失败，停止部署"; exit 1; }

# Step 3: 部署
echo "=== [3/4] 部署到服务器 ==="
bash deploy.sh 2>&1 || { echo "❌ 部署失败"; exit 1; }

# Step 4: 验证
echo "=== [4/4] 线上验证 ==="
bash verify.sh --skip-deploy 2>&1
```

## 可选参数

通过环境变量控制行为：

```bash
SKIP_TESTS=1 bash deploy.sh     # 跳过测试
SKIP_FRONTEND=1 bash deploy.sh  # 跳过前端构建
```

## 权限

| 操作 | 所需权限 |
|------|---------|
| SSH 到 47.110.93.137 | `~/.ssh/id_ed25519` 或 `~/.ssh/id_rsa` |
| npm build | Node.js 已安装 |
| pytest | Python 虚拟环境已激活 |
