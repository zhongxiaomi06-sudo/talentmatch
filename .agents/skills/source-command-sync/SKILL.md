---
name: "source-command-sync"
description: "同步检查 recruit-system/ 和 talentmatch/ 关键文件差异。当用户需要同步两个代码库时使用。"
---

# source-command-sync

Use this skill when the user asks to run the migrated source command `sync`.

## Command Template

# /sync — 双代码库同步检查

```bash
cd /Users/ashley/Documents/简历的工作信息
echo "=== 检查 recruit-system/ ↔ talentmatch/ 同步状态 ==="
echo ""

# 排除: venv, __pycache__, node_modules, .git, data, archived_v6
EXCLUDE="--exclude=venv --exclude=__pycache__ --exclude=.venv --exclude=node_modules --exclude=.git --exclude=data --exclude=archived_v6 --exclude=venv/lib --exclude=site-packages --exclude=.env --exclude=.env.example"

diff -rq $EXCLUDE recruit-system/ talentmatch/ 2>/dev/null | head -30

echo ""
echo "=== 字节比较完成 ==="
```

## 同步命令

```bash
# 从 talentmatch 同步到 recruit-system
rsync -av --exclude=venv --exclude=__pycache__ --exclude=.venv \
  --exclude=node_modules --exclude=data --exclude=archived_v6 \
  --exclude=.env --exclude=.git \
  talentmatch/ recruit-system/ --dry-run  # 先预览
```
