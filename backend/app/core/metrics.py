import time
from typing import Dict, Any, Optional
from collections import defaultdict, deque
from datetime import datetime, timedelta
import asyncio
import psutil
import logging
from dataclasses import dataclass, field

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger("app.metrics")


@dataclass
class MetricPoint:
    """Single metric data point"""
    timestamp: datetime
    value: float
    labels: Dict[str, str] = field(default_factory=dict)


class MetricsCollector:
    """Collects and stores application metrics"""
    
    def __init__(self, max_points: int = 1000):
        self.max_points = max_points
        self.metrics: Dict[str, deque] = defaultdict(lambda: deque(maxlen=max_points))
        self.counters: Dict[str, float] = defaultdict(float)
        self.gauges: Dict[str, float] = defaultdict(float)
        self.histograms: Dict[str, list] = defaultdict(list)
        self._start_time = time.time()
        
    def counter(self, name: str, value: float = 1.0, labels: Optional[Dict[str, str]] = None):
        """Increment a counter metric"""
        key = self._make_key(name, labels)
        self.counters[key] += value
        self._add_point(name, self.counters[key], labels)
        
    def gauge(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Set a gauge metric"""
        key = self._make_key(name, labels)
        self.gauges[key] = value
        self._add_point(name, value, labels)
        
    def histogram(self, name: str, value: float, labels: Optional[Dict[str, str]] = None):
        """Add a value to histogram"""
        key = self._make_key(name, labels)
        self.histograms[key].append(value)
        # Keep only last 1000 values
        if len(self.histograms[key]) > 1000:
            self.histograms[key] = self.histograms[key][-1000:]
        self._add_point(name, value, labels)
        
    def timing(self, name: str, duration: float, labels: Optional[Dict[str, str]] = None):
        """Record timing metric"""
        self.histogram(f"{name}_duration_seconds", duration, labels)
        
    def _make_key(self, name: str, labels: Optional[Dict[str, str]]) -> str:
        """Create unique key for metric with labels"""
        if not labels:
            return name
        label_str = ",".join(f"{k}={v}" for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"
        
    def _add_point(self, name: str, value: float, labels: Optional[Dict[str, str]]):
        """Add metric point to time series"""
        point = MetricPoint(
            timestamp=datetime.utcnow(),
            value=value,
            labels=labels or {}
        )
        self.metrics[name].append(point)
        
    def get_metrics(self) -> Dict[str, Any]:
        """Get all current metrics"""
        return {
            "counters": dict(self.counters),
            "gauges": dict(self.gauges),
            "histograms": {
                name: {
                    "count": len(values),
                    "sum": sum(values),
                    "avg": sum(values) / len(values) if values else 0,
                    "min": min(values) if values else 0,
                    "max": max(values) if values else 0,
                }
                for name, values in self.histograms.items()
            },
            "uptime_seconds": time.time() - self._start_time
        }
        
    def get_prometheus_format(self) -> str:
        """Export metrics in Prometheus format"""
        lines = []
        
        # Counters
        for name, value in self.counters.items():
            lines.append(f"# TYPE {name} counter")
            lines.append(f"{name} {value}")
            
        # Gauges
        for name, value in self.gauges.items():
            lines.append(f"# TYPE {name} gauge")
            lines.append(f"{name} {value}")
            
        # Histograms
        for name, values in self.histograms.items():
            if values:
                lines.append(f"# TYPE {name} histogram")
                lines.append(f"{name}_count {len(values)}")
                lines.append(f"{name}_sum {sum(values)}")
                
        # Uptime
        uptime = time.time() - self._start_time
        lines.append("# TYPE app_uptime_seconds gauge")
        lines.append(f"app_uptime_seconds {uptime}")
        
        return "\n".join(lines)


class SystemMetricsCollector:
    """Collects system-level metrics"""
    
    def __init__(self, metrics: MetricsCollector):
        self.metrics = metrics
        self._running = False
        
    async def start(self):
        """Start collecting system metrics"""
        self._running = True
        asyncio.create_task(self._collect_loop())
        logger.info("System metrics collection started")
        
    async def stop(self):
        """Stop collecting system metrics"""
        self._running = False
        logger.info("System metrics collection stopped")
        
    async def _collect_loop(self):
        """Main collection loop"""
        while self._running:
            try:
                await self._collect_metrics()
                await asyncio.sleep(30)  # Collect every 30 seconds
            except Exception as e:
                logger.error(f"Error collecting system metrics: {e}")
                await asyncio.sleep(60)  # Wait longer on error
                
    async def _collect_metrics(self):
        """Collect system metrics"""
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        self.metrics.gauge("system_cpu_usage_percent", cpu_percent)
        
        # Memory metrics
        memory = psutil.virtual_memory()
        self.metrics.gauge("system_memory_usage_percent", memory.percent)
        self.metrics.gauge("system_memory_used_bytes", memory.used)
        self.metrics.gauge("system_memory_available_bytes", memory.available)
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        self.metrics.gauge("system_disk_usage_percent", disk.percent)
        self.metrics.gauge("system_disk_used_bytes", disk.used)
        self.metrics.gauge("system_disk_free_bytes", disk.free)
        
        # Network metrics
        network = psutil.net_io_counters()
        self.metrics.counter("system_network_bytes_sent", network.bytes_sent)
        self.metrics.counter("system_network_bytes_recv", network.bytes_recv)
        
        # Process metrics
        process = psutil.Process()
        self.metrics.gauge("process_memory_rss_bytes", process.memory_info().rss)
        self.metrics.gauge("process_memory_vms_bytes", process.memory_info().vms)
        self.metrics.gauge("process_cpu_percent", process.cpu_percent())
        self.metrics.gauge("process_num_threads", process.num_threads())
        
        # File descriptors (Unix only)
        try:
            self.metrics.gauge("process_open_fds", process.num_fds())
        except AttributeError:
            pass  # Windows doesn't have num_fds


class HealthChecker:
    """Advanced health checking system"""
    
    def __init__(self, metrics: MetricsCollector):
        self.metrics = metrics
        self.checks = {}
        self._last_results = {}
        
    def register_check(self, name: str, check_func, timeout: int = 30):
        """Register a health check"""
        self.checks[name] = {
            "func": check_func,
            "timeout": timeout
        }
        logger.info(f"Registered health check: {name}")
        
    async def run_checks(self) -> Dict[str, Any]:
        """Run all health checks"""
        results = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "checks": {}
        }
        
        overall_healthy = True
        
        for name, check_config in self.checks.items():
            start_time = time.time()
            
            try:
                # Run check with timeout
                result = await asyncio.wait_for(
                    check_config["func"](),
                    timeout=check_config["timeout"]
                )
                
                duration = time.time() - start_time
                
                check_result = {
                    "status": "healthy" if result.get("healthy", True) else "unhealthy",
                    "duration_seconds": duration,
                    "details": result.get("details", {})
                }
                
                if not result.get("healthy", True):
                    overall_healthy = False
                    
                # Record metrics
                self.metrics.gauge(
                    "health_check_status",
                    1.0 if result.get("healthy", True) else 0.0,
                    {"check": name}
                )
                self.metrics.timing(
                    "health_check_duration",
                    duration,
                    {"check": name}
                )
                
            except asyncio.TimeoutError:
                check_result = {
                    "status": "timeout",
                    "duration_seconds": check_config["timeout"],
                    "details": {"error": "Health check timed out"}
                }
                overall_healthy = False
                self.metrics.gauge("health_check_status", 0.0, {"check": name})
                
            except Exception as e:
                duration = time.time() - start_time
                check_result = {
                    "status": "error",
                    "duration_seconds": duration,
                    "details": {"error": str(e)}
                }
                overall_healthy = False
                self.metrics.gauge("health_check_status", 0.0, {"check": name})
                logger.error(f"Health check {name} failed: {e}")
                
            results["checks"][name] = check_result
            
        results["status"] = "healthy" if overall_healthy else "unhealthy"
        self._last_results = results
        
        # Record overall health
        self.metrics.gauge("app_health_status", 1.0 if overall_healthy else 0.0)
        
        return results
        
    def get_last_results(self) -> Dict[str, Any]:
        """Get last health check results"""
        return self._last_results


# Global instances
metrics = MetricsCollector()
system_metrics = SystemMetricsCollector(metrics)
health_checker = HealthChecker(metrics)