#!/bin/bash

# =============================================================================
# SEELE AUTOMATED DEPLOYMENT SCRIPT FOR CI/CD
# =============================================================================
# This script is designed to be called from CI/CD pipelines
# Supports multiple environments: development, staging, production

set -euo pipefail

# =============================================================================
# CONFIGURATION
# =============================================================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
LOG_FILE="${PROJECT_ROOT}/logs/deploy-$(date +%Y%m%d-%H%M%S).log"

# Default values
ENVIRONMENT="${ENVIRONMENT:-staging}"
IMAGE_TAG="${IMAGE_TAG:-latest}"
REGISTRY="${REGISTRY:-ghcr.io}"
IMAGE_NAME="${IMAGE_NAME:-seele}"
DRY_RUN="${DRY_RUN:-false}"
SKIP_TESTS="${SKIP_TESTS:-false}"
SKIP_BACKUP="${SKIP_BACKUP:-false}"
ROLLBACK_ON_FAILURE="${ROLLBACK_ON_FAILURE:-true}"

# Environment-specific configurations
case "$ENVIRONMENT" in
    "development")
        COMPOSE_FILE="docker-compose.yml"
        ENV_FILE=".env"
        HEALTH_CHECK_TIMEOUT=60
        ;;
    "staging")
        COMPOSE_FILE="docker-compose.staging.yml"
        ENV_FILE=".env.staging"
        HEALTH_CHECK_TIMEOUT=120
        ;;
    "production")
        COMPOSE_FILE="docker-compose.prod.yml"
        ENV_FILE=".env.production"
        HEALTH_CHECK_TIMEOUT=180
        ;;
    *)
        echo "❌ Error: Unknown environment '$ENVIRONMENT'"
        echo "Valid environments: development, staging, production"
        exit 1
        ;;
esac

# =============================================================================
# UTILITY FUNCTIONS
# =============================================================================

# Logging function
log() {
    local level="$1"
    shift
    local message="$*"
    local timestamp=$(date '+%Y-%m-%d %H:%M:%S')
    echo "[$timestamp] [$level] $message" | tee -a "$LOG_FILE"
}

log_info() { log "INFO" "$@"; }
log_warn() { log "WARN" "$@"; }
log_error() { log "ERROR" "$@"; }
log_success() { log "SUCCESS" "$@"; }

# Error handling
handle_error() {
    local exit_code=$?
    log_error "Deployment failed with exit code $exit_code"
    
    if [[ "$ROLLBACK_ON_FAILURE" == "true" && "$ENVIRONMENT" != "development" ]]; then
        log_warn "Initiating rollback..."
        rollback_deployment
    fi
    
    cleanup
    exit $exit_code
}

trap handle_error ERR

# Cleanup function
cleanup() {
    log_info "Performing cleanup..."
    # Remove temporary files if any
    rm -f /tmp/seele-deploy-*
}

trap cleanup EXIT

# Check if command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Wait for service to be healthy
wait_for_service() {
    local service="$1"
    local timeout="${2:-60}"
    local interval=5
    local elapsed=0
    
    log_info "Waiting for $service to be healthy (timeout: ${timeout}s)..."
    
    while [[ $elapsed -lt $timeout ]]; do
        if docker-compose -f "$COMPOSE_FILE" ps "$service" | grep -q "healthy\|Up"; then
            log_success "$service is healthy"
            return 0
        fi
        
        sleep $interval
        elapsed=$((elapsed + interval))
        echo -n "."
    done
    
    log_error "$service failed to become healthy within ${timeout}s"
    return 1
}

# Check service health via HTTP
check_http_health() {
    local url="$1"
    local timeout="${2:-30}"
    local interval=5
    local elapsed=0
    
    log_info "Checking HTTP health: $url"
    
    while [[ $elapsed -lt $timeout ]]; do
        if curl -sf "$url" >/dev/null 2>&1; then
            log_success "HTTP health check passed: $url"
            return 0
        fi
        
        sleep $interval
        elapsed=$((elapsed + interval))
    done
    
    log_error "HTTP health check failed: $url"
    return 1
}

# =============================================================================
# DEPLOYMENT FUNCTIONS
# =============================================================================

