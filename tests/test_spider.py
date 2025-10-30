"""
Unit tests for Idealista Spider
"""

import pytest
from scrapy.http import Response, Request, HtmlResponse
from idealista.spiders.idealista_spider import IdealistaSpider
from idealista.items import IdealistaItem


class TestIdealistaSpider:
    """Test suite for IdealistaSpider"""

    @pytest.fixture
    def spider(self):
        """Create spider instance for testing"""
        return IdealistaSpider()

    def test_spider_name(self, spider):
        """Test spider has correct name"""
        assert spider.name == "idealista"

    def test_allowed_domains(self, spider):
        """Test spider has correct allowed domains"""
        assert "idealista.com" in spider.allowed_domains

    def test_start_urls(self, spider):
        """Test spider has start URLs configured"""
        assert len(spider.start_urls) > 0
        assert "idealista.com" in spider.start_urls[0]

    def test_base_url(self, spider):
        """Test spider has correct base URL"""
        assert spider.base_url == "https://www.idealista.com"

    def test_selectors_defined(self, spider):
        """Test spider has all required selectors defined"""
        required_selectors = [
            'item_container', 'price', 'discount_row', 'link',
            'title', 'rooms', 'sqft', 'floor', 'pagination'
        ]
        for selector in required_selectors:
            assert selector in spider.SELECTORS

    def test_extract_links(self, spider):
        """Test link extraction with valid data"""
        # Mock container with link
        html = '<div><a href="/propiedad/123">Property</a></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        links = spider._extract_links(containers)
        assert len(links) == 1
        assert links[0].startswith('https://www.idealista.com')

    def test_extract_prices_valid(self, spider):
        """Test price extraction with valid data"""
        html = '<span>250.000</span>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        price_elements = response.xpath('//span/text()')

        prices = spider._extract_prices(price_elements)
        assert len(prices) == 1
        assert prices[0] == 250000.0

    def test_extract_prices_invalid(self, spider):
        """Test price extraction with invalid data"""
        html = '<span>invalid</span>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        price_elements = response.xpath('//span/text()')

        prices = spider._extract_prices(price_elements)
        assert len(prices) == 1
        assert prices[0] is None

    def test_extract_addresses(self, spider):
        """Test address extraction with UTF-8 characters"""
        html = '<div><a title="Calle de José, Madrid">Link</a></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        addresses = spider._extract_addresses(containers)
        assert len(addresses) == 1
        assert "José" in addresses[0]
        assert "Madrid" in addresses[0]

    def test_extract_rooms_valid(self, spider):
        """Test room extraction with valid data"""
        html = '<div><span class="item-detail"><small>hab.</small>3</span></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        rooms = spider._extract_rooms(containers)
        assert len(rooms) == 1
        assert rooms[0] == 3

    def test_extract_rooms_missing(self, spider):
        """Test room extraction when data is missing"""
        html = '<div><span class="item-detail">No rooms</span></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        rooms = spider._extract_rooms(containers)
        assert len(rooms) == 1
        assert rooms[0] is None

    def test_extract_sqfts_valid(self, spider):
        """Test sqft extraction with valid data"""
        html = '<div><span class="item-detail"><small>m</small>85</span></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        sqfts = spider._extract_sqfts(containers)
        assert len(sqfts) == 1
        assert sqfts[0] == 85.0

    def test_extract_floors(self, spider):
        """Test floor extraction"""
        html = '<div><span class="item-detail">2ª planta con ascensor</span></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        containers = response.xpath('//div')

        floors = spider._extract_floors(containers)
        assert len(floors) == 1
        assert "ascensor" in floors[0]

    def test_extract_discounts_with_discount(self, spider):
        """Test discount extraction when discount exists"""
        html = '<div class="row price-row clearfix"><span class="item-price-down icon-pricedown">10.000 €</span></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        discount_rows = response.xpath('//div')

        discounts = spider._extract_discounts(discount_rows)
        assert len(discounts) == 1
        assert discounts[0] == '10000'

    def test_extract_discounts_no_discount(self, spider):
        """Test discount extraction when no discount"""
        html = '<div class="row price-row clearfix"></div>'
        response = HtmlResponse(url='http://test.com', body=html.encode('utf-8'))
        discount_rows = response.xpath('//div')

        discounts = spider._extract_discounts(discount_rows)
        assert len(discounts) == 1
        assert discounts[0] == '0'
