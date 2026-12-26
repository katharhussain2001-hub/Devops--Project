import json
import logging
import sys
import time
import uuid
from datetime import datetime, timezone

from flask import Flask, g, jsonify, request
from werkzeug.exceptions import HTTPException

from app.config import Config
from app.metrics import APP_INFO, APP_UP, IN_PROGRESS, REQUEST_COUNT, REQUEST_LATENCY
from app.routes import bp as main_bp


class JsonFormatter(logging.Formatter):
    """Formats log records as single-line structured JSON."""

    def format(self, record: logging.LogRecord) -> str:
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        for key in ("request_id", "method", "path", "status", "duration_ms", "remote_addr"):
            value = getattr(record, key, None)
            if value is not None:
                payload[key] = value
        if record.exc_info:
            payload["exception"] = self.formatException(record.exc_info)
        return json.dumps(payload)


def configure_logging(app: Flask) -> None:
    """Configure structured JSON logging on the Flask app and root logger."""
    level_name = app.config.get("LOG_LEVEL", "INFO")
    level = getattr(logging, level_name, logging.INFO)

    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(JsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(level)

    app.logger.handlers.clear()
    app.logger.propagate = True
    app.logger.setLevel(level)


def _endpoint_label() -> str:
    """Normalize endpoint path for bounded Prometheus label cardinality."""
    if request.url_rule is not None:
        return request.url_rule.rule
    return "unmatched"


def create_app(config_overrides: dict | None = None) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config.from_object(Config)
    app.config["START_TIME"] = time.time()

    if config_overrides:
        app.config.update(config_overrides)

    configure_logging(app)

    APP_UP.set(1)
    APP_INFO.clear()
    APP_INFO.labels(
        app_name=app.config["APP_NAME"],
        version=app.config["APP_VERSION"],
        environment=app.config["APP_ENV"],
        git_sha=app.config["GIT_SHA"],
    ).set(1)

    app.register_blueprint(main_bp)

    @app.before_request
    def before_request_hook() -> None:
        g.start_time = time.perf_counter()
        g.request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        g.metrics_endpoint = _endpoint_label()
        IN_PROGRESS.labels(method=request.method, endpoint=g.metrics_endpoint).inc()

    @app.after_request
    def after_request_hook(response):
        duration = max(0.0, time.perf_counter() - getattr(g, "start_time", time.perf_counter()))
        endpoint = getattr(g, "metrics_endpoint", "unknown")

        if endpoint != "/metrics":
            REQUEST_COUNT.labels(
                method=request.method,
                endpoint=endpoint,
                status=str(response.status_code),
            ).inc()
            REQUEST_LATENCY.labels(method=request.method, endpoint=endpoint).observe(duration)

        request_id = getattr(g, "request_id", None)
        if request_id:
            response.headers["X-Request-ID"] = request_id

        app.logger.info(
            "http_request",
            extra={
                "request_id": request_id,
                "method": request.method,
                "path": request.path,
                "status": response.status_code,
                "duration_ms": round(duration * 1000, 2),
                "remote_addr": request.headers.get("X-Forwarded-For", request.remote_addr),
            },
        )
        return response

    @app.teardown_request
    def teardown_request_hook(_exc) -> None:
        endpoint = getattr(g, "metrics_endpoint", None)
        if endpoint is not None:
            IN_PROGRESS.labels(method=request.method, endpoint=endpoint).dec()

    @app.errorhandler(HTTPException)
    def handle_http_exception(exc: HTTPException):
        app.logger.warning(
            "http_exception",
            extra={
                "request_id": getattr(g, "request_id", None),
                "method": request.method,
                "path": request.path,
                "status": exc.code,
            },
        )
        return (
            jsonify(
                {
                    "error": exc.name,
                    "status": exc.code,
                    "message": exc.description,
                    "path": request.path,
                }
            ),
            exc.code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_exception(exc: Exception):
        app.logger.exception(
            "unhandled_exception",
            extra={
                "request_id": getattr(g, "request_id", None),
                "method": request.method,
                "path": request.path,
                "status": 500,
            },
        )
        return (
            jsonify(
                {
                    "error": "Internal Server Error",
                    "status": 500,
                    "message": "An unexpected error occurred.",
                    "path": request.path,
                }
            ),
            500,
        )

    return app
