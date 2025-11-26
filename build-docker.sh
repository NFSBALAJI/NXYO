#!/bin/bash

# Script to build Docker image for EC2/Linux (amd64)
# Usage: ./build-docker.sh [version]
# Example: ./build-docker.sh 1.0.0

set -e

VERSION=${1:-latest}
IMAGE_NAME="nyxo-backend"
FULL_IMAGE_NAME="${IMAGE_NAME}:${VERSION}"
LATEST_IMAGE_NAME="${IMAGE_NAME}:latest"

echo "🐧 Building Docker image for EC2/Linux (amd64): ${FULL_IMAGE_NAME}"

# Build the Docker image for linux/amd64 (EC2 compatible)
docker build --platform linux/amd64 -t "${FULL_IMAGE_NAME}" .

# Also tag as latest
docker tag "${FULL_IMAGE_NAME}" "${LATEST_IMAGE_NAME}"

echo ""
echo "✅ Successfully built and tagged:"
echo "  - ${FULL_IMAGE_NAME}"
echo "  - ${LATEST_IMAGE_NAME}"
echo ""
echo "📦 This image is ready for EC2 deployment."
echo "   For local Apple Silicon development, use: ./build-docker-apple-silicon.sh"




