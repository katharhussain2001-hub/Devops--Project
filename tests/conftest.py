import pytest

from app import create_app


@pytest.fixture()
def app():
    test_app = create_app(
        {
            "TESTING": True,
            "APP_NAME": "DevOps Test App",
            "APP_ENV": "testing",
            "APP_VERSION": "1.2.3",
            "GIT_SHA": "abc1234",
            "LOG_LEVEL": "WARNING",
        }
    )
    yield test_app


@pytest.fixture()
def client(app):
    return app.test_client()
