#!/bin/bash
# Script to download and load Docker image on EC2 instance

set -e

IMAGE_NAME="nyxo-backend:latest"
IMAGE_FILE="nyxo-backend-latest.tar"
S3_BUCKET="${S3_BUCKET:-your-bucket-name}"
S3_KEY="${S3_KEY:-docker-images/nyxo-backend-latest.tar}"

echo "📥 Downloading image from S3..."
aws s3 cp s3://${S3_BUCKET}/${S3_KEY} ${IMAGE_FILE}

echo "📊 Image file size:"
ls -lh ${IMAGE_FILE}

echo "📦 Loading Docker image..."
docker load -i ${IMAGE_FILE}

echo "🏷️  Tagging image..."
docker tag ${IMAGE_NAME} ${IMAGE_NAME}

echo "✅ Image loaded successfully!"
echo ""
echo "Verify with: docker images | grep nyxo-backend"

# Optional: Clean up tar file
read -p "Delete ${IMAGE_FILE}? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm ${IMAGE_FILE}
    echo "🗑️  File deleted"
fi

