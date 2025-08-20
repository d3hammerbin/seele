# Sistema de Monitoreo - Seele

Este directorio contiene la configuración y archivos relacionados con el sistema de monitoreo estructurado para la aplicación Seele.

## Componentes del Sistema

### 1. Métricas de Aplicación
- **Ubicación**: `backend/app/core/metrics.py`
- **Funcionalidad**: Recolección de métricas de aplicación, sistema y salud
- **Tipos de métricas**:
  - Contadores: Requests HTTP, errores, logins
  - Gauges: Conexiones activas, uso de recursos
  - Histogramas: Tiempo de respuesta, tamaño de respuestas

### 2. Middleware de Métricas
- **Ubicación**: `backend/app/middleware/metrics.py`
- **Funcionalidad**: Captura automática de métricas en cada request HTTP
- **Características**:
  - Tracking de requests por método y endpoint
  - Medición de tiempo de respuesta
  - Conteo de errores y status codes
  - Métricas de negocio personalizadas

### 3. Endpoints de Monitoreo
- **Ubicación**: `backend/app/routes/monitoring.py`
- **Endpoints disponibles**:
  - `GET /api/v1/metrics` - Métricas en formato JSON
  - `GET /api/v1/metrics/prometheus` - Métricas en formato Prometheus
  - `GET /api/v1/health` - Health check básico
  - `GET /api/v1/health/detailed` - Health check detallado
  - `GET /api/v1/health/ready` - Readiness probe (Kubernetes)
  - `GET /api/v1/health/live` - Liveness probe (Kubernetes)

### 4. Prometheus
- **Configuración**: `monitoring/prometheus.yml`
- **Alertas**: `monitoring/alert_rules.yml`
- **Puerto**: 9090
- **Funcionalidad**: Scraping y almacenamiento de métricas

### 5. Grafana
- **Dashboard**: `monitoring/grafana-dashboard.json`
- **Puerto**: 3001
- **Credenciales por defecto**: admin/admin123
- **Funcionalidad**: Visualización de métricas y dashboards

## Métricas Disponibles

### Métricas HTTP
- `http_requests_total` - Total de requests HTTP
- `http_responses_total` - Total de responses por status code
- `http_request_duration_seconds` - Duración de requests
- `http_response_size_bytes` - Tamaño de responses
- `http_requests_active` - Requests activos
- `http_requests_errors_total` - Total de errores HTTP

### Métricas de Sistema
- `system_cpu_percent` - Uso de CPU
- `system_memory_percent` - Uso de memoria
- `system_disk_percent` - Uso de disco
- `system_network_bytes_sent` - Bytes enviados por red
- `system_network_bytes_recv` - Bytes recibidos por red
- `process_memory_rss` - Memoria RSS del proceso
- `process_cpu_percent` - CPU del proceso

### Métricas de Aplicación
- `app_startup_total` - Inicios de aplicación
- `app_startup_errors_total` - Errores en inicio
- `auth_login_success_total` - Logins exitosos
- `auth_login_failure_total` - Logins fallidos
- `file_uploads_success_total` - Uploads exitosos
- `file_uploads_failure_total` - Uploads fallidos
- `api_calls_by_user` - Llamadas API por usuario

## Health Checks

### Checks Implementados
1. **Database**: Conectividad a PostgreSQL
2. **Redis**: Conectividad a Redis (placeholder)
3. **LDAP**: Conectividad a LDAP (placeholder)

### Endpoints de Health
- `/api/v1/health` - Status básico
- `/api/v1/health/detailed` - Todos los checks
- `/api/v1/health/ready` - Para Kubernetes readiness
- `/api/v1/health/live` - Para Kubernetes liveness

## Alertas Configuradas

### Alertas Críticas
- **HighErrorRate**: Tasa de error > 5% por 2 minutos
- **DatabaseConnectionDown**: Base de datos no disponible
- **ServiceHealthCheckFailed**: Health check fallando por 3 minutos

### Alertas de Warning
- **HighResponseTime**: Tiempo de respuesta P95 > 2s por 5 minutos
- **HighMemoryUsage**: Uso de memoria > 80% por 5 minutos
- **HighCPUUsage**: Uso de CPU > 80% por 5 minutos
- **TooManyActiveConnections**: > 100 conexiones activas por 2 minutos
- **HighAuthenticationFailures**: > 5 fallos de auth por segundo

## Uso del Sistema

### Iniciar Servicios de Monitoreo
```bash
# Iniciar todos los servicios incluyendo monitoreo
docker-compose up -d

# Solo servicios de monitoreo
docker-compose up -d prometheus grafana
```

### Acceder a las Interfaces
- **Aplicación**: http://localhost:8000
- **Métricas JSON**: http://localhost:8000/api/v1/metrics
- **Métricas Prometheus**: http://localhost:8000/api/v1/metrics/prometheus
- **Health Check**: http://localhost:8000/api/v1/health
- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3001 (admin/admin123)

### Script de Monitoreo
```bash
# Instalar dependencias
pip install aiohttp pyyaml

# Verificar salud del sistema
python scripts/monitoring.py health

# Obtener métricas
python scripts/monitoring.py metrics

# Generar reporte detallado
python scripts/monitoring.py report --report-type detailed

# Query personalizada a Prometheus
python scripts/monitoring.py query --query "sum(rate(http_requests_total[5m]))"
```

## Configuración de Grafana

### Importar Dashboard
1. Acceder a Grafana (http://localhost:3001)
2. Login con admin/admin123
3. Ir a "+" > "Import"
4. Subir el archivo `monitoring/grafana-dashboard.json`
5. Configurar Prometheus como datasource (http://prometheus:9090)

### Datasources
- **Prometheus**: http://prometheus:9090
- **Refresh**: 30s
- **Timeout**: 60s

## Personalización

### Agregar Nuevas Métricas
1. Definir la métrica en `backend/app/core/metrics.py`
2. Instrumentar el código donde se genera la métrica
3. Actualizar dashboard de Grafana si es necesario
4. Agregar alertas en `monitoring/alert_rules.yml`

### Agregar Nuevos Health Checks
1. Implementar función de check en `backend/app/routes/monitoring.py`
2. Registrar el check con `health_checker.register_check()`
3. Configurar timeout apropiado

### Configurar Alertas Personalizadas
1. Editar `monitoring/alert_rules.yml`
2. Definir condiciones y umbrales
3. Configurar Alertmanager si se requiere notificaciones
4. Recargar configuración de Prometheus

## Troubleshooting

### Problemas Comunes
1. **Métricas no aparecen**: Verificar que el middleware esté configurado
2. **Prometheus no scraping**: Verificar conectividad de red entre contenedores
3. **Grafana sin datos**: Verificar configuración de datasource
4. **Health checks fallando**: Verificar conectividad a servicios dependientes

### Logs de Monitoreo
```bash
# Ver logs de Prometheus
docker-compose logs prometheus

# Ver logs de Grafana
docker-compose logs grafana

# Ver logs de la aplicación
docker-compose logs backend
```

## Mejores Prácticas

1. **Métricas**:
   - Usar labels consistentes
   - Evitar cardinalidad alta
   - Documentar métricas personalizadas

2. **Alertas**:
   - Configurar umbrales realistas
   - Incluir contexto en anotaciones
   - Probar alertas regularmente

3. **Dashboards**:
   - Organizar por audiencia (dev, ops, business)
   - Usar colores consistentes
   - Incluir documentación en paneles

4. **Performance**:
   - Monitorear overhead de métricas
   - Configurar retención apropiada
   - Optimizar queries de Prometheus