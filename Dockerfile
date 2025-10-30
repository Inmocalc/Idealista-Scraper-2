# Multi-stage build for production-ready Idealista Scraper
# Stage 1: Builder - Install dependencies
FROM python:3.11-slim as builder

# Metadata
LABEL maintainer="Iván Alejandro Marugán <hello@ialejandro.rocks>" \
      version="2.0" \
      description="Production-ready Idealista scraper with SQL and JSON export"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install build dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        build-essential \
        gcc \
        libpq-dev && \
    rm -rf /var/lib/apt/lists/*

# Create virtual environment
RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

# Copy and install Python dependencies
COPY requirements.txt /tmp/
RUN pip install --upgrade pip && \
    pip install -r /tmp/requirements.txt && \
    rm /tmp/requirements.txt


# Stage 2: Runtime - Minimal production image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

# Install runtime dependencies only
RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        libpq5 \
        ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Copy virtual environment from builder
COPY --from=builder /opt/venv /opt/venv

# Create non-root user for security
RUN useradd --create-home --uid 1000 scraper && \
    mkdir -p /app /data && \
    chown -R scraper:scraper /app /data

# Set working directory
WORKDIR /app

# Copy application files
COPY --chown=scraper:scraper idealista ./idealista
COPY --chown=scraper:scraper scrapy.cfg .
COPY --chown=scraper:scraper entrypoint.sh .

# Make entrypoint executable
RUN chmod +x entrypoint.sh

# Create data directories
RUN mkdir -p /data/json /data/logs && \
    chown -R scraper:scraper /data

# Switch to non-root user
USER scraper

# Volume for persistent data
VOLUME ["/data"]

# Health check (optional - checks if scrapy is available)
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import scrapy; print('OK')" || exit 1

# Default environment variables (can be overridden)
ENV LOG_LEVEL=INFO \
    DATABASE_URL=sqlite:///data/idealista.db \
    JSON_EXPORT_DIR=/data/json \
    LOG_FILE=/data/logs/scrapy.log

# Entrypoint
ENTRYPOINT ["bash", "entrypoint.sh"]

# Default command (can be overridden)
CMD ["idealista"]
