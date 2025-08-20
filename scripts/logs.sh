#!/bin/bash

# Logs script for Seele project
# This script provides easy access to application logs

set -e

# Default values
SERVICE="all"
FOLLOW=false
LINES=100

# Parse command line arguments
while [[ $# -gt 0 ]]; do
    case $1 in
        -s|--service)
            SERVICE="$2"
            shift 2
            ;;
        -f|--follow)
            FOLLOW=true
            shift
            ;;
        -n|--lines)
            LINES="$2"
            shift 2
            ;;
        -h|--help)
            echo "Usage: $0 [OPTIONS]"
            echo "Options:"
            echo "  -s, --service SERVICE   Show logs for specific service (all, backend, frontend, database, cache)"
            echo "  -f, --follow           Follow log output"
            echo "  -n, --lines LINES      Number of lines to show (default: 100)"
            echo "  -h, --help             Show this help message"
            exit 0
            ;;
        *)
            echo "Unknown option: $1"
            exit 1
            ;;
    esac
done

echo "📋 Showing logs for: $SERVICE"

# Build docker-compose logs command
CMD="docker-compose logs"

if [ "$FOLLOW" = true ]; then
    CMD="$CMD -f"
fi

CMD="$CMD --tail=$LINES"

if [ "$SERVICE" != "all" ]; then
    # Validate service name
    case $SERVICE in
        backend|frontend|database|cache)
            CMD="$CMD $SERVICE"
            ;;
        *)
            echo "❌ Invalid service name: $SERVICE"
            echo "Valid services: all, backend, frontend, database, cache"
            exit 1
            ;;
    esac
fi

# Execute the command
echo "🚀 Executing: $CMD"
eval $CMD