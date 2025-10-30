#!/bin/bash
set -e

# Production-ready entrypoint for Idealista Scraper
# Supports database and JSON export (no CSV export by default)

echo "========================================="
echo "Idealista Scraper - Production Mode"
echo "========================================="

# Display configuration
echo "Configuration:"
echo "  - Database: ${DATABASE_URL:-sqlite:///data/idealista.db}"
echo "  - JSON Export: ${JSON_EXPORT_DIR:-/data/json}"
echo "  - Log Level: ${LOG_LEVEL:-INFO}"
echo "  - Log File: ${LOG_FILE:-/data/logs/scrapy.log}"
echo "  - Start URL: ${IDEALISTA_START_URL:-default}"
echo "  - Proxy: ${PROXY_URL:-none}"
echo "========================================="

# Create necessary directories
mkdir -p /data/json /data/logs

# Run scrapy spider
# Note: CSV export is removed by default since we're using SQL + JSON
# To enable CSV export, add: -o /data/output.csv -t csv
echo "Starting spider..."
scrapy crawl idealista

echo "========================================="
echo "Spider finished!"
echo "========================================="

# Display statistics if database exists
if [ -f "/data/idealista.db" ]; then
    echo "Database statistics:"
    python3 << EOF
try:
    from sqlalchemy import create_engine, func
    from idealista.pipelines import PropertyListing, Base
    engine = create_engine('sqlite:///data/idealista.db')
    from sqlalchemy.orm import sessionmaker
    Session = sessionmaker(bind=engine)
    session = Session()
    count = session.query(func.count(PropertyListing.id)).scalar()
    print(f"  Total properties in database: {count}")
    session.close()
except Exception as e:
    print(f"  Could not read database: {e}")
EOF
fi

# Count JSON files
json_count=$(find /data/json -name "*.json" 2>/dev/null | wc -l)
echo "Total JSON files exported: ${json_count}"

echo "========================================="
