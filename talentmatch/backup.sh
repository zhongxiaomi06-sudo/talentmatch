#!/bin/bash
# TalentMatch · 每日备份脚本
set -e

BACKUP_DIR="/opt/backups/recruit-bot-v5"
SOURCE_DIR="/opt/recruit-bot-v5"
DATE=$(date +%Y%m%d-%H%M%S)
RETENTION_DAYS=7

mkdir -p "$BACKUP_DIR"

# SQLite database
DB_PATH="${SOURCE_DIR}/data/sqlite/recruit.db"
if [ -f "$DB_PATH" ]; then
    cp "$DB_PATH" "${BACKUP_DIR}/recruit.db.${DATE}.bak"
    sqlite3 "$DB_PATH" ".backup '${BACKUP_DIR}/recruit.db.${DATE}.sqlbak'" 2>/dev/null || true
fi

# Config / env
if [ -f "${SOURCE_DIR}/.env" ]; then
    cp "${SOURCE_DIR}/.env" "${BACKUP_DIR}/env.${DATE}.bak"
fi

# Candidates uploads (lightweight: only metadata, not files)
mkdir -p "${BACKUP_DIR}/uploads-index.${DATE}"
find "${SOURCE_DIR}/data/uploads" -maxdepth 1 -type f -printf '%f\n' > "${BACKUP_DIR}/uploads-index.${DATE}/files.txt" 2>/dev/null || true

# Cleanup old backups
find "$BACKUP_DIR" -name '*.bak' -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
find "$BACKUP_DIR" -name '*.sqlbak' -type f -mtime +${RETENTION_DAYS} -delete 2>/dev/null || true
find "$BACKUP_DIR" -maxdepth 1 -type d -mtime +${RETENTION_DAYS} -name 'uploads-index.*' -exec rm -rf {} + 2>/dev/null || true

echo "$(date '+%Y-%m-%d %H:%M:%S') Backup completed: ${DATE}"
ls -lh "${BACKUP_DIR}" | tail -5
