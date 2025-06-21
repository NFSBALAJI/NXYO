# Dockerfile for nyxo backend
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend code
COPY backend/ ./backend/
COPY api/ ./api/
COPY setup.py ./

# Expose port (adjust if your backend uses a different port)
EXPOSE 8000

# Set environment variables (add more as needed)
ENV PYTHONUNBUFFERED=1

# Default command (adjust if you use a different entrypoint)
CMD ["python", "api/main.py"]
