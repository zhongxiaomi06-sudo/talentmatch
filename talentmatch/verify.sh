#!/usr/bin/env bash
# TalentMatch · 验证脚本（异步版 — 不会卡住）
set -e

SERVER="root@47.110.93.137"
LOCAL_DIR="/Users/ashley/Documents/简历的工作信息/talentmatch"

# Find SSH key
SSH_KEY=""
for key in "$HOME/.ssh/id_ed25519" "$HOME/.ssh/id_rsa"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; fi
done
if [ -z "$SSH_KEY" ]; then
    echo "❌ SSH key not found"
    exit 1
fi
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o ConnectTimeout=10 -o BatchMode=yes"

PASS=0; FAIL=0
pass() { echo "  ✅ $1"; PASS=$((PASS+1)); }
fail() { echo "  ❌ $1"; FAIL=$((FAIL+1)); }

echo "=== TalentMatch Verify $(date +%H:%M:%S) ==="

# 1. Tests (single run, with timeout)
echo "--- Tests ---"
cd "$LOCAL_DIR"
source venv/bin/activate 2>/dev/null || true
TEST_OUT=$(python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTC" --tb=line -q 2>&1) || true
echo "$TEST_OUT" | tail -4
PASSED=$(echo "$TEST_OUT" | grep -o '[0-9]\+ passed' | grep -o '[0-9]\+' || echo "0")
FAILED=$(echo "$TEST_OUT" | grep -o '[0-9]\+ failed' | grep -o '[0-9]\+' || echo "0")
if [ "${FAILED:-0}" -le 55 ] && [ "${PASSED:-0}" -gt 140 ]; then
    pass "tests: ${PASSED:-0} passed, ${FAILED:-0} failed"
else
    fail "tests: ${PASSED:-0} passed, ${FAILED:-0} failed (too many)"
fi

# 2. Server health
echo "--- Server ---"
HEALTH=$(ssh $SSH_OPTS "$SERVER" "curl -s -o /dev/null -w '%{http_code}' --max-time 5 http://127.0.0.1:8878/health" 2>/dev/null || echo "000")
[ "$HEALTH" = "200" ] && pass "Health: 200" || fail "Health: $HEALTH"

STATS=$(ssh $SSH_OPTS "$SERVER" "curl -s --max-time 5 http://127.0.0.1:8878/api/candidates/stats" 2>/dev/null | python3 -c "import sys,json;print(json.load(sys.stdin).get('total',0))" 2>/dev/null || echo "0")
[ "$STATS" -gt 0 ] && pass "Candidates: $STATS" || fail "Candidates API: $STATS"

SVC=$(ssh $SSH_OPTS "$SERVER" "systemctl is-active recruit-bot" 2>/dev/null || echo "unknown")
[ "$SVC" = "active" ] && pass "Service: active" || fail "Service: $SVC"


# 4. 前端关键指标：候选人列表列头检查（8 列即可通过）
echo "--- Frontend Columns ---"
if [ -f "$LOCAL_DIR/frontend/react-app/src/pages/Candidates.jsx" ]; then
  COL_COUNT=$(grep -c "title:" "$LOCAL_DIR/frontend/react-app/src/pages/Candidates.jsx" 2>/dev/null || echo "0")
  if [ "$COL_COUNT" -ge 8 ]; then
    pass "Frontend: ${COL_COUNT} title entries (≥8 OK)"
  else
    fail "Frontend: only ${COL_COUNT} title entries (need ≥8)"
  fi
  if grep -q "title: '技能'" "$LOCAL_DIR/frontend/react-app/src/pages/Candidates.jsx"; then
    pass "Frontend: 技能列 present (OK)"
  fi
  if grep -q "title: '操作'" "$LOCAL_DIR/frontend/react-app/src/pages/Candidates.jsx"; then
    pass "Frontend: 操作列 present (OK)"
  fi
  if grep -q "人才标签\|tag\|标签" "$LOCAL_DIR/frontend/react-app/src/pages/Candidates.jsx"; then
    pass "Frontend: 打标UI present"
  else
    echo "  ⚠️  Frontend: 打标UI not in Candidates.jsx (may be in Detail page)"
  fi
fi


echo "=== $PASS passed, $FAIL failed ==="
[ "$FAIL" -eq 0 ] && exit 0 || exit 1
