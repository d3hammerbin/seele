#!/usr/bin/env python3
"""
Monitoring management script for Seele application

This script provides utilities to:
- Check system health
- View metrics
- Generate reports
- Manage alerts
"""

import asyncio
import json
import sys
import argparse
from datetime import datetime, timedelta
from typing import Dict, Any, List
import aiohttp
import yaml


class MonitoringManager:
    """Manager for monitoring operations"""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.prometheus_url = "http://localhost:9090"
        self.grafana_url = "http://localhost:3001"
        
    async def check_health(self) -> Dict[str, Any]:
        """Check application health"""
        async with aiohttp.ClientSession() as session:
            try:
                # Basic health check
                async with session.get(f"{self.base_url}/api/v1/health") as response:
                    basic_health = await response.json()
                    
                # Detailed health check
                async with session.get(f"{self.base_url}/api/v1/health/detailed") as response:
                    detailed_health = await response.json()
                    
                return {
                    "status": "success",
                    "basic": basic_health,
                    "detailed": detailed_health,
                    "timestamp": datetime.utcnow().isoformat()
                }
                
            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e),
                    "timestamp": datetime.utcnow().isoformat()
                }
    
    async def get_metrics(self, format_type: str = "json") -> Dict[str, Any]:
        """Get application metrics"""
        async with aiohttp.ClientSession() as session:
            try:
                if format_type == "prometheus":
                    endpoint = f"{self.base_url}/api/v1/metrics/prometheus"
                    async with session.get(endpoint) as response:
                        return {
                            "status": "success",
                            "data": await response.text(),
                            "format": "prometheus"
                        }
                else:
                    endpoint = f"{self.base_url}/api/v1/metrics"
                    async with session.get(endpoint) as response:
                        return {
                            "status": "success",
                            "data": await response.json(),
                            "format": "json"
                        }
                        
            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e)
                }
    
    async def query_prometheus(self, query: str, time_range: str = "1h") -> Dict[str, Any]:
        """Query Prometheus for metrics"""
        async with aiohttp.ClientSession() as session:
            try:
                params = {
                    "query": query,
                    "time": datetime.utcnow().isoformat()
                }
                
                async with session.get(
                    f"{self.prometheus_url}/api/v1/query",
                    params=params
                ) as response:
                    result = await response.json()
                    return {
                        "status": "success",
                        "query": query,
                        "data": result,
                        "timestamp": datetime.utcnow().isoformat()
                    }
                    
            except Exception as e:
                return {
                    "status": "error",
                    "error": str(e),
                    "query": query
                }
    
    async def generate_report(self, report_type: str = "summary") -> Dict[str, Any]:
        """Generate monitoring report"""
        report = {
            "type": report_type,
            "generated_at": datetime.utcnow().isoformat(),
            "status": "success"
        }
        
        try:
            # Get health status
            health = await self.check_health()
            report["health"] = health
            
            # Get basic metrics
            metrics = await self.get_metrics()
            report["metrics"] = metrics
            
            if report_type == "detailed":
                # Add Prometheus queries for detailed report
                queries = [
                    ("request_rate", "sum(rate(http_requests_total[5m]))"),
                    ("error_rate", "sum(rate(http_responses_total{status_class=\"5xx\"}[5m])) / sum(rate(http_responses_total[5m]))"),
                    ("response_time_p95", "histogram_quantile(0.95, sum(rate(http_request_duration_seconds_bucket[5m])) by (le))"),
                    ("active_connections", "http_requests_active"),
                    ("cpu_usage", "system_cpu_percent"),
                    ("memory_usage", "system_memory_percent")
                ]
                
                prometheus_data = {}
                for name, query in queries:
                    result = await self.query_prometheus(query)
                    prometheus_data[name] = result
                
                report["prometheus_metrics"] = prometheus_data
            
            return report
            
        except Exception as e:
            report["status"] = "error"
            report["error"] = str(e)
            return report
    
    def print_health_summary(self, health_data: Dict[str, Any]):
        """Print formatted health summary"""
        print("\n=== HEALTH CHECK SUMMARY ===")
        print(f"Timestamp: {health_data.get('timestamp', 'N/A')}")
        print(f"Status: {health_data.get('status', 'N/A')}")
        
        if "basic" in health_data:
            basic = health_data["basic"]
            print(f"\nBasic Health: {basic.get('status', 'N/A')}")
            print(f"Service: {basic.get('service', 'N/A')}")
            print(f"Version: {basic.get('version', 'N/A')}")
        
        if "detailed" in health_data and "checks" in health_data["detailed"]:
            print("\nDetailed Checks:")
            for check_name, check_result in health_data["detailed"]["checks"].items():
                status = "✓" if check_result.get("healthy", False) else "✗"
                print(f"  {status} {check_name}: {check_result.get('healthy', 'N/A')}")
                if "details" in check_result:
                    for key, value in check_result["details"].items():
                        print(f"    - {key}: {value}")
    
    def print_metrics_summary(self, metrics_data: Dict[str, Any]):
        """Print formatted metrics summary"""
        print("\n=== METRICS SUMMARY ===")
        
        if metrics_data.get("status") != "success":
            print(f"Error: {metrics_data.get('error', 'Unknown error')}")
            return
        
        data = metrics_data.get("data", {})
        
        if "counters" in data:
            print("\nCounters:")
            for name, value in data["counters"].items():
                print(f"  {name}: {value}")
        
        if "gauges" in data:
            print("\nGauges:")
            for name, value in data["gauges"].items():
                print(f"  {name}: {value}")
        
        if "histograms" in data:
            print("\nHistograms:")
            for name, hist_data in data["histograms"].items():
                print(f"  {name}:")
                print(f"    - Count: {hist_data.get('count', 0)}")
                print(f"    - Sum: {hist_data.get('sum', 0)}")
                if "buckets" in hist_data:
                    print(f"    - Buckets: {len(hist_data['buckets'])}")


async def main():
    parser = argparse.ArgumentParser(description="Seele Monitoring Management")
    parser.add_argument("command", choices=["health", "metrics", "report", "query"], 
                       help="Command to execute")
    parser.add_argument("--format", choices=["json", "prometheus"], default="json",
                       help="Output format for metrics")
    parser.add_argument("--query", type=str, help="Prometheus query to execute")
    parser.add_argument("--report-type", choices=["summary", "detailed"], default="summary",
                       help="Type of report to generate")
    parser.add_argument("--base-url", default="http://localhost:8000",
                       help="Base URL for the application")
    parser.add_argument("--output", type=str, help="Output file for results")
    
    args = parser.parse_args()
    
    manager = MonitoringManager(args.base_url)
    
    try:
        if args.command == "health":
            result = await manager.check_health()
            manager.print_health_summary(result)
            
        elif args.command == "metrics":
            result = await manager.get_metrics(args.format)
            if args.format == "json":
                manager.print_metrics_summary(result)
            else:
                print(result.get("data", ""))
                
        elif args.command == "report":
            result = await manager.generate_report(args.report_type)
            print(json.dumps(result, indent=2))
            
        elif args.command == "query":
            if not args.query:
                print("Error: --query parameter is required for query command")
                sys.exit(1)
            result = await manager.query_prometheus(args.query)
            print(json.dumps(result, indent=2))
        
        # Save to file if requested
        if args.output:
            with open(args.output, 'w') as f:
                json.dump(result, f, indent=2)
            print(f"\nResults saved to {args.output}")
            
    except KeyboardInterrupt:
        print("\nOperation cancelled by user")
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())