# Validate prerequisites
validate_prerequisites() {
    log_info "Validating prerequisites..."
    
    # Check required commands
    local required_commands=("docker" "docker-compose" "curl")
    for cmd in "${required_commands[@]}"; do
        if ! command_exists "$cmd"; then
            log_error "Required command not found: $cmd"
            exit 1
        fi
    done
    
    # Check if environment file exists
    if [[ ! -f "$PROJECT_ROOT/$ENV_FILE" ]]; then
        log_error "Environment file not found: $ENV_FILE"
        exit 1
    fi
    
    # Check if compose file exists
    if [[ ! -f "$PROJECT_ROOT/$COMPOSE_FILE" ]]; then
        log_error "Docker Compose file not found: $COMPOSE_FILE"
        exit 1
    fi
    
    # Validate environment variables
    source "$PROJECT_ROOT/$ENV_FILE"
    local required_vars=("DATABASE_PASSWORD" "REDIS_PASSWORD" "SECRET_KEY")
    for var in "${required_vars[@]}"; do
        if [[ -z "${!var:-}" ]]; then
            log_error "Required environment variable not set: $var"
            exit 1
        fi
    done
    
    log_success "Prerequisites validation passed"
}

# Create backup before deployment
create_backup() {
    if [[ "$SKIP_BACKUP" == "true" ]]; then
        log_info "Skipping backup (SKIP_BACKUP=true)"
        return 0
    fi
    
    log_info "Creating backup before deployment..."
    
    if [[ -f "$PROJECT_ROOT/scripts/backup.sh" ]]; then
        bash "$PROJECT_ROOT/scripts/backup.sh" || {
            log_warn "Backup failed, but continuing with deployment"
        }
    else
        log_warn "Backup script not found, skipping backup"
    fi
}

# Pull latest images
pull_images() {
    log_info "Pulling latest images..."
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would pull images with tag: $IMAGE_TAG"
        return 0
    fi
    
    # Set image tag in environment
    export IMAGE_TAG="$IMAGE_TAG"
    export REGISTRY="$REGISTRY"
    export IMAGE_NAME="$IMAGE_NAME"
    
    docker-compose -f "$COMPOSE_FILE" pull || {
        log_error "Failed to pull images"
        return 1
    }
    
    log_success "Images pulled successfully"
}

# Run pre-deployment tests
run_tests() {
    if [[ "$SKIP_TESTS" == "true" ]]; then
        log_info "Skipping tests (SKIP_TESTS=true)"
        return 0
    fi
    
    log_info "Running pre-deployment tests..."
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would run tests"
        return 0
    fi
    
    # Run smoke tests
    if [[ -f "$PROJECT_ROOT/scripts/run_tests.py" ]]; then
        cd "$PROJECT_ROOT"
        python scripts/run_tests.py --type smoke --environment "$ENVIRONMENT" || {
            log_error "Pre-deployment tests failed"
            return 1
        }
    else
        log_warn "Test script not found, skipping tests"
    fi
    
    log_success "Pre-deployment tests passed"
}

# Deploy services
deploy_services() {
    log_info "Deploying services..."
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would deploy services using $COMPOSE_FILE"
        return 0
    fi
    
    cd "$PROJECT_ROOT"
    
    # Load environment variables
    set -a
    source "$ENV_FILE"
    set +a
    
    # Stop existing services gracefully
    log_info "Stopping existing services..."
    docker-compose -f "$COMPOSE_FILE" down --timeout 30 || true
    
    # Start database and cache first
    log_info "Starting database and cache services..."
    docker-compose -f "$COMPOSE_FILE" up -d database cache
    
    # Wait for database and cache to be ready
    wait_for_service "database" 60
    wait_for_service "cache" 30
    
    # Run database migrations
    log_info "Running database migrations..."
    docker-compose -f "$COMPOSE_FILE" run --rm backend alembic upgrade head || {
        log_error "Database migration failed"
        return 1
    }
    
    # Start backend services
    log_info "Starting backend services..."
    docker-compose -f "$COMPOSE_FILE" up -d backend
    wait_for_service "backend" "$HEALTH_CHECK_TIMEOUT"
    
    # Start frontend services
    log_info "Starting frontend services..."
    docker-compose -f "$COMPOSE_FILE" up -d frontend
    wait_for_service "frontend" 60
    
    # Start monitoring services (if in production)
    if [[ "$ENVIRONMENT" == "production" ]]; then
        log_info "Starting monitoring services..."
        docker-compose -f "$COMPOSE_FILE" up -d prometheus grafana
        wait_for_service "prometheus" 30
        wait_for_service "grafana" 30
    fi
    
    log_success "Services deployed successfully"
}

