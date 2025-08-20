#!/bin/bash

# Build script for Seele project
# This script builds all Docker images for the project

set -e

echo "🚀 Building Seele project images..."

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Build backend image
echo "📦 Building backend image..."
docker build -f docker/backend/Dockerfile -t seele-backend:latest .

# Build frontend image
echo "📦 Building frontend image..."
docker build -f docker/frontend/Dockerfile -t seele-frontend:latest .

# Tag images with version if provided
if [ ! -z "$1" ]; then
    VERSION=$1
    echo "🏷️  Tagging images with version: $VERSION"
    docker tag seele-backend:latest seele-backend:$VERSION
    docker tag seele-frontend:latest seele-frontend:$VERSION
fi

# Clean up dangling images
echo "🧹 Cleaning up dangling images..."
docker image prune -f

echo "✅ Build completed successfully!"
echo "📋 Available images:"
docker images | grep seele