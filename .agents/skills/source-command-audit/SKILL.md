---
name: "source-command-audit"
description: "全面代码审计：扫描硬编码凭据、裸 except、废弃 IP、shell 注入、绝对路径。当用户需要检查代码质量、审计安全时使用。"
---

# source-command-audit

Use this skill when the user asks to run the migrated source command `audit`.

## Command Template

# /audit — 全面代码审计（仅报告，不修复）

> 扫描范围: `recruit-system/` + `talentmatch/` + `deploy/` + `v7-deploy-bundle/`
> 排除: `venv/`, `.venv/`, `node_modules/`, `__pycache__/`, `site-packages/`

## 命令

```bash
cd /Users/ashley/Documents/简历的工作信息
echo "========================================"
echo " TalentMatch · 全面代码审计"
echo " $(date '+%Y-%m-%d %H:%M:%S')"
echo "========================================"

P0=0; P1=0; P2=0

# ─── P0: 硬编码凭据/密码/API Key ───
echo ""
echo "━━━ P0: 硬编码凭据 ━━━"
SECRETS=$(grep -rn --include="*.py" --include="*.sh" --include="*.js" \
  -E '(password|passwd|secret|api_key|token)\s*=\s*"[a-zA-Z0-9_\-]{8,}"' \
  recruit-system/ talentmatch/ deploy/ v7-deploy-bundle/ 2>/dev/null | \
  grep -v venv | grep -v node_modules | grep -v __pycache__ | grep -v site-packages | grep -v '.venv')
if [ -n "$SECRETS" ]; then
  echo "$SECRETS" | while read line; do echo "  🔴 $line"; done
  P0=$((P0 + $(echo "$SECRETS" | wc -l)))
else
  echo "  ✅ 无硬编码凭据"
fi

# ─── P0: 私钥文件 ───
echo ""
echo "━━━ P0: 私钥/证书文件 ━━━"
KEYS=$(find recruit-system/ talentmatch/ deploy/ -type f \( -name "*.pem" -o -name "*.key" -o -name "rsa" -o -name "*.crt" \) 2>/dev/null | grep -v node_modules | grep -v venv)
if [ -n "$KEYS" ]; then
  echo "$KEYS" | while read line; do echo "  🔴 $line"; done
  P0=$((P0 + $(echo "$KEYS" | wc -l)))
else
  echo "  ✅ 无私钥文件"
fi

# ─── P1: 裸 except: ───
echo ""
echo "━━━ P1: 裸 except: ━━━"
BARE=$(grep -rn 'except:' --include="*.py" recruit-system/ talentmatch/ deploy/ v7-deploy-bundle/ 2>/dev/null | grep -v venv | grep -v .venv | grep -v __pycache__ | grep -v site-packages)
if [ -n "$BARE" ]; then
  echo "$BARE" | while read line; do echo "  🟡 $line"; done
  P1=$((P1 + $(echo "$BARE" | wc -l)))
else
  echo "  ✅ 无裸 except"
fi

# ─── P1: 废弃 IP ───
echo ""
echo "━━━ P1: 废弃 IP 112.124.3.17 ━━━"
OLD_IP=$(grep -rn '112\.124\.3\.17' --include="*.py" --include="*.sh" --include="*.js" --include="*.md" . 2>/dev/null | grep -v node_modules | grep -v venv | grep -v '.git/')
if [ -n "$OLD_IP" ]; then
  echo "$OLD_IP" | while read line; do echo "  🟡 $line"; done
  P1=$((P1 + $(echo "$OLD_IP" | wc -l)))
else
  echo "  ✅ 无废弃 IP"
fi

# ─── P1: shell=True 注入 ───
echo ""
echo "━━━ P1: shell=True 注入 ━━━"
SHELL_TRUE=$(grep -rn 'shell=True' --include="*.py" recruit-system/ talentmatch/ deploy/ v7-deploy-bundle/ 2>/dev/null | grep -v venv | grep -v .venv | grep -v __pycache__ | grep -v site-packages)
if [ -n "$SHELL_TRUE" ]; then
  echo "$SHELL_TRUE" | while read line; do echo "  🟡 $line"; done
  P1=$((P1 + $(echo "$SHELL_TRUE" | wc -l)))
else
  echo "  ✅ 无 shell=True"
fi

# ─── P2: 硬编码绝对路径 ───
echo ""
echo "━━━ P2: 硬编码绝对路径 ━━━"
PATHS=$(grep -rn --include="*.py" -E '"/opt/|"/Users/ashley/' recruit-system/ talentmatch/ 2>/dev/null | grep -v venv | grep -v .venv | grep -v __pycache__ | grep -v site-packages | grep -v 'os.environ.get\|os.getenv' | grep -v archived_v6)
if [ -n "$PATHS" ]; then
  echo "$PATHS" | head -20 | while read line; do echo "  🔵 $line"; done
  COUNT=$(echo "$PATHS" | wc -l)
  [ "$COUNT" -gt 20 ] && echo "  ... 及其他 $((COUNT - 20)) 处"
  P2=$((P2 + COUNT))
else
  echo "  ✅ 无硬编码路径"
fi

# ─── P2: 调试残留 ───
echo ""
echo "━━━ P2: 调试残留 ━━━"
DEBUG=$(grep -rn --include="*.py" -E 'console\.(log|warn|error)\(|import pdb|breakpoint\(\)' recruit-system/ talentmatch/ 2>/dev/null | grep -v venv | grep -v .venv | grep -v __pycache__ | grep -v node_modules | grep -v ErrorBoundary | grep -v 'console.error.*Global error' | grep -v 'console.warn.*Unhandled')
if [ -n "$DEBUG" ]; then
  echo "$DEBUG" | while read line; do echo "  🔵 $line"; done
  P2=$((P2 + $(echo "$DEBUG" | wc -l)))
else
  echo "  ✅ 无调试残留"
fi

# ─── 汇总 ───
echo ""
echo "========================================"
echo " 审计结果: P0=${P0}  P1=${P1}  P2=${P2}"
if [ $((P0 + P1 + P2)) -eq 0 ]; then
  echo " ✅ 零问题，代码库干净"
else
  echo " 🔴 共 $((P0 + P1 + P2)) 个问题需处理"
fi
echo "========================================"
```

## 输出格式

每个问题一行，格式: `文件路径:行号: 问题描述`

严重度定义:
- **P0**: 安全风险（凭据泄露、私钥裸露）
- **P1**: 代码质量（异常吞没、废弃引用、注入风险）
- **P2**: 维护性（硬编码路径、调试残留）
