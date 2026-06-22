---
name: "source-command-fix"
description: "审计→分类修复→验证循环直到 0 残留。当用户要求修复所有代码问题、彻底清理时使用。"
---

# source-command-fix

Use this skill when the user asks to run the migrated source command `fix`.

## Command Template

# /fix — 审计 → 修复 → 验证循环

> ⚠️ 此 Skill 会自动修改代码文件。执行前展示待修复清单让用户确认。

## 流程

```
/audit → 分类问题 → 逐类修复 → 验证 → 有残留? → 回到 /audit
```

## 命令（分步执行）

### Step 1: 运行审计
```bash
cd /Users/ashley/Documents/简历的工作信息
# 调用 /audit 的逻辑，收集全部问题
```

### Step 2: 分类修复

```bash
# P0: 删除硬编码凭据 → 改为环境变量
# P1: 裸 except → 精确异常类型
# P1: 废弃 IP 112.124.3.17 → 47.110.93.137
# P1: shell=True → subprocess.run([...])
# P2: 硬编码路径 → os.environ.get()

# 每修复一类后立即验证该类清零
```

### Step 3: 循环验证
```bash
# 重新扫描，直到每个类别都是 0
while true; do
  RESULT=$(bash /Users/ashley/Documents/简历的工作信息/.Codex/skills/audit.sh 2>/dev/null)
  TOTAL=$(echo "$RESULT" | grep -o '共 [0-9]* 个' | grep -o '[0-9]*')
  if [ "$TOTAL" -eq 0 ]; then
    echo "✅ 全部修复完成，零残留"
    break
  fi
  echo "🔧 剩余 $TOTAL 个问题，继续修复..."
  # ... 修复逻辑
done
```

## 修复规则

| 问题类型 | 修复方法 |
|---------|---------|
| 硬编码密码 | `os.environ.get("VAR", "")` 替代 |
| 硬编码 IP | 替换为 `47.110.93.137` 或 `yorkteam.cn` |
| 裸 `except:` | 改为 `except (json.JSONDecodeError, TypeError):` 等 |
| `shell=True` | 改为 `subprocess.run([...])` 列表参数 |
| 硬编码路径 | 改为 `os.environ.get("DIR", "/default/path")` |

## 每轮修复后验证命令

```bash
cd /Users/ashley/Documents/简历的工作信息
echo "=== 残留检查 ==="
echo -n "凭据: "; grep -rn --include="*.py" -E '(password|secret)\s*=\s*"[^"]{8,}"' recruit-system/ talentmatch/ 2>/dev/null | grep -v venv | grep -v node_modules | wc -l
echo -n "裸except: "; grep -rn 'except:' --include="*.py" recruit-system/ talentmatch/ 2>/dev/null | grep -v venv | grep -v .venv | grep -v __pycache__ | wc -l
echo -n "废弃IP: "; grep -rn '112\.124\.3\.17' recruit-system/ talentmatch/ deploy/ 2>/dev/null | wc -l
echo -n "shell=True: "; grep -rn 'shell=True' --include="*.py" recruit-system/ talentmatch/ 2>/dev/null | grep -v venv | wc -l
```
