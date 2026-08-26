from werkzeug.security import check_password_hash

from models.user import User
from tests.helpers import extract_csrf_token


def test_dashboard_requires_login(client):
    response = client.get("/")

    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        "/auth/login"
    )


def test_registration_login_logout_flow(
    app,
    client,
):
    email = "auth-flow@example.com"
    password = "TestPass123!"

    register_page = client.get(
        "/auth/register"
    )
    register_token = extract_csrf_token(
        register_page
    )

    response = client.post(
        "/auth/register",
        data={
            "name": "Auth Flow",
            "email": email,
            "password": password,
            "csrf_token": register_token,
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        "/"
    )

    response = client.get("/auth/me")

    assert response.status_code == 200
    assert response.get_json()["email"] == email

    dashboard = client.get("/")
    logout_token = extract_csrf_token(
        dashboard
    )

    response = client.post(
        "/auth/logout",
        data={
            "_web": "1",
            "csrf_token": logout_token,
        },
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        "/auth/login"
    )

    response = client.post(
        "/auth/login",
        json={
            "email": email,
            "password": password,
        },
    )

    assert response.status_code == 200
    assert response.get_json()["email"] == email

    with app.app_context():
        user = User.query.filter_by(
            email=email
        ).first()

        assert user is not None
        assert user.password_hash != password
        assert check_password_hash(
            user.password_hash,
            password,
        )


def test_web_registration_requires_csrf(
    client,
):
    response = client.post(
        "/auth/register",
        data={
            "name": "No Token",
            "email": "no-token@example.com",
            "password": "TestPass123!",
        },
    )

    assert response.status_code == 400


def test_json_registration_without_csrf(
    client,
):
    response = client.post(
        "/auth/register",
        json={
            "name": "JSON User",
            "email": "json-user@example.com",
            "password": "TestPass123!",
        },
    )

    assert response.status_code == 201
    assert (
        response.get_json()["email"]
        == "json-user@example.com"
    )


def test_json_logout_requires_csrf(client):
    register_response = client.post(
        "/auth/register",
        json={
            "name": "Protected Session",
            "email": "protected-session@example.com",
            "password": "TestPass123!",
        },
    )

    assert register_response.status_code == 201

    logout_response = client.post(
        "/auth/logout",
        json={},
    )

    assert logout_response.status_code == 400
    assert client.get("/auth/me").status_code == 200
