#!/bin/bash
# SentinelReign Cron Job Setup
# Add automated crawling to crontab

echo "Setting up SentinelReign cron jobs..."

# Get absolute path
SENTINEL_PATH="$(cd "$(dirname "$0")" && pwd)"

# Create log directory if not exists
mkdir -p "$SENTINEL_PATH/logs"

# Add crawler cron job (runs every 30 minutes)
CRON_JOB="*/30 * * * * cd $SENTINEL_PATH && python backend/crawler/web_crawler.py >> $SENTINEL_PATH/logs/cron.log 2>&1"

# Check if already exists
if crontab -l 2>/dev/null | grep -q "sentinel-reign"; then
    echo "Cron job already configured."
else
    # Add to crontab
    (crontab -l 2>/dev/null; echo "$CRON_JOB") | crontab -
    echo "Cron job added successfully!"
    echo ""
    echo "The crawler will run every 30 minutes."
    echo "Logs will be saved to: $SENTINEL_PATH/logs/cron.log"
fi

echo ""
echo "Current crontab:"
crontab -l 2>/dev/null || echo "No crontab entries"
