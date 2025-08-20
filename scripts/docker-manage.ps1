# Seele Docker Management Script for PowerShell
# This script provides easy commands to manage the Seele application containers

param(
    [Parameter(Mandatory=$true, Position=0)]
    [ValidateSet('build', 'start', 'stop', 'restart', 'logs', 'status', 'clean', 'migrate', 'create-migration', 'backup-db', 'restore-db', 'help')]
    [string]$Command,
    
    [Parameter(Position=1)]
    [string]$Parameter
)

# Project configuration
$ProjectName = "seele"
$ComposeFile = "docker-compose.yml"
$EnvFile = ".env"

# Function to print colored output
function Write-Status {
    param([string]$Message)
    Write-Host "[INFO] $Message" -ForegroundColor Blue
}

function Write-Success {
    param([string]$Message)
    Write-Host "[SUCCESS] $Message" -ForegroundColor Green
}

function Write-Warning {
    param([string]$Message)
    Write-Host "[WARNING] $Message" -ForegroundColor Yellow
}

function Write-Error {
    param([string]$Message)
    Write-Host "[ERROR] $Message" -ForegroundColor Red
}

# Function to check if Docker is running
function Test-Docker {
    try {
        docker info | Out-Null
        return $true
    }
    catch {
        Write-Error "Docker is not running. Please start Docker and try again."
        exit 1
    }
}

# Function to check if .env file exists
function Test-EnvFile {
    if (-not (Test-Path $EnvFile)) {
        Write-Warning ".env file not found. Creating from .env.example..."
        if (Test-Path ".env.example") {
            Copy-Item ".env.example" $EnvFile
            Write-Success ".env file created. Please review and update the values."
        }
        else {
            Write-Error ".env.example file not found. Please create .env file manually."
            exit 1
        }
    }
}

# Function to build all services
function Invoke-Build {
    Write-Status "Building all services..."
    docker-compose -f $ComposeFile build --no-cache
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services built successfully!"
    }
    else {
        Write-Error "Build failed!"
        exit 1
    }
}

# Function to start all services
function Invoke-Start {
    Write-Status "Starting all services..."
    docker-compose -f $ComposeFile up -d
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services started successfully!"
        Write-Status "Services are available at:"
        Write-Host "  - Frontend: http://localhost:3000"
        Write-Host "  - Backend API: http://localhost:8000"
        Write-Host "  - Database: localhost:5432"
        Write-Host "  - Redis: localhost:6379"
    }
    else {
        Write-Error "Failed to start services!"
        exit 1
    }
}

# Function to stop all services
function Invoke-Stop {
    Write-Status "Stopping all services..."
    docker-compose -f $ComposeFile down
    if ($LASTEXITCODE -eq 0) {
        Write-Success "All services stopped successfully!"
    }
    else {
        Write-Error "Failed to stop services!"
        exit 1
    }
}

# Function to restart all services
function Invoke-Restart {
    Write-Status "Restarting all services..."
    Invoke-Stop
    Invoke-Start
}

# Function to show logs
function Show-Logs {
    param([string]$Service)
    
    if ([string]::IsNullOrEmpty($Service)) {
        Write-Status "Showing logs for all services..."
        docker-compose -f $ComposeFile logs -f
    }
    else {
        Write-Status "Showing logs for $Service..."
        docker-compose -f $ComposeFile logs -f $Service
    }
}

# Function to show status
function Show-Status {
    Write-Status "Service status:"
    docker-compose -f $ComposeFile ps
}

# Function to clean up
function Invoke-Clean {
    Write-Status "Cleaning up containers, networks, and volumes..."
    docker-compose -f $ComposeFile down -v --remove-orphans
    docker system prune -f
    Write-Success "Cleanup completed!"
}

# Function to run database migrations
function Invoke-Migrate {
    Write-Status "Running database migrations..."
    docker-compose -f $ComposeFile exec backend alembic upgrade head
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Database migrations completed!"
    }
    else {
        Write-Error "Migration failed!"
        exit 1
    }
}

