from fastapi import APIRouter, HTTPException, Response
from typing import Dict, Any
import asyncio
from datetime import datetime

from app.core.metrics import metrics, health_checker, system_metrics
from app.core.logging import get_logger
from app.database.session import engine
from app.core.config import settings

logger = get_logger("app.monitoring")

router = APIRouter(tags=["Monitoring"])


@router.get("/metrics")
async def get_metrics():
    """Get application metrics in JSON format"""
    try:
        return metrics.get_metrics()
    except Exception as e:
        logger.error(f"Error getting metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get metrics")


@router.get("/metrics/prometheus")
async def get_prometheus_metrics():
    """Get metrics in Prometheus format"""
    try:
        prometheus_data = metrics.get_prometheus_format()
        return Response(
            content=prometheus_data,
            media_type="text/plain; version=0.0.4; charset=utf-8"
        )
    except Exception as e:
        logger.error(f"Error getting Prometheus metrics: {e}")
        raise HTTPException(status_code=500, detail="Failed to get Prometheus metrics")


@router.get("/health")
async def health_check():
    """Basic health check"""
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION
    }


@router.get("/health/detailed")
async def detailed_health_check():
    """Detailed health check with all registered checks"""
    try:
        results = await health_checker.run_checks()
        status_code = 200 if results["status"] == "healthy" else 503
        return Response(
            content=results,
            status_code=status_code,
            media_type="application/json"
        )
    except Exception as e:
        logger.error(f"Error running health checks: {e}")
        return {
            "status": "error",
            "timestamp": datetime.utcnow().isoformat(),
            "error": str(e)
        }


@router.get("/health/ready")
async def readiness_check():
    """Kubernetes readiness probe"""
    try:
        # Check database connection
        async with engine.begin() as conn:
            await conn.execute("SELECT 1")
        
        return {
            "status": "ready",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Service not ready")


@router.get("/health/live")
async def liveness_check():
    """Kubernetes liveness probe"""
    return {
        "status": "alive",
        "timestamp": datetime.utcnow().isoformat()
    }


# Health check functions
async def database_health_check() -> Dict[str, Any]:
    """Check database connectivity"""
    try:
        start_time = datetime.utcnow()
        async with engine.begin() as conn:
            result = await conn.execute("SELECT 1 as test")
            row = result.fetchone()
            
        end_time = datetime.utcnow()
        duration = (end_time - start_time).total_seconds()
        
        return {
            "healthy": row[0] == 1,
            "details": {
                "response_time_ms": duration * 1000,
                "connection_pool_size": engine.pool.size(),
                "checked_out_connections": engine.pool.checkedout()
            }
        }
    except Exception as e:
        return {
            "healthy": False,
            "details": {"error": str(e)}
        }


async def redis_health_check() -> Dict[str, Any]:
    """Check Redis connectivity"""
    try:
        # This would need Redis client implementation
        # For now, return a placeholder
        return {
            "healthy": True,
            "details": {"status": "Redis check not implemented yet"}
        }
    except Exception as e:
        return {
            "healthy": False,
            "details": {"error": str(e)}
        }


async def ldap_health_check() -> Dict[str, Any]:
    """Check LDAP connectivity"""
    try:
        # This would need LDAP client implementation
        # For now, return a placeholder
        return {
            "healthy": True,
            "details": {"status": "LDAP check not implemented yet"}
        }
    except Exception as e:
        return {
            "healthy": False,
            "details": {"error": str(e)}
        }


# Register health checks
health_checker.register_check("database", database_health_check, timeout=10)
health_checker.register_check("redis", redis_health_check, timeout=5)
health_checker.register_check("ldap", ldap_health_check, timeout=10)