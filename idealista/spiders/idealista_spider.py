"""
Idealista Spider - Production-ready web scraper for idealista.com

Author: David Carrasco (original)
Updated: Production refactoring with robust error handling

Features:
- Robust error handling and fallback mechanisms
- UTF-8 encoding support
- Configurable selectors with fallbacks
- Comprehensive logging
- Data validation before yielding items
"""

import os
import scrapy
from idealista.items import IdealistaItem
from scrapy.spiders import CrawlSpider, Rule
from scrapy.linkextractors import LinkExtractor
from datetime import datetime
from typing import Optional, List
import logging

# Configure logger
logger = logging.getLogger(__name__)


class IdealistaSpider(CrawlSpider):
    """
    Spider for scraping real estate listings from idealista.com

    Crawls property listings and extracts:
    - Link, price, address, size (sqft_m2)
    - Number of rooms, discount info, floor and elevator details
    """

    name = "idealista"
    allowed_domains = ["idealista.com"]

    # XPath Selectors (extracted as constants for maintainability)
    SELECTORS = {
        'item_container': "//*[@class='item-info-container']",
        'price': "//*[@class='row price-row clearfix']/span[@class='item-price h2-simulated']/text()",
        'discount_row': "//*[@class='row price-row clearfix']",
        'discount': "./*[@class='item-price-down icon-pricedown']/text()",
        'link': 'a/@href',
        'title': 'a/@title',
        'rooms': 'span[@class="item-detail"]/small[contains(text(),"hab.")]/../text()',
        'rooms_check': 'span[@class="item-detail"]/small[contains(text(),"hab.")]',
        'sqft': 'span[@class="item-detail"]/small[starts-with(text(),"m")]/../text()',
        'sqft_check': 'span[@class="item-detail"]/small[starts-with(text(),"m")]',
        'floor': 'string(span[@class="item-detail"][last()])',
        'pagination': "//a[@class='icon-arrow-right-after']",
    }

    # Default start URL (can be overridden via environment variable)
    default_start_url = 'https://www.idealista.com/venta-viviendas/madrid/carabanchel/'
    start_urls = [os.getenv('IDEALISTA_START_URL', default_start_url)]

    # Base URL for constructing full links
    base_url = 'https://www.idealista.com'

    # Pagination rules
    rules = (
        Rule(
            LinkExtractor(restrict_xpaths=(SELECTORS['pagination'],)),
            callback='parse_flats',
            follow=True
        ),
    )

    def __init__(self, *args, **kwargs):
        """Initialize spider with logging"""
        super(IdealistaSpider, self).__init__(*args, **kwargs)
        logger.info(f"Initializing {self.name} spider")
        logger.info(f"Start URLs: {self.start_urls}")
        logger.info(f"Base URL: {self.base_url}")

    def parse_flats(self, response):
        """
        Parse property listings from response.

        Args:
            response: Scrapy response object

        Yields:
            IdealistaItem: Parsed property data
        """
        logger.info(f"Parsing page: {response.url}")

        # Extract all property containers
        info_flats_xpath = response.xpath(self.SELECTORS['item_container'])
        prices_flats_xpath = response.xpath(self.SELECTORS['price'])
        discounts_xpath = response.xpath(self.SELECTORS['discount_row'])

        # Log extraction counts
        num_items = len(info_flats_xpath)
        logger.info(f"Found {num_items} property listings on page")

        if num_items == 0:
            logger.warning(f"No properties found on {response.url} - HTML structure may have changed")
            return

        # Extract data with error handling
        links = self._extract_links(info_flats_xpath)
        prices = self._extract_prices(prices_flats_xpath)
        discounts = self._extract_discounts(discounts_xpath)
        addresses = self._extract_addresses(info_flats_xpath)
        rooms = self._extract_rooms(info_flats_xpath)
        sqfts_m2 = self._extract_sqfts(info_flats_xpath)
        floors_elevator = self._extract_floors(info_flats_xpath)

        # Validate all lists have same length
        data_lengths = [
            len(links), len(prices), len(addresses), len(discounts),
            len(sqfts_m2), len(rooms), len(floors_elevator)
        ]

        if len(set(data_lengths)) > 1:
            logger.error(f"Data length mismatch: {data_lengths}")
            logger.error(f"Links: {len(links)}, Prices: {len(prices)}, Addresses: {len(addresses)}")
            # Continue with minimum length to avoid data loss
            min_length = min(data_lengths)
            logger.warning(f"Truncating to minimum length: {min_length}")
            links = links[:min_length]
            prices = prices[:min_length]
            addresses = addresses[:min_length]
            discounts = discounts[:min_length]
            sqfts_m2 = sqfts_m2[:min_length]
            rooms = rooms[:min_length]
            floors_elevator = floors_elevator[:min_length]

        # Create and yield items
        items_yielded = 0
        for flat_data in zip(links, prices, addresses, discounts, sqfts_m2, rooms, floors_elevator):
            link, price, address, discount, sqft_m2, room_count, floor_elevator = flat_data

            # Skip invalid items (must have at least link and price)
            if not link or price is None:
                logger.warning(f"Skipping invalid item: link={link}, price={price}")
                continue

            try:
                item = IdealistaItem(
                    date=datetime.now().strftime('%Y-%m-%d'),
                    link=link,
                    price=price,
                    address=address,
                    discount=discount,
                    sqft_m2=sqft_m2,
                    rooms=room_count,
                    floor_elevator=floor_elevator
                )
                items_yielded += 1
                yield item
            except Exception as e:
                logger.error(f"Error creating item: {e}", exc_info=True)
                continue

        logger.info(f"Successfully yielded {items_yielded} items from {response.url}")

    def _extract_links(self, containers: List) -> List[str]:
        """Extract property links with error handling"""
        links = []
        for container in containers:
            try:
                href_list = container.xpath(self.SELECTORS['link']).extract()
                if href_list:
                    href = href_list[0]
                    full_link = self.base_url + href if not href.startswith('http') else href
                    links.append(full_link)
                else:
                    logger.warning("Link not found in container")
                    links.append(None)
            except Exception as e:
                logger.error(f"Error extracting link: {e}")
                links.append(None)
        return links

    def _extract_prices(self, price_elements: List) -> List[Optional[float]]:
        """Extract and parse prices with error handling"""
        prices = []
        for price_elem in price_elements:
            try:
                price_str = price_elem.extract().replace('.', '').replace('€', '').strip()
                price_float = float(price_str)
                prices.append(price_float)
            except (ValueError, AttributeError) as e:
                logger.warning(f"Error parsing price '{price_elem.extract()}': {e}")
                prices.append(None)
        return prices

    def _extract_discounts(self, discount_rows: List) -> List[str]:
        """Extract discount information with error handling"""
        discounts = []
        for discount_row in discount_rows:
            try:
                discount_list = discount_row.xpath(self.SELECTORS['discount']).extract()
                if discount_list:
                    discount_str = discount_list[0].replace('.', '').strip().split(' ')[0]
                    discounts.append(discount_str)
                else:
                    discounts.append('0')
            except Exception as e:
                logger.warning(f"Error extracting discount: {e}")
                discounts.append('0')
        return discounts

    def _extract_addresses(self, containers: List) -> List[str]:
        """Extract addresses with UTF-8 support and error handling"""
        addresses = []
        for container in containers:
            try:
                title_list = container.xpath(self.SELECTORS['title']).extract()
                if title_list:
                    # No .encode('iso-8859-1') - Scrapy handles UTF-8 natively
                    address = title_list[0]
                    addresses.append(address)
                else:
                    logger.warning("Address not found in container")
                    addresses.append("Unknown")
            except Exception as e:
                logger.error(f"Error extracting address: {e}")
                addresses.append("Unknown")
        return addresses

    def _extract_rooms(self, containers: List) -> List[Optional[int]]:
        """Extract room count with error handling"""
        rooms = []
        for container in containers:
            try:
                has_rooms = container.xpath(self.SELECTORS['rooms_check'])
                if has_rooms:
                    room_str = container.xpath(self.SELECTORS['rooms']).extract()[0].strip()
                    room_count = int(room_str)
                    rooms.append(room_count)
                else:
                    rooms.append(None)
            except (ValueError, IndexError) as e:
                logger.warning(f"Error extracting rooms: {e}")
                rooms.append(None)
        return rooms

    def _extract_sqfts(self, containers: List) -> List[Optional[float]]:
        """Extract square footage with error handling"""
        sqfts = []
        for container in containers:
            try:
                has_sqft = container.xpath(self.SELECTORS['sqft_check'])
                if has_sqft:
                    sqft_str = container.xpath(self.SELECTORS['sqft']).extract()[0].replace('.', '').strip()
                    sqft_float = float(sqft_str)
                    sqfts.append(sqft_float)
                else:
                    sqfts.append(None)
            except (ValueError, IndexError) as e:
                logger.warning(f"Error extracting sqft: {e}")
                sqfts.append(None)
        return sqfts

    def _extract_floors(self, containers: List) -> List[str]:
        """Extract floor and elevator info with error handling"""
        floors = []
        for container in containers:
            try:
                floor_list = container.xpath(self.SELECTORS['floor']).extract()
                if floor_list:
                    floor_info = floor_list[0].strip()
                    floors.append(floor_info)
                else:
                    floors.append("")
            except Exception as e:
                logger.warning(f"Error extracting floor: {e}")
                floors.append("")
        return floors

    # Override parse_start_url to use the same parser for first page
    parse_start_url = parse_flats

    def closed(self, reason):
        """Called when spider closes - log final stats"""
        logger.info(f"Spider closed: {reason}")
        logger.info(f"Total items scraped: {self.crawler.stats.get_value('item_scraped_count', 0)}")
        logger.info(f"Total requests: {self.crawler.stats.get_value('downloader/request_count', 0)}")
        logger.info(f"Total responses: {self.crawler.stats.get_value('downloader/response_count', 0)}")
