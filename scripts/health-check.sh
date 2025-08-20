#!/bin/bash

# Health check script for Seele project
# This script verifies the health of all services

set -e

echo "🏥 Performing health check on Seele services..."

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Function to check service health
check_service_health() {
    local service=$1
    local url=$2
    local expected_status=${3:-200}
    
    echo -n "Checking $service... "
    
    if command -v curl >/dev/null 2>&1; then
        response=$(curl -s -o /dev/null -w "%{http_code}" "$url" 2>/dev/null || echo "000")
        
        if [ "$response" = "$expected_status" ]; then
            echo -e "${GREEN}✅ Healthy${NC}"
            return 0
        else
            echo -e "${RED}❌ Unhealthy (HTTP $response)${NC}"
            return 1
        fi
    else
        echo -e "${YELLOW}⚠️  curl not available, skipping HTTP check${NC}"
        return 0
    fi
}

# Function to check Docker container status
check_container_status() {
    local container=$1
    
    if docker-compose ps "$container" | grep -q "Up"; then
        local health=$(docker-compose ps "$container" | grep "$container" | awk '{print $4}')
        if [[ "$health" == *"healthy"* ]] || [[ "$health" == "Up" ]]; then
            echo -e "${GREEN}✅ Running${NC}"
            return 0
        else
            echo -e "${YELLOW}⚠️  Running but not healthy${NC}"
            return 1
        fi
    else
        echo -e "${RED}❌ Not running${NC}"
        return 1
    fi
}

# Check if Docker Compose is available
if ! command -v docker-compose >/dev/null 2>&1; then
    echo -e "${RED}❌ docker-compose is not available${NC}"
    exit 1
fi

# Load environment variables
if [ -f .env ]; then
    export $(cat .env | grep -v '^#' | xargs)
fi

echo "🐳 Checking Docker containers..."
echo "================================"

# Check container statuses
echo -n "Database container: "
check_container_status "database"
db_status=$?

echo -n "Cache container: "
check_container_status "cache"
cache_status=$?

echo -n "Backend container: "
check_container_status "backend"
backend_status=$?

echo -n "Frontend container: "
check_container_status "frontend"
frontend_status=$?

echo ""
echo "🌐 Checking HTTP endpoints..."
echo "=============================="

# Check HTTP endpoints
check_service_health "Backend API" "http://localhost:8000/api/v1/health"
api_status=$?

check_service_health "Frontend" "http://localhost:3000/health"
frontend_http_status=$?

check_service_health "API Documentation" "http://localhost:8000/docs"
docs_status=$?

echo ""
echo "📊 Health Check Summary"
echo "======================"

# Calculate overall status
total_checks=7
failed_checks=0

[ $db_status -ne 0 ] && ((failed_checks++))
[ $cache_status -ne 0 ] && ((failed_checks++))
[ $backend_status -ne 0 ] && ((failed_checks++))
[ $frontend_status -ne 0 ] && ((failed_checks++))
[ $api_status -ne 0 ] && ((failed_checks++))
[ $frontend_http_status -ne 0 ] && ((failed_checks++))
[ $docs_status -ne 0 ] && ((failed_checks++))

passed_checks=$((total_checks - failed_checks))

echo "Passed: $passed_checks/$total_checks"
echo "Failed: $failed_checks/$total_checks"

if [ $failed_checks -eq 0 ]; then
    echo -e "${GREEN}🎉 All services are healthy!${NC}"
    exit 0
else
    echo -e "${RED}⚠️  Some services are not healthy${NC}"
    echo ""
    echo "💡 Troubleshooting tips:"
    echo "   - Check logs: ./scripts/logs.sh"
    echo "   - Restart services: docker-compose restart"
    echo "   - Check configuration: docker-compose config"
    exit 1
fi