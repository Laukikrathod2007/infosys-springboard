"""Request metrics, timing headers and production protection of /metrics."""

from fastapi.testclient import TestClient

from backend.app.core.config import settings
from backend.app.main import app

client = TestClient(app)


def test_metrics_counts_requests_by_route_template():
    client.get("/api/v1/health/live")
    body = client.get("/metrics").text
    assert "http_requests_total" in body
    assert 'route="/api/v1/health/live"' in body
    assert "http_request_duration_seconds_bucket" in body


def test_server_timing_header_present():
    response = client.get("/api/v1/health/live")
    assert response.headers["Server-Timing"].startswith("app;dur=")


def test_metrics_hidden_outside_development(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr(settings, "METRICS_TOKEN", None)
    assert client.get("/metrics").status_code == 404

    monkeypatch.setattr(settings, "METRICS_TOKEN", "t" * 40)
    assert client.get("/metrics", headers={"Authorization": "Bearer wrong"}).status_code == 404
    assert client.get("/metrics", headers={"Authorization": "Bearer " + "t" * 40}).status_code == 200
