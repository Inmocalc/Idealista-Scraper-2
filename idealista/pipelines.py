# -*- coding: utf-8 -*-

"""
Item pipelines for Idealista Scraper.

Pipeline order:
1. ValidationPipeline (100) - Validate item data
2. CleaningPipeline (200) - Clean and normalize data
3. DeduplicationPipeline (300) - Filter duplicate items
4. DatabasePipeline (400) - Store in SQL database
5. JSONExportPipeline (500) - Export to JSON files

All pipelines implement robust error handling and logging.
"""

import os
import json
import logging
import hashlib
from datetime import datetime
from typing import Optional, Set
from scrapy import Spider
from scrapy.exceptions import DropItem
from idealista.items import IdealistaItem

# Database imports (SQLAlchemy)
try:
    from sqlalchemy import create_engine, Column, String, Float, Integer, DateTime, Text
    from sqlalchemy.ext.declarative import declarative_base
    from sqlalchemy.orm import sessionmaker
    SQLALCHEMY_AVAILABLE = True
except ImportError:
    SQLALCHEMY_AVAILABLE = False
    logging.warning("SQLAlchemy not available. Database pipeline will be disabled.")

logger = logging.getLogger(__name__)

# SQLAlchemy Base
Base = declarative_base() if SQLALCHEMY_AVAILABLE else None


class PropertyListing(Base):
    """SQLAlchemy model for property listings"""
    __tablename__ = 'property_listings'

    id = Column(Integer, primary_key=True, autoincrement=True)
    link = Column(String(500), unique=True, nullable=False, index=True)
    link_hash = Column(String(64), unique=True, nullable=False, index=True)
    date = Column(String(20), nullable=False)
    price = Column(Float, nullable=False)
    address = Column(Text, nullable=True)
    sqft_m2 = Column(Float, nullable=True)
    rooms = Column(Integer, nullable=True)
    discount = Column(String(50), nullable=True)
    floor_elevator = Column(Text, nullable=True)
    scraped_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    def __repr__(self):
        return f"<PropertyListing(id={self.id}, link={self.link}, price={self.price})>"


class ValidationPipeline:
    """
    Validate item data before processing.

    Validates:
    - Required fields (link, price)
    - Data types (price is float/int, rooms is int)
    - Value ranges (price > 0, rooms >= 0)
    """

    def __init__(self):
        self.items_validated = 0
        self.items_dropped = 0

    def open_spider(self, spider: Spider):
        logger.info(f"ValidationPipeline opened for spider: {spider.name}")

    def process_item(self, item: IdealistaItem, spider: Spider):
        """Validate item data"""

        # Check required fields
        if not item.get('link'):
            self.items_dropped += 1
            raise DropItem(f"Missing required field 'link'")

        if not item.get('price'):
            self.items_dropped += 1
            raise DropItem(f"Missing required field 'price' for {item.get('link')}")

        # Validate price
        try:
            price = float(item['price'])
            if price <= 0:
                self.items_dropped += 1
                raise DropItem(f"Invalid price {price} for {item.get('link')}")
        except (ValueError, TypeError):
            self.items_dropped += 1
            raise DropItem(f"Invalid price format '{item.get('price')}' for {item.get('link')}")

        # Validate rooms (if present)
        if item.get('rooms') is not None:
            try:
                rooms = int(item['rooms'])
                if rooms < 0:
                    logger.warning(f"Negative rooms count {rooms}, setting to None")
                    item['rooms'] = None
            except (ValueError, TypeError):
                logger.warning(f"Invalid rooms format '{item.get('rooms')}', setting to None")
                item['rooms'] = None

        # Validate sqft_m2 (if present)
        if item.get('sqft_m2') is not None:
            try:
                sqft = float(item['sqft_m2'])
                if sqft <= 0:
                    logger.warning(f"Invalid sqft_m2 {sqft}, setting to None")
                    item['sqft_m2'] = None
            except (ValueError, TypeError):
                logger.warning(f"Invalid sqft_m2 format '{item.get('sqft_m2')}', setting to None")
                item['sqft_m2'] = None

        self.items_validated += 1
        return item

    def close_spider(self, spider: Spider):
        logger.info(f"ValidationPipeline closed. Validated: {self.items_validated}, Dropped: {self.items_dropped}")


