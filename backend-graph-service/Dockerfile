# Use Python 3.11 slim image as base
FROM python:3.11-slim

RUN groupadd -r appuser && useradd -r -g appuser appuser

# Set working directory
WORKDIR /app

# Install system dependencies required for psycopg2 and other packages
RUN apt-get update && apt-get --no-install-recommends install -y \
    build-essential \
    curl \
    gcc \
    libpq-dev \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY *.py ./

# Copy CSV files
COPY *.csv ./

# Set permissions for /app directory to allow read/write
# This ensures mounted volumes can be accessed
RUN chmod -R 777 /app

# Expose port 5000 (default Flask port)
EXPOSE 5000

# Set environment variables
ENV PYTHONUNBUFFERED=1

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD ["curl", "-f", "http://localhost:5000/"]


# Run the application with Gunicorn for production
# Added --preload to load app before forking workers (saves RAM & fixes timeout issues)
# A5 — Hapus --reload (production tidak butuh file watcher, hemat RAM)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "5000", "--workers", "2"]
