# -*- coding: utf-8 -*-

"""
Scrapy settings for idealista project.

Production-ready configuration with:
- UTF-8 encoding
- Commercial proxy support
- Rate limiting for 24/7 operation
- Professional logging
- Environment variable configuration
"""

import os
from .proxies import get_proxies


###########################
# Main configuration
###########################

BOT_NAME = 'idealista'

SPIDER_MODULES = ['idealista.spiders']
NEWSPIDER_MODULE = 'idealista.spiders'

# Obey robots.txt rules (set to False if you have permission to scrape)
ROBOTSTXT_OBEY = os.getenv('ROBOTSTXT_OBEY', 'false').lower() == 'true'

###########################
# Middleware Configuration
###########################

DOWNLOADER_MIDDLEWARES = {
    'scrapy.downloadermiddlewares.useragent.UserAgentMiddleware': None,
    'scrapy_useragents.downloadermiddlewares.useragents.UserAgentsMiddleware': 500,
    'rotating_proxies.middlewares.RotatingProxyMiddleware': 610,
    'rotating_proxies.middlewares.BanDetectionMiddleware': 620
}

# Enable HTTP caching for development (disable in production)
HTTPCACHE_ENABLED = os.getenv('HTTPCACHE_ENABLED', 'false').lower() == 'true'
HTTPCACHE_EXPIRATION_SECS = 86400  # 24 hours
HTTPCACHE_DIR = 'httpcache'
HTTPCACHE_IGNORE_HTTP_CODES = [500, 502, 503, 504, 400, 403, 404, 408]

###########################
# Request Headers
###########################

DEFAULT_REQUEST_HEADERS = {
    'authority': 'www.idealista.com',
    'upgrade-insecure-requests': '1',
    'sec-fetch-site': 'none',
    'sec-fetch-mode': 'navigate',
    'sec-fetch-user': '?1',
    'sec-fetch-dest': 'document',
    'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
    'accept-language': 'es-ES,es;q=0.9,en;q=0.8',
}

###########################
# Export Configuration
###########################

# UTF-8 encoding for proper character support
FEED_EXPORT_ENCODING = 'utf-8'

# Export with UTF-8 BOM for Excel compatibility (optional)
FEED_EXPORT_INDENT = 2  # Pretty JSON output

###########################
# Timeout Configuration
###########################

DOWNLOAD_TIMEOUT = int(os.getenv('DOWNLOAD_TIMEOUT', '30'))
DOWNLOAD_DELAY = float(os.getenv('DOWNLOAD_DELAY', '2'))

# Randomize download delay (50-150% of DOWNLOAD_DELAY)
RANDOMIZE_DOWNLOAD_DELAY = True

###########################
# Rate Limiting & Throttling (24/7 Operation)
###########################

# Maximum concurrent requests (global)
CONCURRENT_REQUESTS = int(os.getenv('CONCURRENT_REQUESTS', '16'))

# Maximum concurrent requests per domain
CONCURRENT_REQUESTS_PER_DOMAIN = int(os.getenv('CONCURRENT_REQUESTS_PER_DOMAIN', '8'))

# Maximum concurrent requests per IP (for proxy rotation)
CONCURRENT_REQUESTS_PER_IP = int(os.getenv('CONCURRENT_REQUESTS_PER_IP', '2'))

# AutoThrottle: Adaptive crawling that respects server load
AUTOTHROTTLE_ENABLED = True
AUTOTHROTTLE_START_DELAY = 2.0
AUTOTHROTTLE_MAX_DELAY = 60.0
AUTOTHROTTLE_TARGET_CONCURRENCY = 2.0
AUTOTHROTTLE_DEBUG = False

# Disable cookies (reduces chance of being tracked)
COOKIES_ENABLED = False

###########################
# User Agent Configuration
###########################

# Modern user agents (2024/2025) - Updated regularly
USER_AGENTS = [
    # Chrome on Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',

    # Chrome on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',

    # Firefox on Windows
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0',
    'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:131.0) Gecko/20100101 Firefox/131.0',

    # Firefox on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:132.0) Gecko/20100101 Firefox/132.0',

    # Safari on macOS
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.2 Safari/605.1.15',
    'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',

    # Chrome on Linux
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36',
    'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36',
]