class CleaningPipeline:
    """
    Clean and normalize item data.

    Operations:
    - Strip whitespace from strings
    - Normalize addresses
    - Clean discount strings
    - Ensure consistent data formats
    """

    def __init__(self):
        self.items_cleaned = 0

    def open_spider(self, spider: Spider):
        logger.info(f"CleaningPipeline opened for spider: {spider.name}")

    def process_item(self, item: IdealistaItem, spider: Spider):
        """Clean item data"""

        # Clean string fields
        if item.get('link'):
            item['link'] = item['link'].strip()

        if item.get('address'):
            item['address'] = self._clean_address(item['address'])

        if item.get('discount'):
            item['discount'] = self._clean_discount(item['discount'])

        if item.get('floor_elevator'):
            item['floor_elevator'] = item['floor_elevator'].strip()

        # Ensure date is present
        if not item.get('date'):
            item['date'] = datetime.now().strftime('%Y-%m-%d')

        self.items_cleaned += 1
        return item

    def _clean_address(self, address: str) -> str:
        """Clean and normalize address string"""
        if not address:
            return "Unknown"
        # Remove extra whitespace
        address = ' '.join(address.split())
        return address.strip()

    def _clean_discount(self, discount: str) -> str:
        """Clean discount string"""
        if not discount or discount == '0':
            return '0'
        # Remove any non-numeric characters except decimal point
        discount = ''.join(c for c in discount if c.isdigit() or c == '.')
        return discount if discount else '0'

    def close_spider(self, spider: Spider):
        logger.info(f"CleaningPipeline closed. Cleaned: {self.items_cleaned} items")


class DeduplicationPipeline:
    """
    Filter duplicate items based on property link.

    Uses in-memory set to track seen links during current spider run.
    For persistent deduplication across runs, use DatabasePipeline.
    """

    def __init__(self):
        self.seen_links: Set[str] = set()
        self.items_processed = 0
        self.items_duplicated = 0

    def open_spider(self, spider: Spider):
        logger.info(f"DeduplicationPipeline opened for spider: {spider.name}")
        self.seen_links.clear()

    def process_item(self, item: IdealistaItem, spider: Spider):
        """Check for duplicate links"""
        link = item.get('link')

        if not link:
            # Should have been caught by validation, but just in case
            raise DropItem("Item has no link")

        # Normalize link for comparison
        link_normalized = link.strip().lower()

        if link_normalized in self.seen_links:
            self.items_duplicated += 1
            raise DropItem(f"Duplicate item found: {link}")

        self.seen_links.add(link_normalized)
        self.items_processed += 1
        return item

    def close_spider(self, spider: Spider):
        logger.info(f"DeduplicationPipeline closed. Processed: {self.items_processed}, Duplicates filtered: {self.items_duplicated}")


