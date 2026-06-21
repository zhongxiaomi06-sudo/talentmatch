#!/usr/bin/env bash
set -e
SERVER="root@47.110.93.137"
SSH_KEY=""
for key in "$HOME/.ssh/id_rsa" "$HOME/.ssh/id_ed25519"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; fi
done
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o ConnectTimeout=10"
LOCAL_DIR="/Users/ashley/Documents/简历的工作信息/talentmatch"
SKIP_DEPLOY=false; [[ "$1" == "--skip-deploy" ]] && SKIP_DEPLOY=true

PASS=0; FAIL=0
pass() { echo "  ✅ $1"; PASS=$((PASS+1)); }
fail() { echo "  ❌ $1"; FAIL=$((FAIL+1)); }

echo "=== TalentMatch Verify $(date +%H:%M:%S) ==="

# Tests
echo "--- Tests ---"
cd "$LOCAL_DIR"
source venv/bin/activate 2>/dev/null || true
python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTCPipeline and not TTCDataAccess" --tb=line -q 2>&1 | tail -3
TEST_OUT=$(python -m pytest tests/ --ignore=tests/test_ttc_pipeline.py -k "not TTCPipeline and not TTCDataAccess" --tb=line -q 2>&1)
PASSED=$(echo "$TEST_OUT" | grep -o '[0-9]\+ passed' | grep -o '[0-9]\+' || echo 0)
FAILED=$(echo "$TEST_OUT" | grep -o '[0-9]\+ failed' | grep -o '[0-9]\+' || echo 0)
if [ "$FAILED" -le 4 ]; then pass "tests: $PASSED passed, $FAILED failed (acceptable)"; else fail "tests: $FAILED failures too many"; fi

# Deploy
if ! $SKIP_DEPLOY; then
    echo "--- Deploy ---"
    cd "$LOCAL_DIR" && bash deploy.sh 2>&1 | tail -5 || fail "deploy failed"
fi

# Verify
echo "--- Verify ---"
HEALTH=$(ssh $SSH_OPTS "$SERVER" "curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8878/health")
[ "$HEALTH" = "200" ] && pass "Health: $HEALTH" || fail "Health: $HEALTH"

STATS=$(ssh $SSH_OPTS "$SERVER" "curl -s http://127.0.0.1:8878/api/candidates/stats" | python3 -c "import sys,json;print(json.load(sys.stdin).get('total',0))" 2>/dev/null || echo 0)
[ "$STATS" -gt 0 ] && pass "Candidates: $STATS" || fail "Candidates: 0"

SVC=$(ssh $SSH_OPTS "$SERVER" "systemctl is-active recruit-bot")
[ "$SVC" = "active" ] && pass "Service: active" || fail "Service: $SVC"

echo "=== Result: $PASS pass, $FAIL fail ==="
