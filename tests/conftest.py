import pytest

from app import create_app
from extensions import db


@pytest.fixture()
def app():
    test_app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "automated-test-secret-key",
            "SQLALCHEMY_DATABASE_URI": (
                "sqlite:///:memory:"
            ),
            "SESSION_COOKIE_SECURE": False,
            "WTF_CSRF_ENABLED": True,
            "WTF_CSRF_CHECK_DEFAULT": False,
        }
    )

    with test_app.app_context():
        db.create_all()

    yield test_app

    with test_app.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def runner(app):
    return app.test_cli_runner()
