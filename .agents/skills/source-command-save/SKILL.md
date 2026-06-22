---
name: "source-command-save"
description: "Git 提交 + 推送 + Memory 同步。当用户需要保存代码、提交、推送、记录变更时使用。"
---

# source-command-save

Use this skill when the user asks to run the migrated source command `save`.

## Command Template

# /save — Git 提交 + 推送 + Memory 同步

## 命令

```bash
cd /Users/ashley/Documents/简历的工作信息

# 1. 查看当前状态
echo "=== 当前变更 ==="
git status --short
echo ""

# 2. 生成 commit message
TIMESTAMP=$(date +%Y%m%d-%H%M)
echo "建议 commit message:"
echo "  feat: <描述变更> (${TIMESTAMP})"
echo ""

# 3. 提交主仓库 (talentmatch)
echo "=== 提交 talentmatch ==="
git add -A
git commit -m "$(cat <<'EOF'
<用户提供的 commit message>

Co-Authored-By: Codex <noreply@anthropic.com>
EOF
)"

# 4. 提交子模块 (recruit-system)
echo "=== 提交 recruit-system ==="
cd recruit-system
git add -A
git commit -m "$(cat <<'EOF'
<用户提供的 commit message>

Co-Authored-By: Codex <noreply@anthropic.com>
EOF
)"
cd ..

# 5. 推送
echo "=== 推送 ==="
cd recruit-system && git push && cd ..
git push

# 6. Memory 同步
echo "=== Memory 同步 ==="
echo "如果本次变更有值得记住的经验，更新:"
echo "  /Users/ashley/.Codex/projects/-Users-ashley-Documents--------/memory/"
```

## 交互流程

1. 展示 `git status` 和 `git diff --stat` 给用户确认
2. 用户提供 commit message（或确认自动生成的）
3. 执行 commit + push
4. 提醒用户是否需要更新 memory
