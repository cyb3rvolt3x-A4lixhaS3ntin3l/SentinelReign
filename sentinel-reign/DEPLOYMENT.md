# SentinelReign Deployment Guide

## Overview

SentinelReign is a production-grade AI-driven technology intelligence platform designed for deployment on cPanel hosting or Ubuntu servers.

## Prerequisites

- Python 3.9+
- MySQL 5.7+
- PHP 7.4+ (for admin panel - optional)
- Cron jobs access

## Quick Start

### 1. Clone and Setup

```bash
cd sentinel-reign
chmod +x run.sh cron_setup.sh
```

### 2. Configure Environment

Edit `config/.env` with your settings:

```bash
# Database
DB_HOST=localhost
DB_NAME=sentinel_reign
DB_USER=your_db_user
DB_PASSWORD=your_secure_password

# NVIDIA API (Primary AI Provider)
NVIDIA_API_KEY=your-nvidia-api-key

# Gemini OAuth (Fallback)
GEMINI_CLIENT_ID=your-google-client-id
GEMINI_CLIENT_SECRET=your-google-client-secret
```

### 3. Create Database

```sql
CREATE DATABASE sentinel_reign CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

### 4. Initialize Database

```bash
python backend/init_db.py
```

### 5. Start Server

```bash
./run.sh
```

Access at: http://localhost:8000

## cPanel Deployment

### Step 1: Upload Files

1. Compress the project:
   ```bash
   zip -r sentinel-reign.zip sentinel-reign/
   ```

2. Upload to cPanel File Manager

3. Extract to your domain directory

### Step 2: Setup Python Application

1. Go to cPanel → Setup Python App
2. Create new application:
   - Python version: 3.9+
   - App root: `/home/username/sentinel-reign`
   - App startup file: `backend/main.py`
   - Passenger log file: `/home/username/sentinel-reign/logs/passenger.log`

3. Install requirements in virtual environment

### Step 3: Configure MySQL

1. Create database in cPanel → MySQL Databases
2. Create user and assign permissions
3. Update `config/.env` with credentials

### Step 4: Setup Cron Jobs

1. Go to cPanel → Cron Jobs
2. Add crawler job:
   ```
   */30 * * * * cd /home/username/sentinel-reign && python backend/crawler/web_crawler.py >> logs/cron.log 2>&1
   ```

### Step 5: Configure Domain

Point your domain to the public folder or setup reverse proxy.

## Ubuntu Server Deployment

### Step 1: Install Dependencies

```bash
sudo apt update
sudo apt install python3 python3-pip python3-venv mysql-server nginx supervisor
```

### Step 2: Setup Application

```bash
cd /var/www/sentinel-reign
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Configure MySQL

```bash
sudo mysql -u root
CREATE DATABASE sentinel_reign;
CREATE USER 'sentinel'@'localhost' IDENTIFIED BY 'secure_password';
GRANT ALL PRIVILEGES ON sentinel_reign.* TO 'sentinel'@'localhost';
FLUSH PRIVILEGES;
```

### Step 4: Setup Gunicorn

Create `/etc/systemd/system/sentinelreign.service`:

```ini
[Unit]
Description=SentinelReign Platform
After=network.target

[Service]
User=www-data
Group=www-data
WorkingDirectory=/var/www/sentinel-reign
ExecStart=/var/www/sentinel-reign/venv/bin/gunicorn -w 4 -k uvicorn.workers.UvicornWorker backend.main:app --bind 0.0.0.0:8000

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl enable sentinelreign
sudo systemctl start sentinelreign
```

### Step 5: Configure Nginx

Create `/etc/nginx/sites-available/sentinelreign`:

```nginx
server {
    listen 80;
    server_name sentinelreign.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static {
        alias /var/www/sentinel-reign/frontend;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/sentinelreign /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

### Step 6: Setup Cron

```bash
./cron_setup.sh
```

## Security Considerations

1. **Change Default Password**: The default admin password is `ChangeMe123!`
2. **Enable HTTPS**: Use Let's Encrypt or SSL certificate
3. **Firewall**: Configure UFW or iptables
4. **Database Security**: Use strong passwords, restrict access
5. **API Keys**: Store securely, never commit to version control

## Monitoring

- Application logs: `logs/sentinel.log`
- Crawler logs: `logs/cron.log`
- AI agent logs: Available via Admin API

## Backup Strategy

```bash
# Database backup
mysqldump -u sentinel -p sentinel_reign > backup_$(date +%Y%m%d).sql

# Full backup
tar -czf sentinel-backup-$(date +%Y%m%d).tar.gz sentinel-reign/
```

## Troubleshooting

### Database Connection Error
- Verify credentials in `config/.env`
- Check MySQL service status
- Ensure database exists

### AI Generation Failing
- Verify NVIDIA API key is valid
- Check API rate limits
- Review `logs/sentinel.log` for errors

### Crawler Not Running
- Check cron job: `crontab -l`
- Verify Python path in cron
- Check `logs/cron.log`

## Support

For issues and feature requests, consult the documentation or contact support.

---

© 2024 SentinelReign. All rights reserved.
