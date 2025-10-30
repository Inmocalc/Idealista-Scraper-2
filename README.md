# Idealista Scraper - Production Ready 🏠

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![Scrapy](https://img.shields.io/badge/scrapy-2.0+-green.svg)](https://scrapy.org/)
[![License: GPL v2](https://img.shields.io/badge/License-GPL%20v2-blue.svg)](https://www.gnu.org/licenses/old-licenses/gpl-2.0.en.html)

Production-ready web scraper for extracting real estate data from [idealista.com](https://www.idealista.com). Features robust error handling, SQL/JSON export, proxy support, and 24/7 operation capabilities.

## 🚀 Features

### Core Functionality
- ✅ **Automated Pagination** - Crawls all pages automatically
- ✅ **Robust Error Handling** - Continues scraping even with HTML changes
- ✅ **UTF-8 Support** - Handles all character sets correctly
- ✅ **Proxy Rotation** - Supports commercial proxy services
- ✅ **Rate Limiting** - Respectful crawling with AutoThrottle

### Data Storage
- 📊 **SQL Database** - SQLite (default) or PostgreSQL
- 📁 **JSON Export** - Individual JSON files per property
- 🔄 **Deduplication** - Automatic duplicate detection
- ✨ **Data Validation** - Ensures data quality

### Production Features
- 🐳 **Docker Ready** - Multi-stage build with non-root user
- 🔧 **Environment Configuration** - Flexible configuration via env vars
- 📝 **Professional Logging** - Comprehensive logging system
- 🧪 **Unit Tests** - Test coverage for core functionality
- ⚡ **24/7 Operation** - Memory limits and auto-restart

---

## 📋 Table of Contents

- [Requirements](#requirements)
- [Quick Start](#quick-start)
- [Configuration](#configuration)
- [Data Schema](#data-schema)
- [Docker Deployment](#docker-deployment)
- [Development](#development)
- [Testing](#testing)
- [Troubleshooting](#troubleshooting)
- [Legal Notice](#legal-notice)

---

## 📦 Requirements

- Python 3.11+ (3.8+ compatible)
- Docker (optional, recommended for production)
- Paid proxy service (recommended for 24/7 operation)

---

## 🚀 Quick Start

### Option 1: Docker (Recommended)

```bash
# 1. Clone repository
git clone https://github.com/yourusername/Idealista-Scraper-2.git
cd Idealista-Scraper-2

# 2. Configure environment
cp .env.example .env
# Edit .env with your settings (proxy, target URL, etc.)

# 3. Build and run
docker-compose up --build

# Data will be saved to ./data directory
```

### Option 2: Local Installation

```bash
# 1. Clone and setup
git clone https://github.com/yourusername/Idealista-Scraper-2.git
cd Idealista-Scraper-2

# 2. Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Configure (optional - uses defaults if not set)
export IDEALISTA_START_URL="https://www.idealista.com/venta-viviendas/madrid/retiro/"
export PROXY_URL="http://user:pass@proxy.example.com:8080"

# 5. Run scraper
scrapy crawl idealista
```

---

## ⚙️ Configuration

### Environment Variables

Create a `.env` file or set environment variables:

```bash
# Target URL to scrape
IDEALISTA_START_URL=https://www.idealista.com/venta-viviendas/madrid/carabanchel/

# Proxy configuration (choose one method)
PROXY_URL=http://username:password@proxy.example.com:8080
# OR
PROXY_LIST=proxy1.com:8080,proxy2.com:8080
# OR
PROXY_FILE=/path/to/proxies.txt

# Database (SQLite or PostgreSQL)
DATABASE_URL=sqlite:///data/idealista.db
# DATABASE_URL=postgresql://user:pass@localhost:5432/idealista_db

# JSON export directory
JSON_EXPORT_DIR=data/json

# Rate limiting (requests per second)
DOWNLOAD_DELAY=2
CONCURRENT_REQUESTS=16

# Logging
LOG_LEVEL=INFO
LOG_FILE=data/logs/scrapy.log
```

See [.env.example](.env.example) for complete configuration options.

---

## 📊 Data Schema

### SQL Database Schema

```sql
CREATE TABLE property_listings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    link VARCHAR(500) UNIQUE NOT NULL,
    link_hash VARCHAR(64) UNIQUE NOT NULL,
    date VARCHAR(20) NOT NULL,
    price FLOAT NOT NULL,
    address TEXT,
    sqft_m2 FLOAT,
    rooms INTEGER,
    discount VARCHAR(50),
    floor_elevator TEXT,
    scraped_at DATETIME NOT NULL,
    updated_at DATETIME
);
```

### JSON Export Format

```json
{
  "link": "https://www.idealista.com/inmueble/123456/",
  "price": 250000.0,
  "address": "Calle de Madrid, 123",
  "sqft_m2": 85.0,
  "rooms": 3,
  "discount": "10000",
  "floor_elevator": "2ª planta con ascensor",
  "date": "2025-10-30",
  "exported_at": "2025-10-30T12:34:56.789012"
}
```

---

## 🐳 Docker Deployment

### Production Deployment with Docker Compose

```bash
# Build and start services
docker-compose up -d

# View logs
docker-compose logs -f scraper

# Stop services
docker-compose down

# Clean restart
docker-compose down -v
docker-compose up --build
```

### Using PostgreSQL (Production)

1. Edit `docker-compose.yml` and uncomment the `postgres` service
2. Update `DATABASE_URL` in environment:
   ```yaml
   - DATABASE_URL=postgresql://idealista:password@postgres:5432/idealista_db
   ```
3. Start services:
   ```bash
   docker-compose up -d
   ```

### Scheduled Execution (Cron)

Add to your crontab:

```cron
# Run every 6 hours
0 */6 * * * cd /path/to/Idealista-Scraper-2 && docker-compose up

# Run daily at 2 AM
0 2 * * * cd /path/to/Idealista-Scraper-2 && docker-compose up
```

Or use Docker restart policies:

```yaml
scraper:
  restart: always  # Always restart on failure
  # restart: on-failure  # Only restart on failure
  # restart: unless-stopped  # Restart unless manually stopped
```

---

## 🛠️ Development

### Project Structure

```
Idealista-Scraper-2/
├── idealista/
│   ├── __init__.py
│   ├── items.py              # Data models
│   ├── settings.py           # Configuration
│   ├── pipelines.py          # Data processing pipelines
│   ├── spiders/
│   │   └── idealista_spider.py  # Main spider
│   └── proxies/
│       └── proxies.py        # Proxy management
├── tests/                    # Unit tests
│   ├── test_spider.py
│   └── test_pipelines.py
├── data/                     # Output directory (created automatically)
│   ├── idealista.db         # SQLite database
│   ├── json/                # JSON exports
│   └── logs/                # Log files
├── docker-compose.yml        # Docker orchestration
├── Dockerfile               # Docker image
├── requirements.txt         # Python dependencies
├── .env.example            # Example configuration
└── README.md
```

### Running Tests

```bash
# Install test dependencies
pip install pytest pytest-cov

# Run all tests
pytest

# Run with coverage report
pytest --cov=idealista --cov-report=html

# Run specific test file
pytest tests/test_spider.py -v
```

### Code Quality

```bash
# Install linting tools
pip install flake8

# Run linter
flake8 idealista/ --max-line-length=120 --exclude=__pycache__
```

---

## 🧪 Testing

### Manual Testing with Scrapy Shell

```bash
# Test specific URL
scrapy shell "https://www.idealista.com/venta-viviendas/madrid/carabanchel/"

# In shell, test selectors
response.xpath("//*[@class='item-info-container']").extract()

# Test with specific parsing function
scrapy parse --spider=idealista https://www.idealista.com/...
```

### Testing with Cache (Development)

```bash
# Enable HTTP cache to avoid hitting the website repeatedly
export HTTPCACHE_ENABLED=true
scrapy crawl idealista

# Cache is stored in ./httpcache directory
```

---

## 🔧 Troubleshooting

### Common Issues

#### 1. No items scraped

**Possible causes:**
- HTML structure changed (check selectors)
- Being blocked by website (check proxies)
- Invalid start URL

**Solution:**
```bash
# Test with debug logging
export LOG_LEVEL=DEBUG
scrapy crawl idealista

# Check if selectors still work
scrapy shell "YOUR_URL"
```

#### 2. Database errors

**SQLite locked:**
```bash
# Only one process can write to SQLite at a time
# Use PostgreSQL for concurrent writes
```

**PostgreSQL connection failed:**
```bash
# Check PostgreSQL is running
docker-compose ps

# Check connection string
echo $DATABASE_URL
```

#### 3. Proxy issues

**All proxies failing:**
```bash
# Test proxy manually
curl -x http://user:pass@proxy:port https://www.idealista.com

# Check proxy format in logs
# Should see: "Loaded N proxies from PROXY_URL"
```

#### 4. Memory issues

**Spider closes with MemoryError:**
```bash
# Reduce concurrent requests
export CONCURRENT_REQUESTS=4
export CONCURRENT_REQUESTS_PER_DOMAIN=2

# Or increase memory limit
export MEMUSAGE_LIMIT_MB=4096
```

### Debugging Tips

```bash
# 1. Enable debug logging
export LOG_LEVEL=DEBUG

# 2. Check what's being scraped
scrapy crawl idealista -o test.json

# 3. View scrapy stats
scrapy crawl idealista -s LOGSTATS_INTERVAL=10

# 4. Test specific parsing
scrapy parse --spider=idealista --loglevel=DEBUG -c parse_flats "URL"
```

---

## 📈 Performance Tuning

### For 24/7 Operation

```bash
# Recommended settings
DOWNLOAD_DELAY=2              # 2 seconds between requests
CONCURRENT_REQUESTS=16        # Total concurrent requests
CONCURRENT_REQUESTS_PER_DOMAIN=8  # Per domain limit
AUTOTHROTTLE_ENABLED=true     # Adaptive throttling
MEMUSAGE_LIMIT_MB=2048       # 2GB memory limit
CLOSESPIDER_ERRORCOUNT=100   # Stop after 100 errors
```

### For Fast Scraping (Development)

```bash
# More aggressive settings (use with caution)
DOWNLOAD_DELAY=0.5
CONCURRENT_REQUESTS=32
CONCURRENT_REQUESTS_PER_DOMAIN=16
HTTPCACHE_ENABLED=true
```

---

## 📄 Legal Notice

⚠️ **Important Legal Information:**

- This scraper is provided for educational and research purposes only
- Web scraping may violate the Terms of Service of idealista.com
- Always check and respect the website's `robots.txt` and Terms of Service
- Use responsibly and ethically
- Consider using official APIs if available
- The authors are not responsible for misuse of this software

**GDPR Compliance:**
- Real estate listings may contain personal data
- Ensure compliance with GDPR and local data protection laws
- Do not publicly share scraped data without permission

**Recommended Best Practices:**
1. Use reasonable rate limits (don't overload servers)
2. Scrape during off-peak hours
3. Use commercial proxies to distribute load
4. Contact idealista.com for official API access if doing commercial work

---

## 🤝 Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

Please ensure:
- Tests pass (`pytest`)
- Code follows style guidelines (`flake8`)
- Documentation is updated

---

## 📝 License

This project is licensed under the GNU General Public License v2.0 - see the [LICENSE](LICENSE) file for details.

---

## 👥 Authors

- **David Carrasco** - Original author
- **Iván Alejandro Marugán** - Docker improvements
- **Production Refactoring** - 2025 update with SQL, JSON, and production features

---

## 🙏 Acknowledgments

- Built with [Scrapy](https://scrapy.org/)
- Proxy rotation via [scrapy-rotating-proxies](https://github.com/TeamHG-Memex/scrapy-rotating-proxies)
- User agent rotation via [scrapy-useragents](https://github.com/grammy-jiang/scrapy-useragents)

---

## 📞 Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing issues for solutions
- Review the [Troubleshooting](#troubleshooting) section

---

**Happy Scraping! 🎉**
