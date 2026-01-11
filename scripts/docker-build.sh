#!/bin/bash
# Docker image build script

set -e

echo "=========================================="
echo "🐳 Jenkins Log Analyzer - Docker Build"
echo "=========================================="

# Image tag
IMAGE_NAME="jenkins-log-analyzer"
IMAGE_TAG="${1:-latest}"

echo "📦 Building Docker image: ${IMAGE_NAME}:${IMAGE_TAG}"

# Build image
docker build -t ${IMAGE_NAME}:${IMAGE_TAG} .

echo "✅ Build completed!"
echo ""
echo "📋 Image info:"
docker images ${IMAGE_NAME}:${IMAGE_TAG}

echo ""
echo "🚀 To run the container:"
echo "   docker run -d -p 5000:5000 --name ${IMAGE_NAME} ${IMAGE_NAME}:${IMAGE_TAG}"
echo ""
echo "📊 To run with docker-compose:"
echo "   docker-compose up -d"

