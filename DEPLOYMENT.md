# Production Deployment Guide

Complete guide for deploying Idealista Scraper in production 24/7.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Server Setup](#server-setup)
3. [Proxy Configuration](#proxy-configuration)
4. [Database Setup](#database-setup)
5. [Docker Deployment](#docker-deployment)
6. [Monitoring & Maintenance](#monitoring--maintenance)
7. [Scaling](#scaling)
8. [Backup & Recovery](#backup--recovery)

---

## 1. Prerequisites

### Minimum Server Requirements

```
CPU: 2 cores
RAM: 2GB
Disk: 20GB SSD
OS: Ubuntu 20.04+ / Debian 11+
Network: Stable internet with good bandwidth
```

### Required Software

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" \
  -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version
```

---

## 2. Server Setup

### Create Application User

```bash
# Create dedicated user
sudo useradd -m -s /bin/bash scraper
sudo usermod -aG docker scraper

# Switch to scraper user
sudo su - scraper
```

### Clone and Configure

```bash
# Clone repository
git clone https://github.com/yourusername/Idealista-Scraper-2.git
cd Idealista-Scraper-2

# Create data directories
mkdir -p data/{json,logs}

# Copy environment configuration
cp .env.example .env
nano .env  # Configure your settings
```

---

## 3. Proxy Configuration

### Option A: Commercial Proxy Service (Recommended)

Popular services:
- [Bright Data](https://brightdata.com/)
- [Oxylabs](https://oxylabs.io/)
- [SmartProxy](https://smartproxy.com/)
- [Luminati](https://luminati.io/)

Configuration:

```bash
# In .env file
PROXY_URL=http://username:password@proxy.provider.com:8080

# Or for rotating proxies
PROXY_URL=http://username-session-{random}:password@proxy.provider.com:8080
```

### Option B: Multiple Proxies

```bash
# Create proxies file
cat > proxies.txt <<EOF
http://user1:pass1@proxy1.example.com:8080
http://user2:pass2@proxy2.example.com:8080
http://user3:pass3@proxy3.example.com:8080
EOF

# In .env
PROXY_FILE=/app/proxies.txt
```

### Test Proxy Connection

```bash
# Test proxy manually
curl -x http://user:pass@proxy:port https://www.idealista.com

# Should return HTML if proxy works
```

---

## 4. Database Setup

### Option A: SQLite (Simple, Single Server)

```bash
# In .env
DATABASE_URL=sqlite:///data/idealista.db

# No additional setup needed
# Database file will be created automatically
```

### Option B: PostgreSQL (Production, Scalable)

```bash
# 1. Uncomment PostgreSQL in docker-compose.yml

# 2. Configure in .env
DATABASE_URL=postgresql://idealista:your_secure_password@postgres:5432/idealista_db

# 3. Update docker-compose.yml with secure password
services:
  postgres:
    environment:
      - POSTGRES_PASSWORD=your_secure_password

# 4. Start PostgreSQL
docker-compose up -d postgres

# 5. Verify connection
docker-compose exec postgres psql -U idealista -d idealista_db -c "\dt"
```

### Database Backup (PostgreSQL)

```bash
# Automated daily backup
cat > /home/scraper/backup.sh <<'EOF'
#!/bin/bash
BACKUP_DIR=/home/scraper/backups
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# PostgreSQL backup
docker-compose exec -T postgres pg_dump -U idealista idealista_db | \
  gzip > $BACKUP_DIR/idealista_${DATE}.sql.gz

# Keep only last 30 days
find $BACKUP_DIR -name "idealista_*.sql.gz" -mtime +30 -delete
EOF

chmod +x /home/scraper/backup.sh

# Add to cron
crontab -e
# Add line:
0 3 * * * /home/scraper/backup.sh
```

---

## 5. Docker Deployment

### Build and Start

```bash
# Build image
docker-compose build

# Start in background
docker-compose up -d

# View logs
docker-compose logs -f scraper

# Check status
docker-compose ps
```

### Systemd Service (Auto-start on boot)

```bash
# Create systemd service
sudo nano /etc/systemd/system/idealista-scraper.service
```

```ini
[Unit]
Description=Idealista Scraper Service
Requires=docker.service
After=docker.service

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/scraper/Idealista-Scraper-2
ExecStart=/usr/local/bin/docker-compose up -d
ExecStop=/usr/local/bin/docker-compose down
TimeoutStartSec=0
User=scraper

[Install]
WantedBy=multi-user.target
```

```bash
# Enable and start service
sudo systemctl enable idealista-scraper
sudo systemctl start idealista-scraper

# Check status
sudo systemctl status idealista-scraper
```

### Scheduled Execution with Cron

```bash
# Edit crontab
crontab -e

# Run every 6 hours
0 */6 * * * cd /home/scraper/Idealista-Scraper-2 && /usr/local/bin/docker-compose up >> /home/scraper/cron.log 2>&1

# Run daily at 3 AM
0 3 * * * cd /home/scraper/Idealista-Scraper-2 && /usr/local/bin/docker-compose up >> /home/scraper/cron.log 2>&1

# Run weekly on Sunday at 2 AM
0 2 * * 0 cd /home/scraper/Idealista-Scraper-2 && /usr/local/bin/docker-compose up >> /home/scraper/cron.log 2>&1
```

---

## 6. Monitoring & Maintenance

### Log Monitoring

```bash
# View real-time logs
docker-compose logs -f scraper

# View last 100 lines
docker-compose logs --tail=100 scraper

# Search logs
docker-compose logs scraper | grep "ERROR"

# Log rotation
# Add to /etc/logrotate.d/idealista-scraper
/home/scraper/Idealista-Scraper-2/data/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    missingok
    create 0640 scraper scraper
}
```

### Resource Monitoring

```bash
# Monitor Docker container resources
docker stats idealista-scraper

# Monitor disk usage
df -h /home/scraper/Idealista-Scraper-2/data

# Monitor database size (PostgreSQL)
docker-compose exec postgres psql -U idealista -d idealista_db \
  -c "SELECT pg_size_pretty(pg_database_size('idealista_db'));"

# Monitor SQLite database
ls -lh /home/scraper/Idealista-Scraper-2/data/idealista.db
```

### Health Checks

```bash
# Manual health check
docker-compose exec scraper python -c "import scrapy; print('OK')"

# Check database connection
docker-compose exec scraper python <<EOF
from sqlalchemy import create_engine
import os
engine = create_engine(os.getenv('DATABASE_URL'))
with engine.connect() as conn:
    result = conn.execute("SELECT COUNT(*) FROM property_listings")
    print(f"Total properties: {result.scalar()}")
EOF
```

### Alerting with Email

```bash
# Install mail utilities
sudo apt install mailutils

# Create monitoring script
cat > /home/scraper/monitor.sh <<'EOF'
#!/bin/bash
LOG_FILE="/home/scraper/Idealista-Scraper-2/data/logs/scrapy.log"
EMAIL="your@email.com"

# Check for errors in last 10 minutes
ERRORS=$(find $LOG_FILE -mmin -10 -exec grep -c "ERROR" {} \;)

if [ "$ERRORS" -gt 10 ]; then
    echo "High error rate detected: $ERRORS errors" | \
      mail -s "Idealista Scraper Alert" $EMAIL
fi
EOF

chmod +x /home/scraper/monitor.sh

# Add to cron (check every 10 minutes)
*/10 * * * * /home/scraper/monitor.sh
```

---

## 7. Scaling

### Multiple Target URLs

Create multiple configuration files:

```bash
# Madrid
cp .env .env.madrid
# Edit: IDEALISTA_START_URL=https://www.idealista.com/.../madrid/...

# Barcelona
cp .env .env.barcelona
# Edit: IDEALISTA_START_URL=https://www.idealista.com/.../barcelona/...

# Run multiple instances
docker-compose --env-file .env.madrid -p scraper-madrid up -d
docker-compose --env-file .env.barcelona -p scraper-barcelona up -d
```

### Distributed Scraping

Use [Scrapy Cluster](https://github.com/istresearch/scrapy-cluster) or [Scrapyd](https://github.com/scrapy/scrapyd) for distributed scraping across multiple servers.

---

## 8. Backup & Recovery

### Full Backup

```bash
#!/bin/bash
# backup_all.sh

BACKUP_DIR=/home/scraper/backups/$(date +%Y%m%d)
mkdir -p $BACKUP_DIR

# Backup database
docker-compose exec -T postgres pg_dump -U idealista idealista_db | \
  gzip > $BACKUP_DIR/database.sql.gz

# Backup JSON files
tar -czf $BACKUP_DIR/json_exports.tar.gz data/json/

# Backup configuration
cp .env $BACKUP_DIR/
cp docker-compose.yml $BACKUP_DIR/

echo "Backup completed: $BACKUP_DIR"
```

### Restore from Backup

```bash
# Restore PostgreSQL database
gunzip < backup_dir/database.sql.gz | \
  docker-compose exec -T postgres psql -U idealista idealista_db

# Restore JSON files
tar -xzf backup_dir/json_exports.tar.gz -C ./
```

---

## Performance Benchmarks

Expected performance (depends on proxies and rate limits):

```
Target: 1000 properties per run
Average: 50-100 properties/hour with safe rate limits
Peak: 500+ properties/hour with aggressive settings (not recommended)

Database size: ~100KB per 1000 properties (SQLite)
JSON exports: ~50KB per 1000 properties
Log files: ~10MB per day (INFO level)
```

---

## Security Checklist

- [ ] Use non-root user in Docker container ✓
- [ ] Secure proxy credentials (not in git)
- [ ] Use strong database passwords
- [ ] Enable firewall on server
- [ ] Regular security updates
- [ ] Monitor logs for suspicious activity
- [ ] Backup encryption for sensitive data
- [ ] Use environment variables for secrets

---

## Troubleshooting Production Issues

### High Memory Usage

```bash
# Reduce concurrent requests
CONCURRENT_REQUESTS=8
CONCURRENT_REQUESTS_PER_DOMAIN=4
MEMUSAGE_LIMIT_MB=1024
```

### Database Lock (SQLite)

```bash
# Switch to PostgreSQL for concurrent writes
# Or reduce concurrency for SQLite
CONCURRENT_REQUESTS=1
```

### Proxy Bans

```bash
# Increase delay
DOWNLOAD_DELAY=5

# Enable autothrottle
AUTOTHROTTLE_ENABLED=true
AUTOTHROTTLE_MAX_DELAY=60

# Rotate proxies more frequently
ROTATING_PROXY_PAGE_RETRY_TIMES=5
```

---

For additional support, see [README.md](README.md) or open an issue on GitHub.
