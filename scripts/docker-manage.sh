#!/bin/bash

# Seele Docker Management Script
# This script provides easy commands to manage the Seele application containers

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Project configuration
PROJECT_NAME="seele"
COMPOSE_FILE="docker-compose.yml"
ENV_FILE=".env"

# Function to print colored output
print_status() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

print_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

print_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# Function to check if Docker is running
check_docker() {
    if ! docker info > /dev/null 2>&1; then
        print_error "Docker is not running. Please start Docker and try again."
        exit 1
    fi
}

# Function to check if .env file exists
check_env_file() {
    if [ ! -f "$ENV_FILE" ]; then
        print_warning ".env file not found. Creating from .env.example..."
        if [ -f ".env.example" ]; then
            cp .env.example .env
            print_success ".env file created. Please review and update the values."
        else
            print_error ".env.example file not found. Please create .env file manually."
            exit 1
        fi
    fi
}

# Function to build all services
build() {
    print_status "Building all services..."
    docker-compose -f $COMPOSE_FILE build --no-cache
    print_success "All services built successfully!"
}

# Function to start all services
start() {
    print_status "Starting all services..."
    docker-compose -f $COMPOSE_FILE up -d
    print_success "All services started successfully!"
    print_status "Services are available at:"
    echo "  - Frontend: http://localhost:3000"
    echo "  - Backend API: http://localhost:8000"
    echo "  - Database: localhost:5432"
    echo "  - Redis: localhost:6379"
}

# Function to stop all services
stop() {
    print_status "Stopping all services..."
    docker-compose -f $COMPOSE_FILE down
    print_success "All services stopped successfully!"
}

# Function to restart all services
restart() {
    print_status "Restarting all services..."
    stop
    start
}

# Function to show logs
logs() {
    local service=${1:-}
    if [ -z "$service" ]; then
        print_status "Showing logs for all services..."
        docker-compose -f $COMPOSE_FILE logs -f
    else
        print_status "Showing logs for $service..."
        docker-compose -f $COMPOSE_FILE logs -f $service
    fi
}

# Function to show status
status() {
    print_status "Service status:"
    docker-compose -f $COMPOSE_FILE ps
}

# Function to clean up
clean() {
    print_status "Cleaning up containers, networks, and volumes..."
    docker-compose -f $COMPOSE_FILE down -v --remove-orphans
    docker system prune -f
    print_success "Cleanup completed!"
}

# Function to run database migrations
migrate() {
    print_status "Running database migrations..."
    docker-compose -f $COMPOSE_FILE exec backend alembic upgrade head
    print_success "Database migrations completed!"
}

# Function to create a new migration
create_migration() {
    local message=${1:-"Auto migration"}
    print_status "Creating new migration: $message"
    docker-compose -f $COMPOSE_FILE exec backend alembic revision --autogenerate -m "$message"
    print_success "Migration created successfully!"
}

# Function to backup database
backup_db() {
    local backup_file="backup_$(date +%Y%m%d_%H%M%S).sql"
    print_status "Creating database backup: $backup_file"
    docker-compose -f $COMPOSE_FILE exec database pg_dump -U seele_user seele > "backups/$backup_file"
    print_success "Database backup created: backups/$backup_file"
}

# Function to restore database
restore_db() {
    local backup_file=$1
    if [ -z "$backup_file" ]; then
        print_error "Please specify backup file to restore"
        exit 1
    fi
    print_status "Restoring database from: $backup_file"
    docker-compose -f $COMPOSE_FILE exec -T database psql -U seele_user seele < "$backup_file"
    print_success "Database restored successfully!"
}

# Function to show help
show_help() {
    echo "Seele Docker Management Script"
    echo ""
    echo "Usage: $0 [COMMAND] [OPTIONS]"
    echo ""
    echo "Commands:"
    echo "  build                 Build all services"
    echo "  start                 Start all services"
    echo "  stop                  Stop all services"
    echo "  restart               Restart all services"
    echo "  logs [service]        Show logs (all services or specific service)"
    echo "  status                Show service status"
    echo "  clean                 Clean up containers, networks, and volumes"
    echo "  migrate               Run database migrations"
    echo "  create-migration [msg] Create new migration"
    echo "  backup-db             Create database backup"
    echo "  restore-db [file]     Restore database from backup"
    echo "  help                  Show this help message"
    echo ""
    echo "Examples:"
    echo "  $0 start              # Start all services"
    echo "  $0 logs backend       # Show backend logs"
    echo "  $0 create-migration \"Add user table\" # Create migration"
    echo "  $0 restore-db backups/backup_20231201_120000.sql"
}

# Main script logic
main() {
    check_docker
    check_env_file

    case "${1:-}" in
        build)
            build
            ;;
        start)
            start
            ;;
        stop)
            stop
            ;;
        restart)
            restart
            ;;
        logs)
            logs "$2"
            ;;
        status)
            status
            ;;
        clean)
            clean
            ;;
        migrate)
            migrate
            ;;
        create-migration)
            create_migration "$2"
            ;;
        backup-db)
            backup_db
            ;;
        restore-db)
            restore_db "$2"
            ;;
        help|--help|-h)
            show_help
            ;;
        "")
            print_error "No command specified"
            show_help
            exit 1
            ;;
        *)
            print_error "Unknown command: $1"
            show_help
            exit 1
            ;;
    esac
}

# Create backups directory if it doesn't exist
mkdir -p backups

# Run main function with all arguments
main "$@"