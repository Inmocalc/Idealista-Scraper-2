"""
Unit tests for Idealista Pipelines
"""

import pytest
import tempfile
import os
from scrapy.exceptions import DropItem
from idealista.items import IdealistaItem
from idealista.pipelines import (
    ValidationPipeline,
    CleaningPipeline,
    DeduplicationPipeline,
    JSONExportPipeline
)


class MockSpider:
    """Mock spider for testing"""
    name = "test_spider"


class TestValidationPipeline:
    """Test suite for ValidationPipeline"""

    @pytest.fixture
    def pipeline(self):
        """Create pipeline instance"""
        pipe = ValidationPipeline()
        pipe.open_spider(MockSpider())
        return pipe

    def test_valid_item(self, pipeline):
        """Test processing valid item"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            date="2025-10-30"
        )
        result = pipeline.process_item(item, MockSpider())
        assert result == item

    def test_missing_link(self, pipeline):
        """Test item without link raises DropItem"""
        item = IdealistaItem(price=250000.0)
        with pytest.raises(DropItem):
            pipeline.process_item(item, MockSpider())

    def test_missing_price(self, pipeline):
        """Test item without price raises DropItem"""
        item = IdealistaItem(link="https://www.idealista.com/inmueble/123")
        with pytest.raises(DropItem):
            pipeline.process_item(item, MockSpider())

    def test_invalid_price_zero(self, pipeline):
        """Test item with zero price raises DropItem"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=0
        )
        with pytest.raises(DropItem):
            pipeline.process_item(item, MockSpider())

    def test_invalid_price_negative(self, pipeline):
        """Test item with negative price raises DropItem"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=-1000
        )
        with pytest.raises(DropItem):
            pipeline.process_item(item, MockSpider())

    def test_invalid_rooms(self, pipeline):
        """Test item with invalid rooms is corrected"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            rooms="invalid"
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['rooms'] is None

    def test_negative_rooms(self, pipeline):
        """Test item with negative rooms is corrected"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            rooms=-1
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['rooms'] is None

    def test_invalid_sqft(self, pipeline):
        """Test item with invalid sqft is corrected"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            sqft_m2="invalid"
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['sqft_m2'] is None


class TestCleaningPipeline:
    """Test suite for CleaningPipeline"""

    @pytest.fixture
    def pipeline(self):
        """Create pipeline instance"""
        pipe = CleaningPipeline()
        pipe.open_spider(MockSpider())
        return pipe

    def test_clean_link_whitespace(self, pipeline):
        """Test cleaning link whitespace"""
        item = IdealistaItem(
            link="  https://www.idealista.com/inmueble/123  ",
            price=250000.0
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['link'] == "https://www.idealista.com/inmueble/123"

    def test_clean_address(self, pipeline):
        """Test cleaning address with extra whitespace"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            address="  Calle   de   Madrid  "
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['address'] == "Calle de Madrid"

    def test_clean_discount_zero(self, pipeline):
        """Test cleaning discount with zero value"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            discount="0"
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['discount'] == "0"

    def test_clean_discount_with_symbols(self, pipeline):
        """Test cleaning discount with symbols"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            discount="10.000 €"
        )
        result = pipeline.process_item(item, MockSpider())
        assert result['discount'] == "10000"

    def test_add_date_if_missing(self, pipeline):
        """Test adding date if missing"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0
        )
        result = pipeline.process_item(item, MockSpider())
        assert 'date' in result
        assert len(result['date']) == 10  # YYYY-MM-DD format


class TestDeduplicationPipeline:
    """Test suite for DeduplicationPipeline"""

    @pytest.fixture
    def pipeline(self):
        """Create pipeline instance"""
        pipe = DeduplicationPipeline()
        pipe.open_spider(MockSpider())
        return pipe

    def test_unique_item(self, pipeline):
        """Test processing unique item"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0
        )
        result = pipeline.process_item(item, MockSpider())
        assert result == item

    def test_duplicate_item(self, pipeline):
        """Test duplicate item raises DropItem"""
        item1 = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0
        )
        item2 = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=260000.0
        )

        # First item should pass
        pipeline.process_item(item1, MockSpider())

        # Second item (duplicate) should raise DropItem
        with pytest.raises(DropItem):
            pipeline.process_item(item2, MockSpider())

    def test_case_insensitive_duplicate(self, pipeline):
        """Test case-insensitive duplicate detection"""
        item1 = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0
        )
        item2 = IdealistaItem(
            link="HTTPS://WWW.IDEALISTA.COM/INMUEBLE/123",
            price=260000.0
        )

        # First item should pass
        pipeline.process_item(item1, MockSpider())

        # Second item (duplicate with different case) should raise DropItem
        with pytest.raises(DropItem):
            pipeline.process_item(item2, MockSpider())


class TestJSONExportPipeline:
    """Test suite for JSONExportPipeline"""

    @pytest.fixture
    def pipeline(self):
        """Create pipeline instance with temp directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            os.environ['JSON_EXPORT_DIR'] = tmpdir
            pipe = JSONExportPipeline()
            pipe.open_spider(MockSpider())
            yield pipe

    def test_export_item(self, pipeline):
        """Test exporting item to JSON file"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            address="Test Address",
            date="2025-10-30"
        )

        result = pipeline.process_item(item, MockSpider())

        # Item should be returned unchanged
        assert result == item

        # Check file was created
        export_dir = pipeline.export_dir
        date_dir = os.path.join(export_dir, "2025-10-30")
        assert os.path.exists(date_dir)

        # Check at least one JSON file was created
        json_files = [f for f in os.listdir(date_dir) if f.endswith('.json')]
        assert len(json_files) > 0

    def test_export_item_with_utf8(self, pipeline):
        """Test exporting item with UTF-8 characters"""
        item = IdealistaItem(
            link="https://www.idealista.com/inmueble/123",
            price=250000.0,
            address="Calle de José María, Madrid",
            date="2025-10-30"
        )

        result = pipeline.process_item(item, MockSpider())
        assert result == item

        # Verify UTF-8 characters are preserved
        export_dir = pipeline.export_dir
        date_dir = os.path.join(export_dir, "2025-10-30")
        json_files = [f for f in os.listdir(date_dir) if f.endswith('.json')]

        if json_files:
            import json
            with open(os.path.join(date_dir, json_files[0]), 'r', encoding='utf-8') as f:
                data = json.load(f)
                assert "José" in data['address']
