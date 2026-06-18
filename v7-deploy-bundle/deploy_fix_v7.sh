#!/bin/bash
"""
v7 修复部署脚本
当服务器 SSH 恢复后执行:
  scp /tmp/deploy_fix_v7.sh admin@47.101.204.120:/tmp/
  ssh admin@47.101.204.120 "bash /tmp/deploy_fix_v7.sh"
"""

set -e

echo "===== v7 修复部署 ====="

# 1. 备份
cp /opt/recruit-bot/main.py /opt/recruit-bot/main.py.bak_v7
echo "[OK] 已备份 main.py"

# 2. 修复 main.py：移除顶层 HybridEngine 导入，改为惰性导入
python3 << 'PYFIX'
MAIN = '/opt/recruit-bot/main.py'

with open(MAIN, 'r') as f:
    content = f.read()

# 修复1: 移除顶层 HybridEngine 导入
# 改之前: from matching.hybrid_engine import HybridEngine
# 改之后: (删除这一行，因为已经在函数内部 lazy import)
old = "from matching.hybrid_engine import HybridEngine\n"
new = ""
if old in content:
    content = content.replace(old, new, 1)
    print("[OK] Removed top-level HybridEngine import")
else:
    print("[WARN] Top-level HybridEngine import not found - may already be removed")

# 修复2: 移除 hybrid_engine 全局变量
for pattern in [
    "hybrid_engine: Optional[HybridEngine] = None\n",
    "hybrid_engine: Optional[HybridEngine] = None",
]:
    if pattern in content:
        content = content.replace(pattern, "", 1)
        print(f"[OK] Removed hybrid_engine global: {repr(pattern[:40])}")

# 修复3: 移除 startup init
for pattern in [
    "    hybrid_engine = HybridEngine()\n",
    "    hybrid_engine = HybridEngine()",
]:
    if pattern in content:
        content = content.replace(pattern, "", 1)
        print(f"[OK] Removed hybrid_engine init")

# 修复4: 确保 /match 和 /compare 处理的函数内有 lazy import
# 在 /match handler 中:
if "from matching.hybrid_engine import HybridEngine" in content:
    print("[OK] Lazy import already in handlers")
else:
    print("[WARN] No lazy import found - need to check")

# 写入
with open(MAIN, 'w') as f:
    f.write(content)

# 语法检查
try:
    compile(content, MAIN, 'exec')
    print("[OK] Syntax OK after fix")
except SyntaxError as e:
    print(f"[ERROR] Syntax error: {e}")
    # Restore
    import shutil
    shutil.copy(MAIN + '.bak_v7', MAIN)
    print("[RESTORE] Restored from backup")
    exit(1)
PYFIX

# 3. 重启服务
sudo systemctl restart recruit-bot
sleep 3

# 4. 检查状态
sudo systemctl status recruit-bot --no-pager | head -15

# 5. 健康检查
echo ""
echo "===== 健康检查 ====="
curl -s http://localhost:8878/health 2>&1 || echo "HEALTH CHECK FAILED"
echo ""

# 6. 查看日志
echo "===== 最近日志 ====="
journalctl -u recruit-bot --no-pager -n 20 2>&1

echo ""
echo "===== 部署完成 ====="
