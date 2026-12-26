import json
import logging


def test_index_returns_dashboard_html(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"DevOps Test App" in response.data
    assert b"v1.2.3" in response.data
    assert b"testing" in response.data
    assert "X-Request-ID" in response.headers


def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "DevOps Test App"
    assert payload["environment"] == "testing"
    assert payload["version"] == "1.2.3"
    assert payload["uptime_seconds"] >= 0
    assert "timestamp" in payload


def test_api_info_endpoint(client):
    response = client.get("/api/info")
    assert response.status_code == 200
    payload = response.get_json()
    assert payload["app_name"] == "DevOps Test App"
    assert payload["git_sha"] == "abc1234"
    assert payload["endpoints"]["health"] == "/health"
    assert payload["endpoints"]["metrics"] == "/metrics"


def test_metrics_endpoint_exposes_prometheus_metrics(client):
    # Generate traffic before reading metrics
    client.get("/health")
    client.get("/api/info")

    response = client.get("/metrics")
    assert response.status_code == 200
    body = response.data.decode("utf-8")
    assert "http_requests_total" in body
    assert "http_request_duration_seconds" in body
    assert "app_up" in body
    assert "app_build_info" in body


def test_not_found_returns_structured_json(client):
    response = client.get("/does-not-exist")
    assert response.status_code == 404
    payload = response.get_json()
    assert payload["error"] == "Not Found"
    assert payload["status"] == 404
    assert payload["path"] == "/does-not-exist"


def test_method_not_allowed_returns_json(client):
    response = client.post("/health")
    assert response.status_code == 405
    payload = response.get_json()
    assert payload["status"] == 405


def test_request_id_header_is_propagated(client):
    response = client.get("/health", headers={"X-Request-ID": "trace-xyz-123"})
    assert response.status_code == 200
    assert response.headers.get("X-Request-ID") == "trace-xyz-123"


def test_structured_json_logging(app, client, caplog):
    with caplog.at_level(logging.INFO, logger=app.logger.name):
        client.get("/health")

    # Verify the root formatter formats records as valid JSON
    formatter = logging.getLogger().handlers[0].formatter
    assert caplog.records
    formatted = formatter.format(caplog.records[-1])
    parsed = json.loads(formatted)
    assert parsed["message"] == "http_request"
    assert parsed["path"] == "/health"
    assert parsed["status"] == 200
