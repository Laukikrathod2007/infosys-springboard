"""
Minimal in-process request metrics in Prometheus text format (no extra dependency).

Tracks request counts by method/route/status and a latency histogram by route. Routes are the
matched FastAPI path templates (e.g. /api/v1/cases/{case_uid}), so case IDs never become labels.
"""

import threading
import time
from collections import defaultdict

BUCKETS = (0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0)

_lock = threading.Lock()
_requests: dict = defaultdict(int)  # (method, route, status) -> count
_hist: dict = defaultdict(lambda: [0] * (len(BUCKETS) + 1))  # route -> bucket counts (+Inf last)
_sum: dict = defaultdict(float)
_count: dict = defaultdict(int)
_started = time.time()


def observe(method: str, route: str, status: int, seconds: float) -> None:
    with _lock:
        _requests[(method, route, status)] += 1
        buckets = _hist[route]
        for i, bound in enumerate(BUCKETS):
            if seconds <= bound:
                buckets[i] += 1
        buckets[-1] += 1
        _sum[route] += seconds
        _count[route] += 1


def _esc(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def render() -> str:
    lines = [
        "# HELP app_uptime_seconds Seconds since the process started.",
        "# TYPE app_uptime_seconds gauge",
        f"app_uptime_seconds {time.time() - _started:.1f}",
        "# HELP http_requests_total HTTP requests by method, route and status.",
        "# TYPE http_requests_total counter",
    ]
    with _lock:
        for (method, route, status), n in sorted(_requests.items()):
            lines.append(f'http_requests_total{{method="{method}",route="{_esc(route)}",status="{status}"}} {n}')
        lines += ["# HELP http_request_duration_seconds Request latency by route.",
                  "# TYPE http_request_duration_seconds histogram"]
        for route in sorted(_hist):
            r = _esc(route)
            for bound, n in zip(BUCKETS, _hist[route]):
                lines.append(f'http_request_duration_seconds_bucket{{route="{r}",le="{bound}"}} {n}')
            lines.append(f'http_request_duration_seconds_bucket{{route="{r}",le="+Inf"}} {_hist[route][-1]}')
            lines.append(f'http_request_duration_seconds_sum{{route="{r}"}} {_sum[route]:.6f}')
            lines.append(f'http_request_duration_seconds_count{{route="{r}"}} {_count[route]}')
    return "\n".join(lines) + "\n"
