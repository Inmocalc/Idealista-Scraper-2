"""
Proxy management system for Idealista Scraper.

Supports:
- Commercial/paid proxies with authentication
- Multiple proxy providers
- Environment variable configuration
- Fallback to no-proxy mode for development
"""

import os
import logging
from typing import List, Optional

logger = logging.getLogger(__name__)


def get_proxies() -> List[str]:
    """
    Get proxy list from environment configuration.

    Supports multiple proxy configuration methods:
    1. PROXY_URL: Single authenticated proxy (format: http://user:pass@host:port)
    2. PROXY_LIST: Comma-separated list of proxies
    3. PROXY_FILE: Path to file with one proxy per line
    4. Fallback: Empty list (no proxies - for development)

    Returns:
        List[str]: List of proxy URLs in format suitable for scrapy-rotating-proxies

    Examples:
        PROXY_URL="http://user:pass@proxy.example.com:8080"
        PROXY_LIST="proxy1.com:8080,proxy2.com:8080"
        PROXY_FILE="/path/to/proxies.txt"
    """
    proxies = []

    # Method 1: Single proxy URL (most common for paid services)
    proxy_url = os.getenv('PROXY_URL')
    if proxy_url:
        proxies.append(proxy_url)
        logger.info(f"Loaded 1 proxy from PROXY_URL")
        return proxies

    # Method 2: Comma-separated list
    proxy_list = os.getenv('PROXY_LIST')
    if proxy_list:
        proxies = [p.strip() for p in proxy_list.split(',') if p.strip()]
        logger.info(f"Loaded {len(proxies)} proxies from PROXY_LIST")
        return proxies

    # Method 3: File with proxy list
    proxy_file = os.getenv('PROXY_FILE')
    if proxy_file:
        try:
            with open(proxy_file, 'r') as f:
                proxies = [line.strip() for line in f if line.strip() and not line.startswith('#')]
            logger.info(f"Loaded {len(proxies)} proxies from {proxy_file}")
            return proxies
        except FileNotFoundError:
            logger.error(f"Proxy file not found: {proxy_file}")
        except Exception as e:
            logger.error(f"Error reading proxy file {proxy_file}: {e}")

    # Method 4: Fallback - no proxies (development mode)
    logger.warning("No proxy configuration found. Running without proxies (development mode)")
    logger.warning("For production, set PROXY_URL, PROXY_LIST, or PROXY_FILE environment variable")
    return proxies


def validate_proxy_format(proxy: str) -> bool:
    """
    Validate proxy URL format.

    Args:
        proxy: Proxy URL string

    Returns:
        bool: True if format is valid
    """
    if not proxy:
        return False

    # Basic validation - should contain host:port or be full URL
    if '://' in proxy:
        # Full URL format: http://user:pass@host:port
        return proxy.startswith(('http://', 'https://'))
    else:
        # Simple format: host:port
        parts = proxy.split(':')
        return len(parts) == 2 and parts[1].isdigit()

    return False


def get_proxy_auth() -> Optional[tuple]:
    """
    Get proxy authentication credentials from environment.

    Returns:
        Optional[tuple]: (username, password) or None
    """
    username = os.getenv('PROXY_USERNAME')
    password = os.getenv('PROXY_PASSWORD')

    if username and password:
        return (username, password)
    return None
