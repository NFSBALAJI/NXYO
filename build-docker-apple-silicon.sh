#!/bin/bash

# Script to build Docker image for Apple Silicon (M1/M2/M3 Macs)
# Usage: ./build-docker-apple-silicon.sh [version]
# Example: ./build-docker-apple-silicon.sh 1.0.0

set -e

VERSION=${1:-latest}
IMAGE_NAME="nyxo-backend"
FULL_IMAGE_NAME="${IMAGE_NAME}:${VERSION}"
LATEST_IMAGE_NAME="${IMAGE_NAME}:latest"

echo "🍎 Building Docker image for Apple Silicon (arm64): ${FULL_IMAGE_NAME}"

# Build the Docker image for ARM64 (Apple Silicon)
docker build --platform linux/arm64 -t "${FULL_IMAGE_NAME}" .

# Also tag as latest
docker tag "${FULL_IMAGE_NAME}" "${LATEST_IMAGE_NAME}"

echo ""
echo "✅ Successfully built and tagged:"
echo "  - ${FULL_IMAGE_NAME}"
echo "  - ${LATEST_IMAGE_NAME}"
echo ""
echo "⚠️  Note: This image is for local development on Apple Silicon only."
echo "   For EC2 deployment, use: ./build-docker.sh"

