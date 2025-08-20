#!/bin/bash

# Backup script for Seele project
# This script creates backups of the database and important data

set -e

BACKUP_DIR="./backups"
DATE=$(date +"%Y%m%d_%H%M%S")
BACKUP_FILE="seele_backup_$DATE.sql"

echo "💾 Starting backup process..."

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Create backup directory if it doesn't exist
mkdir -p $BACKUP_DIR

# Check if database container is running
if ! docker-compose ps database | grep -q "Up"; then
    echo "❌ Database container is not running"
    exit 1
fi

# Create database backup
echo "🗃️  Creating database backup..."
docker-compose exec -T database pg_dump -U ${DATABASE_USER:-seele_user} -d ${DATABASE_NAME:-seele} > "$BACKUP_DIR/$BACKUP_FILE"

# Compress backup
echo "🗜️  Compressing backup..."
gzip "$BACKUP_DIR/$BACKUP_FILE"
BACKUP_FILE="$BACKUP_FILE.gz"

# Create Redis backup
echo "📦 Creating Redis backup..."
REDIS_BACKUP_FILE="redis_backup_$DATE.rdb"
docker-compose exec -T cache redis-cli --rdb - > "$BACKUP_DIR/$REDIS_BACKUP_FILE"

# Create application logs backup
echo "📋 Creating logs backup..."
LOGS_BACKUP_FILE="logs_backup_$DATE.tar.gz"
if [ -d "./backend/logs" ]; then
    tar -czf "$BACKUP_DIR/$LOGS_BACKUP_FILE" ./backend/logs/
fi

# Calculate backup sizes
DB_SIZE=$(du -h "$BACKUP_DIR/$BACKUP_FILE" | cut -f1)
REDIS_SIZE=$(du -h "$BACKUP_DIR/$REDIS_BACKUP_FILE" | cut -f1)
LOGS_SIZE=$(du -h "$BACKUP_DIR/$LOGS_BACKUP_FILE" 2>/dev/null | cut -f1 || echo "0B")

echo "✅ Backup completed successfully!"
echo "📊 Backup summary:"
echo "   Database backup: $BACKUP_FILE ($DB_SIZE)"
echo "   Redis backup: $REDIS_BACKUP_FILE ($REDIS_SIZE)"
echo "   Logs backup: $LOGS_BACKUP_FILE ($LOGS_SIZE)"
echo "   Location: $BACKUP_DIR"

# Clean up old backups (keep last 7 days)
echo "🧹 Cleaning up old backups..."
find $BACKUP_DIR -name "*.gz" -mtime +7 -delete
find $BACKUP_DIR -name "*.rdb" -mtime +7 -delete
find $BACKUP_DIR -name "*.tar.gz" -mtime +7 -delete

echo "🎉 Backup process completed!"