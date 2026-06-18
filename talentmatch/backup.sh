#!/bin/bash
# 猎头简历系统 · 数据库自动备份脚本
# 用法: ./backup.sh                    # 手动备份
#       ./backup.sh --install-cron     # 安装定时任务（每天凌晨3点）

set -e

BACKUP_DIR="/opt/recruit-bot/backups"
DB_PATH="/opt/recruit-bot/data/sqlite/recruit.db"
RETENTION_DAYS=30

mkdir -p "$BACKUP_DIR"

backup() {
    TIMESTAMP=$(date +%Y%m%d_%H%M%S)
    BACKUP_FILE="${BACKUP_DIR}/recruit_${TIMESTAMP}.db"
    
    if [ ! -f "$DB_PATH" ]; then
        echo "❌ 数据库不存在: $DB_PATH"
        exit 1
    fi
    
    sqlite3 "$DB_PATH" ".backup '$BACKUP_FILE'"
    gzip "$BACKUP_FILE"
    
    echo "✅ 备份完成: ${BACKUP_FILE}.gz ($(du -h ${BACKUP_FILE}.gz | cut -f1))"
    
    # 清理旧备份
    find "$BACKUP_DIR" -name "recruit_*.db.gz" -mtime +${RETENTION_DAYS} -delete
    echo "🧹 已清理 ${RETENTION_DAYS} 天前的旧备份"
}

install_cron() {
    SCRIPT_PATH=$(realpath "$0")
    CRON_LINE="0 3 * * * ${SCRIPT_PATH} >> ${BACKUP_DIR}/backup.log 2>&1"
    
    (crontab -l 2>/dev/null | grep -v "$SCRIPT_PATH"; echo "$CRON_LINE") | crontab -
    echo "✅ 定时备份已安装（每天3:00）"
    echo "   备份目录: $BACKUP_DIR"
    echo "   保留天数: $RETENTION_DAYS"
}

case "${1:-}" in
    --install-cron) install_cron ;;
    *) backup ;;
esac