###########################
# Proxy Configuration
###########################

# Retry codes that trigger proxy rotation
RETRY_HTTP_CODES = [500, 502, 503, 504, 400, 403, 408, 429]  # Note: removed 404

# Proxy retry times (reasonable limit instead of infinite)
ROTATING_PROXY_PAGE_RETRY_TIMES = int(os.getenv('PROXY_RETRY_TIMES', '10'))

# Backoff base for exponential backoff between retries
RETRY_TIMES = 5
RETRY_BACKOFF_BASE = 2  # Exponential backoff: 2, 4, 8, 16, 32 seconds

# Get proxies from environment configuration
ROTATING_PROXY_LIST = get_proxies()

# Proxy close on every request (useful for rotating residential proxies)
ROTATING_PROXY_CLOSE_SPIDER = False

# Log stats for proxy rotation
ROTATING_PROXY_LOGSTATS_INTERVAL = 30  # Log every 30 seconds

###########################
# Pipeline Configuration
###########################

ITEM_PIPELINES = {
    'idealista.pipelines.ValidationPipeline': 100,
    'idealista.pipelines.CleaningPipeline': 200,
    'idealista.pipelines.DeduplicationPipeline': 300,
    'idealista.pipelines.DatabasePipeline': 400,
    'idealista.pipelines.JSONExportPipeline': 500,
}

###########################
# Database Configuration
###########################

# SQLite (default) or PostgreSQL
DATABASE_URL = os.getenv(
    'DATABASE_URL',
    'sqlite:///data/idealista.db'
)

# JSON export directory
JSON_EXPORT_DIR = os.getenv('JSON_EXPORT_DIR', 'data/json')

###########################
# Logging Configuration
###########################

# Log level: DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')

# Log format
LOG_FORMAT = '%(asctime)s [%(name)s] %(levelname)s: %(message)s'
LOG_DATEFORMAT = '%Y-%m-%d %H:%M:%S'

# Log to file (optional - set via environment)
LOG_FILE = os.getenv('LOG_FILE', None)  # None = stdout only

# Don't log duplicate items filtered
LOG_DUPLICATE_FILTERS = False

# Enable/disable various log types
LOG_ENABLED = True
LOG_STDOUT = True

###########################
# Memory & Performance
###########################

# Limit memory usage (MB) - spider will close if exceeded
MEMUSAGE_ENABLED = True
MEMUSAGE_LIMIT_MB = int(os.getenv('MEMUSAGE_LIMIT_MB', '2048'))  # 2GB default
MEMUSAGE_WARNING_MB = int(os.getenv('MEMUSAGE_WARNING_MB', '1024'))  # 1GB warning

# DNS cache
DNSCACHE_ENABLED = True
DNSCACHE_SIZE = 10000

# Disable Telemetry
TELNETCONSOLE_ENABLED = False

###########################
# Extensions
###########################

EXTENSIONS = {
    'scrapy.extensions.telnet.TelnetConsole': None,  # Disable telnet
    'scrapy.extensions.logstats.LogStats': 500,
    'scrapy.extensions.memusage.MemoryUsage': 500,
}

# Stats logging interval (seconds)
LOGSTATS_INTERVAL = 60.0

###########################
# Safety & Error Handling
###########################

# Close spider on HTTP errors after N consecutive errors
CLOSESPIDER_ERRORCOUNT = int(os.getenv('CLOSESPIDER_ERRORCOUNT', '100'))

# Close spider after N items (0 = unlimited)
CLOSESPIDER_ITEMCOUNT = int(os.getenv('CLOSESPIDER_ITEMCOUNT', '0'))

# Close spider after N pages (0 = unlimited)
CLOSESPIDER_PAGECOUNT = int(os.getenv('CLOSESPIDER_PAGECOUNT', '0'))

# Close spider after N seconds (0 = unlimited)
CLOSESPIDER_TIMEOUT = int(os.getenv('CLOSESPIDER_TIMEOUT', '0'))

###########################
# Development Settings
###########################

# Enable for debugging (shows throttle stats)
if LOG_LEVEL == 'DEBUG':
    AUTOTHROTTLE_DEBUG = True
