# Seele Docker Configuration

This directory contains Docker configuration files for the Seele application.

## Structure

```
docker/
├── backend/
│   └── Dockerfile          # FastAPI backend container
├── frontend/
│   ├── Dockerfile          # React frontend container
│   └── nginx.conf          # Nginx configuration
├── database/
│   └── init/
│       └── 01-init.sql     # Database initialization script
├── redis/
│   └── redis.conf          # Redis configuration
└── README.md               # This file
```

## Services

### Database (PostgreSQL 15)
- **Container**: `seele-database`
- **Port**: `5432`
- **Volume**: `postgres_data`
- **Health Check**: PostgreSQL ready check

### Cache (Redis 7)
- **Container**: `seele-cache`
- **Port**: `6379`
- **Volume**: `redis_data`
- **Health Check**: Redis ping

### Backend (FastAPI)
- **Container**: `seele-backend`
- **Port**: `8000`
- **Volume**: `backend_logs`
- **Health Check**: API health endpoint
- **Dependencies**: Database, Cache

### Frontend (React + Nginx)
- **Container**: `seele-frontend`
- **Port**: `3000` (mapped to container port 80)
- **Health Check**: Nginx health endpoint
- **Dependencies**: Backend

## Quick Start

### Prerequisites
- Docker and Docker Compose installed
- `.env` file configured (copy from `.env.example`)

### Using Management Scripts

#### Linux/macOS
```bash
# Make script executable
chmod +x scripts/docker-manage.sh

# Start all services
./scripts/docker-manage.sh start

# View logs
./scripts/docker-manage.sh logs

# Stop all services
./scripts/docker-manage.sh stop
```

#### Windows (PowerShell)
```powershell
# Start all services
.\scripts\docker-manage.ps1 start

# View logs
.\scripts\docker-manage.ps1 logs

# Stop all services
.\scripts\docker-manage.ps1 stop
```

### Manual Docker Compose Commands

```bash
# Build all services
docker-compose build

# Start all services in detached mode
docker-compose up -d

# View logs
docker-compose logs -f

# Stop all services
docker-compose down

# Stop and remove volumes
docker-compose down -v
```

## Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# Database
DATABASE_NAME=seele
DATABASE_USER=seele_user
DATABASE_PASSWORD=your_secure_password

# Redis
REDIS_PASSWORD=your_redis_password

# Application
SECRET_KEY=your_secret_key
ENVIRONMENT=development

# LDAP
LDAP_SERVER=ldap://your-ldap-server
LDAP_BASE_DN=dc=example,dc=com
LDAP_BIND_DN=cn=admin,dc=example,dc=com
LDAP_BIND_PASSWORD=admin_password
```

## Development vs Production

### Development
- Uses volume mounts for live code reloading
- Debug mode enabled
- Detailed logging
- Development CORS settings

### Production
- Optimized builds
- Security headers
- Resource limits
- Health checks
- Non-root users

## Networking

The application uses three Docker networks:
- `frontend`: Frontend to backend communication
- `backend`: Backend to cache/database communication
- `database`: Database isolation

## Volumes

- `postgres_data`: PostgreSQL data persistence
- `redis_data`: Redis data persistence
- `backend_logs`: Application logs

## Health Checks

All services include health checks:
- **Database**: `pg_isready` command
- **Cache**: Redis ping
- **Backend**: HTTP health endpoint
- **Frontend**: Nginx status

## Security Features

### Backend
- Non-root user execution
- Minimal base image (Python slim)
- Security headers
- Environment variable secrets

### Frontend
- Nginx security headers
- Content Security Policy
- Non-root user execution
- Static file optimization

### Database
- Custom initialization scripts
- Volume encryption support
- Connection limits
- Backup-friendly configuration

## Troubleshooting

### Common Issues

1. **Port conflicts**
   ```bash
   # Check what's using the port
   netstat -tulpn | grep :8000
   # or
   lsof -i :8000
   ```

2. **Permission issues**
   ```bash
   # Fix file permissions
   sudo chown -R $USER:$USER .
   ```

3. **Database connection issues**
   ```bash
   # Check database logs
   docker-compose logs database
   
   # Test connection
   docker-compose exec database psql -U seele_user -d seele
   ```

4. **Build cache issues**
   ```bash
   # Clean build
   docker-compose build --no-cache
   
   # Remove all containers and rebuild
   docker-compose down -v
   docker system prune -a
   docker-compose up --build
   ```

### Logs and Debugging

```bash
# View all logs
docker-compose logs

# View specific service logs
docker-compose logs backend
docker-compose logs frontend
docker-compose logs database
docker-compose logs cache

# Follow logs in real-time
docker-compose logs -f backend

# Execute commands in running containers
docker-compose exec backend bash
docker-compose exec database psql -U seele_user seele
```

## Backup and Restore

### Database Backup
```bash
# Using management script
./scripts/docker-manage.sh backup-db

# Manual backup
docker-compose exec database pg_dump -U seele_user seele > backup.sql
```

### Database Restore
```bash
# Using management script
./scripts/docker-manage.sh restore-db backup.sql

# Manual restore
docker-compose exec -T database psql -U seele_user seele < backup.sql
```

## Performance Tuning

### Resource Limits
Adjust in `docker-compose.yml`:
```yaml
deploy:
  resources:
    limits:
      memory: 512M
      cpus: '0.5'
    reservations:
      memory: 256M
      cpus: '0.25'
```

### Database Optimization
- Adjust PostgreSQL settings in initialization script
- Monitor query performance
- Use connection pooling

### Redis Optimization
- Configure memory policies
- Adjust persistence settings
- Monitor memory usage

## Monitoring

### Health Checks
```bash
# Check service health
docker-compose ps

# Detailed health status
docker inspect seele-backend | grep Health -A 10
```

### Resource Usage
```bash
# Container stats
docker stats

# Specific container
docker stats seele-backend
```

## Contributing

When modifying Docker configuration:
1. Test changes locally
2. Update documentation
3. Verify health checks work
4. Test backup/restore procedures
5. Update management scripts if needed