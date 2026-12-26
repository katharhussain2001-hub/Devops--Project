import os


class Config:
    """Environment-driven application configuration."""

    APP_NAME = os.getenv("APP_NAME", "DevOps Cloud Monitor")
    APP_ENV = os.getenv("APP_ENV", "development")
    APP_VERSION = os.getenv("APP_VERSION", "1.0.0")
    GIT_SHA = os.getenv("GIT_SHA", "local-dev")
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
    HOST = os.getenv("APP_HOST", "0.0.0.0")
    PORT = int(os.getenv("APP_PORT", "5000"))
    TESTING = os.getenv("FLASK_TESTING", "false").lower() == "true"
