#!/bin/bash

# Deploy script for Seele project
# This script deploys the application using Docker Compose

set -e

ENVIRONMENT=${1:-development}
echo "🚀 Deploying Seele project to $ENVIRONMENT environment..."

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

# Function to check service health
check_health() {
    local service=$1
    local max_attempts=30
    local attempt=1
    
    echo "🔍 Checking health of $service..."
    
    while [ $attempt -le $max_attempts ]; do
        if docker-compose ps $service | grep -q "healthy\|Up"; then
            echo "✅ $service is healthy"
            return 0
        fi
        
        echo "⏳ Waiting for $service to be healthy (attempt $attempt/$max_attempts)..."
        sleep 10
        attempt=$((attempt + 1))
    done
    
    echo "❌ $service failed to become healthy"
    return 1
}

# Stop existing containers
echo "🛑 Stopping existing containers..."
docker-compose down

# Pull latest images if in production
if [ "$ENVIRONMENT" = "production" ]; then
    echo "📥 Pulling latest images..."
    docker-compose pull
fi

# Start services in order
echo "🏗️  Starting database and cache services..."
docker-compose up -d database cache

# Wait for database and cache to be healthy
check_health database
check_health cache

# Run database migrations
echo "🗃️  Running database migrations..."
docker-compose run --rm backend alembic upgrade head

# Start backend service
echo "🏗️  Starting backend service..."
docker-compose up -d backend

# Wait for backend to be healthy
check_health backend

# Start frontend service
echo "🏗️  Starting frontend service..."
docker-compose up -d frontend

# Wait for frontend to be healthy
check_health frontend

# Show status
echo "📊 Deployment status:"
docker-compose ps

echo "✅ Deployment completed successfully!"
echo "🌐 Application is available at:"
echo "   Frontend: http://localhost:3000"
echo "   Backend API: http://localhost:8000"
echo "   API Docs: http://localhost:8000/docs"