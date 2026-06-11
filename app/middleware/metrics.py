"""Prometheus metrics for the MCP server."""
import time
from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware
from app.logging import logger


class Metrics:
    """Simple in-memory metrics collector (Prometheus-compatible format)."""

    def __init__(self):
        self.request_count: dict[str, int] = {}
        self.request_latency: dict[str, list[float]] = {}
        self.error_count: dict[str, int] = {}
        self.cache_hits: int = 0
        self.cache_misses: int = 0
        self.start_time = time.time()

    def record_request(self, method: str, path: str, status_code: int, latency: float):
        key = f"{method}:{path}"
        self.request_count[key] = self.request_count.get(key, 0) + 1
        if key not in self.request_latency:
            self.request_latency[key] = []
        self.request_latency[key].append(latency)
        if status_code >= 400:
            self.error_count[key] = self.error_count.get(key, 0) + 1

    def record_cache_hit(self):
        self.cache_hits += 1

    def record_cache_miss(self):
        self.cache_misses += 1

    def generate_prometheus_text(self) -> str:
        """Generate Prometheus text format output."""
        lines = []

        # HELP/TYPE for http_requests_total
        lines.append("# HELP http_requests_total Total HTTP requests")
        lines.append("# TYPE http_requests_total counter")
        for key, count in self.request_count.items():
            method, path = key.split(":", 1)
            lines.append(
                f'http_requests_total{{method="{method}",path="{path}"}} {count}'
            )

        # HELP/TYPE for http_request_duration_seconds
        lines.append("# HELP http_request_duration_seconds HTTP request duration")
        lines.append("# TYPE http_request_duration_seconds summary")
        for key, latencies in self.request_latency.items():
            if not latencies:
                continue
            method, path = key.split(":", 1)
            avg = sum(latencies) / len(latencies)
            lines.append(
                f'http_request_duration_seconds{{method="{method}",path="{path}",quantile="0.5"}} {sorted(latencies)[len(latencies)//2]:.6f}'
            )
            lines.append(
                f'http_request_duration_seconds{{method="{method}",path="{path}",quantile="0.95"}} {sorted(latencies)[int(0.95*len(latencies))-1]:.6f}'
            )
            lines.append(
                f'http_request_duration_seconds_sum{{method="{method}",path="{path}"}} {sum(latencies):.6f}'
            )
            lines.append(
                f'http_request_duration_seconds_count{{method="{method}",path="{path}"}} {len(latencies)}'
            )

        # HELP/TYPE for http_errors_total
        lines.append("# HELP http_errors_total Total HTTP errors")
        lines.append("# TYPE http_errors_total counter")
        for key, count in self.error_count.items():
            method, path = key.split(":", 1)
            lines.append(
                f'http_errors_total{{method="{method}",path="{path}"}} {count}'
            )

        # Cache metrics
        lines.append("# HELP cache_hits_total Total cache hits")
        lines.append("# TYPE cache_hits_total counter")
        lines.append(f"cache_hits_total {self.cache_hits}")

        lines.append("# HELP cache_misses_total Total cache misses")
        lines.append("# TYPE cache_misses_total counter")
        lines.append(f"cache_misses_total {self.cache_misses}")

        # Uptime
        uptime = time.time() - self.start_time
        lines.append("# HELP app_uptime_seconds Application uptime in seconds")
        lines.append("# TYPE app_uptime_seconds gauge")
        lines.append(f"app_uptime_seconds {uptime:.0f}")

        return "\n".join(lines) + "\n"


# Global metrics instance
metrics = Metrics()


class MetricsMiddleware(BaseHTTPMiddleware):
    """Middleware that collects HTTP request metrics."""

    async def dispatch(self, request: Request, call_next):
        start = time.perf_counter()
        response = await call_next(request)
        latency = time.perf_counter() - start

        # Simplify path for metrics (avoid cardinality explosion)
        path = request.url.path
        metrics.record_request(request.method, path, response.status_code, latency)

        return response
