#!/usr/bin/env bash
# TalentMatch · 冲突检测
set -e
SERVER="root@47.110.93.137"
LOCAL_DIR="/Users/ashley/Documents/简历的工作信息/talentmatch"

SSH_KEY=""
for key in "$HOME/.ssh/id_ed25519" "$HOME/.ssh/id_rsa"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; fi
done
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o ConnectTimeout=10 -o BatchMode=yes"

FILES=(
    "app/api/candidates.py" "app/api/jobs.py" "app/api/match.py"
    "storage/sqlite_backend.py" "storage/db.py"
    "matching/engine.py" "matching/unified_engine.py"
    "main.py"
)

echo "=== Conflict Check $(date +%H:%M:%S) ==="
DIVERGED=0; CLEAN=0
for f in "${FILES[@]}"; do
    L=$(md5 -q "$LOCAL_DIR/$f" 2>/dev/null || echo "MISSING")
    R=$(ssh $SSH_OPTS "$SERVER" "md5sum /opt/recruit-bot-v5/$f 2>/dev/null | cut -d' ' -f1" 2>/dev/null || echo "MISSING")
    if [ "$L" = "$R" ]; then CLEAN=$((CLEAN+1)); echo "  ✅ $f"; else DIVERGED=$((DIVERGED+1)); echo "  ❌ $f DIVERGED"; fi
done
echo "=== $CLEAN synced, $DIVERGED diverged ==="
[ "$DIVERGED" -eq 0 ] || exit 1
