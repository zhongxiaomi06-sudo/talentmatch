#!/usr/bin/env bash
set -e
SERVER="root@47.110.93.137"
LOCAL_DIR="/Users/ashley/Documents/简历的工作信息/talentmatch"
SSH_KEY=""
for key in "$HOME/.ssh/id_rsa" "$HOME/.ssh/id_ed25519"; do
    if [ -f "$key" ]; then SSH_KEY="$key"; break; fi
done
SSH_OPTS="-i $SSH_KEY -o StrictHostKeyChecking=no -o ConnectTimeout=10"

echo "=== 冲突检测 $(date +%H:%M:%S) ==="
FILES=("app/api/candidates.py" "app/api/jobs.py" "app/api/match.py" "app/api/stats.py" "storage/sqlite_backend.py" "storage/db.py" "matching/engine.py" "matching/unified_engine.py" "main.py")
DIVERGED=0; CLEAN=0
for f in "${FILES[@]}"; do
    LOCAL_MD5=$(md5 -q "$LOCAL_DIR/$f" 2>/dev/null || echo "MISSING")
    REMOTE_MD5=$(ssh $SSH_OPTS "$SERVER" "md5sum /opt/recruit-bot-v5/$f 2>/dev/null | cut -d' ' -f1" 2>/dev/null || echo "MISSING")
    if [ "$LOCAL_MD5" = "$REMOTE_MD5" ]; then CLEAN=$((CLEAN+1)); echo "  ✅ $f"; else DIVERGED=$((DIVERGED+1)); echo "  ❌ $f"; fi
done
echo "=== $CLEAN synced, $DIVERGED diverged ==="