# Function to create a new migration
function New-Migration {
    param([string]$Message = "Auto migration")
    
    Write-Status "Creating new migration: $Message"
    docker-compose -f $ComposeFile exec backend alembic revision --autogenerate -m "$Message"
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Migration created successfully!"
    }
    else {
        Write-Error "Failed to create migration!"
        exit 1
    }
}

# Function to backup database
function Backup-Database {
    $BackupFile = "backup_$(Get-Date -Format 'yyyyMMdd_HHmmss').sql"
    $BackupPath = "backups\$BackupFile"
    
    # Create backups directory if it doesn't exist
    if (-not (Test-Path "backups")) {
        New-Item -ItemType Directory -Path "backups" | Out-Null
    }
    
    Write-Status "Creating database backup: $BackupFile"
    docker-compose -f $ComposeFile exec database pg_dump -U seele_user seele > $BackupPath
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Database backup created: $BackupPath"
    }
    else {
        Write-Error "Backup failed!"
        exit 1
    }
}

# Function to restore database
function Restore-Database {
    param([string]$BackupFile)
    
    if ([string]::IsNullOrEmpty($BackupFile)) {
        Write-Error "Please specify backup file to restore"
        exit 1
    }
    
    if (-not (Test-Path $BackupFile)) {
        Write-Error "Backup file not found: $BackupFile"
        exit 1
    }
    
    Write-Status "Restoring database from: $BackupFile"
    Get-Content $BackupFile | docker-compose -f $ComposeFile exec -T database psql -U seele_user seele
    if ($LASTEXITCODE -eq 0) {
        Write-Success "Database restored successfully!"
    }
    else {
        Write-Error "Restore failed!"
        exit 1
    }
}

# Function to show help
function Show-Help {
    Write-Host "Seele Docker Management Script for PowerShell" -ForegroundColor Cyan
    Write-Host ""
    Write-Host "Usage: .\docker-manage.ps1 [COMMAND] [OPTIONS]" -ForegroundColor White
    Write-Host ""
    Write-Host "Commands:" -ForegroundColor White
    Write-Host "  build                 Build all services"
    Write-Host "  start                 Start all services"
    Write-Host "  stop                  Stop all services"
    Write-Host "  restart               Restart all services"
    Write-Host "  logs [service]        Show logs (all services or specific service)"
    Write-Host "  status                Show service status"
    Write-Host "  clean                 Clean up containers, networks, and volumes"
    Write-Host "  migrate               Run database migrations"
    Write-Host "  create-migration [msg] Create new migration"
    Write-Host "  backup-db             Create database backup"
    Write-Host "  restore-db [file]     Restore database from backup"
    Write-Host "  help                  Show this help message"
    Write-Host ""
    Write-Host "Examples:" -ForegroundColor White
    Write-Host "  .\docker-manage.ps1 start              # Start all services"
    Write-Host "  .\docker-manage.ps1 logs backend       # Show backend logs"
    Write-Host "  .\docker-manage.ps1 create-migration 'Add user table' # Create migration"
    Write-Host "  .\docker-manage.ps1 restore-db backups\backup_20231201_120000.sql"
}

# Main script logic
function Main {
    # Check prerequisites
    Test-Docker
    Test-EnvFile
    
    # Execute command
    switch ($Command) {
        'build' { Invoke-Build }
        'start' { Invoke-Start }
        'stop' { Invoke-Stop }
        'restart' { Invoke-Restart }
        'logs' { Show-Logs -Service $Parameter }
        'status' { Show-Status }
        'clean' { Invoke-Clean }
        'migrate' { Invoke-Migrate }
        'create-migration' { New-Migration -Message $Parameter }
        'backup-db' { Backup-Database }
        'restore-db' { Restore-Database -BackupFile $Parameter }
        'help' { Show-Help }
        default { 
            Write-Error "Unknown command: $Command"
            Show-Help
            exit 1
        }
    }
}

# Create backups directory if it doesn't exist
if (-not (Test-Path "backups")) {
    New-Item -ItemType Directory -Path "backups" | Out-Null
}

# Run main function
Main