#!/bin/bash
# MongoDB Atlas backup script
# For Atlas Free Tier (M0), use mongodump with connection string
set -e

BACKUP_DIR="/var/shaveri/backups"
DATE=$(date +%Y%m%d_%H%M%S)
BACKUP_PATH="$BACKUP_DIR/shaveri_$DATE"

echo "=== MongoDB Backup ==="
echo "Date: $(date)"

# Create backup directory
mkdir -p "$BACKUP_DIR"

# Source env
if [ -f .env ]; then
    export $(grep -v '^#' .env | xargs)
fi

# Run mongodump
echo "Running backup..."
mongodump --uri="$MONGODB_URL" --db="$MONGODB_DB_NAME" --out="$BACKUP_PATH"

# Compress
echo "Compressing..."
tar -czf "${BACKUP_PATH}.tar.gz" -C "$BACKUP_DIR" "shaveri_$DATE"
rm -rf "$BACKUP_PATH"

# Keep only last 7 backups
echo "Cleaning old backups..."
ls -t "$BACKUP_DIR"/*.tar.gz 2>/dev/null | tail -n +8 | xargs -r rm

echo "Backup complete: ${BACKUP_PATH}.tar.gz"
echo "Size: $(du -h "${BACKUP_PATH}.tar.gz" | cut -f1)"