# Verify deployment
verify_deployment() {
    log_info "Verifying deployment..."
    
    if [[ "$DRY_RUN" == "true" ]]; then
        log_info "[DRY RUN] Would verify deployment"
        return 0
    fi
    
    # Load environment variables for health check URLs
    source "$PROJECT_ROOT/$ENV_FILE"
    
    # Define health check URLs based on environment
    local backend_url
    local frontend_url
    
    case "$ENVIRONMENT" in
        "development")
            backend_url="http://localhost:8000/api/v1/health"
            frontend_url="http://localhost:3000/health"
            ;;
        "staging")
            backend_url="https://api-staging.seele.example.com/api/v1/health"
            frontend_url="https://staging.seele.example.com/health"
            ;;
        "production")
            backend_url="https://api.seele.example.com/api/v1/health"
            frontend_url="https://seele.example.com/health"
            ;;
    esac
    
    # Check backend health
    check_http_health "$backend_url" 60
    
    # Check frontend health
    check_http_health "$frontend_url" 30
    
    # Run post-deployment tests
    if [[ -f "$PROJECT_ROOT/scripts/run_tests.py" ]]; then
        log_info "Running post-deployment tests..."
        cd "$PROJECT_ROOT"
        python scripts/run_tests.py --type integration --environment "$ENVIRONMENT" || {
            log_warn "Post-deployment tests failed, but deployment is considered successful"
        }
    fi
    
    log_success "Deployment verification completed"
}

# Rollback deployment
rollback_deployment() {
    log_warn "Rolling back deployment..."
    
    # This is a simplified rollback - in production, you might want to:
    # 1. Restore from backup
    # 2. Deploy previous image tag
    # 3. Restore database from backup if needed
    
    cd "$PROJECT_ROOT"
    docker-compose -f "$COMPOSE_FILE" down
    
    # Try to start with previous configuration
    # This assumes you have a mechanism to track previous deployments
    log_warn "Rollback completed - manual intervention may be required"
}

# =============================================================================
# MAIN DEPLOYMENT FLOW
# =============================================================================

main() {
    log_info "Starting Seele deployment"
    log_info "Environment: $ENVIRONMENT"
    log_info "Image Tag: $IMAGE_TAG"
    log_info "Registry: $REGISTRY"
    log_info "Compose File: $COMPOSE_FILE"
    log_info "Dry Run: $DRY_RUN"
    
    # Create logs directory
    mkdir -p "$PROJECT_ROOT/logs"
    
    # Deployment steps
    validate_prerequisites
    create_backup
    pull_images
    run_tests
    deploy_services
    verify_deployment
    
    log_success "🎉 Deployment completed successfully!"
    log_info "Deployment log: $LOG_FILE"
    
    # Display service status
    if [[ "$DRY_RUN" != "true" ]]; then
        echo ""
        echo "📊 Service Status:"
        docker-compose -f "$COMPOSE_FILE" ps
        
        echo ""
        echo "🔗 Access URLs:"
        case "$ENVIRONMENT" in
            "development")
                echo "  Frontend: http://localhost:3000"
                echo "  Backend API: http://localhost:8000"
                echo "  API Docs: http://localhost:8000/docs"
                ;;
            "staging")
                echo "  Frontend: https://staging.seele.example.com"
                echo "  Backend API: https://api-staging.seele.example.com"
                echo "  API Docs: https://api-staging.seele.example.com/docs"
                ;;
            "production")
                echo "  Frontend: https://seele.example.com"
                echo "  Backend API: https://api.seele.example.com"
                echo "  API Docs: https://api.seele.example.com/docs"
                echo "  Monitoring: https://grafana.seele.example.com"
                ;;
        esac
    fi
}

# =============================================================================
# SCRIPT EXECUTION
# =============================================================================

# Show usage if help requested
if [[ "${1:-}" == "-h" || "${1:-}" == "--help" ]]; then
    cat << EOF
Seele Automated Deployment Script

Usage: $0 [options]

Environment Variables:
  ENVIRONMENT          Target environment (development|staging|production)
  IMAGE_TAG           Docker image tag to deploy (default: latest)
  REGISTRY            Container registry (default: ghcr.io)
  IMAGE_NAME          Image name (default: seele)
  DRY_RUN             Perform dry run without actual deployment (true|false)
  SKIP_TESTS          Skip pre/post deployment tests (true|false)
  SKIP_BACKUP         Skip backup creation (true|false)
  ROLLBACK_ON_FAILURE Rollback on deployment failure (true|false)

Examples:
  # Deploy to staging
  ENVIRONMENT=staging IMAGE_TAG=v1.2.3 $0
  
  # Dry run for production
  ENVIRONMENT=production DRY_RUN=true $0
  
  # Deploy without tests
  ENVIRONMENT=development SKIP_TESTS=true $0

EOF
    exit 0
fi

# Run main function
main "$@"