import platform
import socket
import time
from datetime import datetime, timezone

from flask import Blueprint, Response, current_app, jsonify, render_template
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

bp = Blueprint("main", __name__)


def _uptime_seconds() -> float:
    start_time = current_app.config.get("START_TIME", time.time())
    return round(max(0.0, time.time() - start_time), 2)


@bp.get("/")
def index():
    """Render the responsive application status dashboard."""
    context = {
        "app_name": current_app.config["APP_NAME"],
        "environment": current_app.config["APP_ENV"],
        "version": current_app.config["APP_VERSION"],
        "git_sha": current_app.config["GIT_SHA"],
        "hostname": socket.gethostname(),
        "uptime_seconds": _uptime_seconds(),
    }
    return render_template("index.html", **context)


@bp.get("/health")
def health():
    """Return service liveness and readiness status."""
    return (
        jsonify(
            {
                "status": "healthy",
                "service": current_app.config["APP_NAME"],
                "environment": current_app.config["APP_ENV"],
                "version": current_app.config["APP_VERSION"],
                "uptime_seconds": _uptime_seconds(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
            }
        ),
        200,
    )


@bp.get("/api/info")
def api_info():
    """Return application metadata and runtime diagnostics."""
    return (
        jsonify(
            {
                "app_name": current_app.config["APP_NAME"],
                "environment": current_app.config["APP_ENV"],
                "version": current_app.config["APP_VERSION"],
                "git_sha": current_app.config["GIT_SHA"],
                "hostname": socket.gethostname(),
                "python_version": platform.python_version(),
                "uptime_seconds": _uptime_seconds(),
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "endpoints": {
                    "dashboard": "/",
                    "health": "/health",
                    "info": "/api/info",
                    "metrics": "/metrics",
                },
            }
        ),
        200,
    )


@bp.get("/metrics")
def metrics():
    """Expose Prometheus-compatible application metrics."""
    return Response(generate_latest(), status=200, mimetype=CONTENT_TYPE_LATEST)
