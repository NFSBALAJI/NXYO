#!/bin/bash
# Script to save Docker image and upload to S3

set -e

IMAGE_NAME="nyxo-backend:latest"
IMAGE_FILE="nyxo-backend-latest.tar"
S3_BUCKET="${S3_BUCKET:-your-bucket-name}"
S3_KEY="${S3_KEY:-docker-images/nyxo-backend-latest.tar}"

echo "📦 Saving Docker image ${IMAGE_NAME} to ${IMAGE_FILE}..."
docker save ${IMAGE_NAME} -o ${IMAGE_FILE}

echo "📊 Image file size:"
ls -lh ${IMAGE_FILE}

echo "☁️  Uploading to s3://${S3_BUCKET}/${S3_KEY}..."
aws s3 cp ${IMAGE_FILE} s3://${S3_BUCKET}/${S3_KEY}

echo "✅ Upload complete!"
echo ""
echo "To load on EC2, run:"
echo "  aws s3 cp s3://${S3_BUCKET}/${S3_KEY} ${IMAGE_FILE}"
echo "  docker load -i ${IMAGE_FILE}"
echo "  docker tag ${IMAGE_NAME} nyxo-backend:latest"

# Optional: Clean up local file
read -p "Delete local ${IMAGE_FILE}? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    rm ${IMAGE_FILE}
    echo "🗑️  Local file deleted"
fi

