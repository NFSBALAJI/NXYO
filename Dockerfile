# Dockerfile for nyxo backend
FROM python:3.11-slim

# Set work directory
WORKDIR /app

# Install system dependencies including weasyprint requirements
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libpango-1.0-0 \
    libpangoft2-1.0-0 \
    libcairo2 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf2.0-0 \
    libffi-dev \
    shared-mime-info \
    libjpeg-dev \
    libopenjp2-7-dev \
    libpng-dev \
    libgif-dev \
    librsvg2-dev \
    libwebp-dev \
    libharfbuzz-dev \
    libfribidi-dev \
    libxcb1-dev \
    libxcb-render0-dev \
    libxcb-shape0-dev \
    libxcb-xfixes0-dev \
    libx11-dev \
    libxext-dev \
    libxrender-dev \
    libxss-dev \
    libxtst-dev \
    libxrandr-dev \
    libasound2-dev \
    libatk1.0-dev \
    libgtk-3-dev \
    libgirepository1.0-dev \
    libcairo2-dev \
    libpango1.0-dev \
    libglib2.0-dev \
    libgdk-pixbuf2.0-dev \
    libfreetype6-dev \
    libfontconfig1-dev \
    libtiff-dev \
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
