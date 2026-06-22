#!/usr/bin/env bash
# resume-collector 发布前检查脚本
set -e

DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

echo "==> 检查 manifest.json"
python3 - <<'PY'
import json, sys
with open('manifest.json') as f:
    m = json.load(f)
required = {'manifest_version', 'name', 'version', 'permissions', 'host_permissions', 'content_scripts', 'background'}
missing = required - set(m.keys())
if missing:
    print(f"FAIL: manifest 缺少字段: {missing}")
    sys.exit(1)
if m['manifest_version'] != 3:
    print("FAIL: manifest_version 必须是 3")
    sys.exit(1)
print(f"OK: {m['name']} v{m['version']}")
PY

echo "==> 检查 content.js API 域名"
if grep -q "https://yorkteam.cn/api" content.js; then
    echo "OK: API 域名配置正确 (yorkteam.cn)"
else
    echo "FAIL: content.js 中未找到 yorkteam.cn API 地址"
    exit 1
fi

echo "==> 检查必需文件"
for f in manifest.json background.js content.js panel.html; do
    if [ -f "$f" ]; then
        echo "OK: $f"
    else
        echo "FAIL: 缺少 $f"
        exit 1
    fi
done

echo "==> 运行扩展单元测试"
python3 -m pytest tests/test_extension.py -q
if [ $? -ne 0 ]; then
    echo "FAIL: 扩展测试未通过"
    exit 1
fi

echo "==> 运行浏览器自动化测试"
python3 -c "import pytest_playwright" 2>/dev/null
if [ $? -eq 0 ]; then
    python3 -m pytest tests/test_extension_browser.py -q
    if [ $? -ne 0 ]; then
        echo "FAIL: 浏览器自动化测试未通过"
        exit 1
    fi
else
    echo "SKIP: pytest-playwright 未安装，跳过浏览器测试"
fi

echo "==> 所有检查通过"