class DatabasePipeline:
    """
    Store items in SQL database.

    Supports:
    - SQLite (default) - file-based, no setup required
    - PostgreSQL - production-ready, configure via DATABASE_URL env var

    Features:
    - Automatic schema creation
    - Upsert logic (update if exists, insert if new)
    - Link hash for efficient duplicate checking
    - Timestamps for tracking
    """

    def __init__(self):
        self.engine = None
        self.Session = None
        self.items_inserted = 0
        self.items_updated = 0
        self.items_failed = 0

    def open_spider(self, spider: Spider):
        if not SQLALCHEMY_AVAILABLE:
            logger.error("SQLAlchemy not available. Install with: pip install sqlalchemy")
            return

        # Get database URL from settings or environment
        database_url = os.getenv('DATABASE_URL', 'sqlite:///data/idealista.db')

        # Create data directory if using SQLite
        if database_url.startswith('sqlite:///'):
            db_path = database_url.replace('sqlite:///', '')
            os.makedirs(os.path.dirname(db_path), exist_ok=True)

        logger.info(f"DatabasePipeline connecting to: {database_url}")

        try:
            # Create engine
            self.engine = create_engine(
                database_url,
                echo=False,  # Set to True for SQL debugging
                pool_pre_ping=True,  # Verify connections before using
            )

            # Create tables
            Base.metadata.create_all(self.engine)
            logger.info("Database tables created/verified")

            # Create session factory
            self.Session = sessionmaker(bind=self.engine)
            logger.info(f"DatabasePipeline opened for spider: {spider.name}")

        except Exception as e:
            logger.error(f"Failed to initialize database: {e}", exc_info=True)
            self.engine = None

    def process_item(self, item: IdealistaItem, spider: Spider):
        """Store item in database"""
        if not self.engine or not self.Session:
            logger.warning("Database not initialized, skipping item storage")
            return item

        session = self.Session()
        try:
            # Generate hash of link for efficient duplicate checking
            link_hash = hashlib.sha256(item['link'].encode('utf-8')).hexdigest()

            # Check if item already exists
            existing = session.query(PropertyListing).filter_by(link_hash=link_hash).first()

            if existing:
                # Update existing record
                existing.price = float(item['price'])
                existing.address = item.get('address')
                existing.sqft_m2 = float(item['sqft_m2']) if item.get('sqft_m2') else None
                existing.rooms = int(item['rooms']) if item.get('rooms') else None
                existing.discount = item.get('discount', '0')
                existing.floor_elevator = item.get('floor_elevator', '')
                existing.updated_at = datetime.utcnow()
                self.items_updated += 1
                logger.debug(f"Updated existing item: {item['link']}")
            else:
                # Insert new record
                property_listing = PropertyListing(
                    link=item['link'],
                    link_hash=link_hash,
                    date=item.get('date', datetime.now().strftime('%Y-%m-%d')),
                    price=float(item['price']),
                    address=item.get('address'),
                    sqft_m2=float(item['sqft_m2']) if item.get('sqft_m2') else None,
                    rooms=int(item['rooms']) if item.get('rooms') else None,
                    discount=item.get('discount', '0'),
                    floor_elevator=item.get('floor_elevator', ''),
                )
                session.add(property_listing)
                self.items_inserted += 1
                logger.debug(f"Inserted new item: {item['link']}")

            session.commit()

        except Exception as e:
            session.rollback()
            self.items_failed += 1
            logger.error(f"Database error for {item.get('link')}: {e}", exc_info=True)
        finally:
            session.close()

        return item

    def close_spider(self, spider: Spider):
        if self.engine:
            logger.info(f"DatabasePipeline closed. Inserted: {self.items_inserted}, Updated: {self.items_updated}, Failed: {self.items_failed}")
            self.engine.dispose()


class JSONExportPipeline:
    """
    Export items to JSON files.

    Features:
    - Individual JSON files per item (for easy parsing)
    - Organized by date in subdirectories
    - UTF-8 encoding with proper character support
    - Pretty-printed JSON for readability
    """

    def __init__(self):
        self.export_dir = None
        self.items_exported = 0
        self.items_failed = 0

    def open_spider(self, spider: Spider):
        # Get export directory from environment or use default
        self.export_dir = os.getenv('JSON_EXPORT_DIR', 'data/json')

        # Create export directory
        os.makedirs(self.export_dir, exist_ok=True)
        logger.info(f"JSONExportPipeline exporting to: {self.export_dir}")

    def process_item(self, item: IdealistaItem, spider: Spider):
        """Export item to JSON file"""
        try:
            # Create subdirectory for today's date
            date_str = item.get('date', datetime.now().strftime('%Y-%m-%d'))
            date_dir = os.path.join(self.export_dir, date_str)
            os.makedirs(date_dir, exist_ok=True)

            # Generate filename from link hash
            link_hash = hashlib.sha256(item['link'].encode('utf-8')).hexdigest()[:16]
            filename = f"property_{link_hash}.json"
            filepath = os.path.join(date_dir, filename)

            # Convert item to dict
            item_dict = dict(item)

            # Add metadata
            item_dict['exported_at'] = datetime.utcnow().isoformat()

            # Write JSON file
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(item_dict, f, ensure_ascii=False, indent=2)

            self.items_exported += 1
            logger.debug(f"Exported item to: {filepath}")

        except Exception as e:
            self.items_failed += 1
            logger.error(f"Failed to export item to JSON: {e}", exc_info=True)

        return item

    def close_spider(self, spider: Spider):
        logger.info(f"JSONExportPipeline closed. Exported: {self.items_exported}, Failed: {self.items_failed}")
