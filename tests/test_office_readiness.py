from datetime import datetime, timedelta

from sqlalchemy import text
from werkzeug.security import check_password_hash

from app import create_app
from extensions import db
from models.audit_log import AuditLog
from models.user import User
from tests.helpers import (
    create_test_user,
    extract_csrf_token,
    login_as,
)
from utils.time_utils import utc_now


def test_first_registration_is_admin_and_second_is_blocked(
    app,
    client,
):
    response = client.post(
        "/auth/register",
        json={
            "name": "First Office Admin",
            "email": "first-office@example.com",
            "password": "OfficePass123!",
        },
    )

    assert response.status_code == 201
    assert response.get_json()["role"] == "Admin"

    second_response = client.post(
        "/auth/register",
        json={
            "name": "Unapproved User",
            "email": "unapproved@example.com",
            "password": "OfficePass123!",
        },
    )

    assert second_response.status_code == 403

    with app.app_context():
        assert User.query.count() == 1


def test_production_admin_bootstrap_uses_cli_only(
    tmp_path,
):
    database_path = (
        tmp_path / "production-bootstrap.db"
    )
    production_app = create_app(
        {
            "TESTING": True,
            "APP_ENV": "production",
            "SECRET_KEY": "production-bootstrap-test-key",
            "SESSION_COOKIE_SECURE": True,
            "SQLALCHEMY_DATABASE_URI": (
                f"sqlite:///{database_path}"
            ),
        }
    )

    with production_app.app_context():
        db.create_all()

    production_client = (
        production_app.test_client()
    )
    registration_response = (
        production_client.post(
            "/auth/register",
            json={
                "name": "Blocked Admin",
                "email": "blocked@example.com",
                "password": "OfficePass123!",
            },
        )
    )

    assert registration_response.status_code == 403

    runner = production_app.test_cli_runner()
    create_result = runner.invoke(
        args=[
            "users",
            "create-admin",
            "--name",
            "Office Admin",
            "--email",
            "office-admin@example.com",
        ],
        input=(
            "OfficePass123!\n"
            "OfficePass123!\n"
        ),
    )

    assert create_result.exit_code == 0

    with production_app.app_context():
        admin = User.query.one()
        assert admin.role == "Admin"
        assert admin.is_active is True


def test_admin_can_create_and_deactivate_employee(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Office Admin",
        "office-admin@example.com",
        role="Admin",
    )
    login_as(client, admin_id)

    admin_page = client.get("/admin/users")
    csrf_token = extract_csrf_token(admin_page)

    create_response = client.post(
        "/admin/users",
        data={
            "name": "Office Member",
            "email": "office-member@example.com",
            "password": "Temporary123!",
            "role": "Member",
            "csrf_token": csrf_token,
        },
    )

    assert create_response.status_code == 302

    with app.app_context():
        member = User.query.filter_by(
            email="office-member@example.com"
        ).one()
        member_id = member.id
        assert member.is_active is True

    admin_page = client.get("/admin/users")
    csrf_token = extract_csrf_token(admin_page)
    status_response = client.post(
        f"/admin/users/{member_id}/status",
        data={
            "is_active": "0",
            "csrf_token": csrf_token,
        },
    )

    assert status_response.status_code == 302

    with app.app_context():
        member = db.session.get(User, member_id)
        assert member.is_active is False

    login_response = client.post(
        "/auth/login",
        json={
            "email": "office-member@example.com",
            "password": "Temporary123!",
        },
    )
    assert login_response.status_code == 400


def test_password_change_invalidates_old_password(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Password User",
        "password-user@example.com",
        password="CurrentPass123!",
    )
    login_as(client, user_id)

    page = client.get("/auth/change-password")
    csrf_token = extract_csrf_token(page)
    response = client.post(
        "/auth/change-password",
        data={
            "current_password": "CurrentPass123!",
            "new_password": "NewOfficePass456!",
            "confirm_password": "NewOfficePass456!",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302
    assert client.get("/").status_code == 200

    with app.app_context():
        user = db.session.get(User, user_id)
        assert not check_password_hash(
            user.password_hash,
            "CurrentPass123!",
        )
        assert check_password_hash(
            user.password_hash,
            "NewOfficePass456!",
        )
        assert user.session_version == 1


def test_login_is_temporarily_locked_after_failures(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Lockout User",
        "lockout@example.com",
        password="CorrectPass123!",
    )

    for _ in range(5):
        response = client.post(
            "/auth/login",
            json={
                "email": "lockout@example.com",
                "password": "WrongPass123!",
            },
        )
        assert response.status_code == 400

    locked_response = client.post(
        "/auth/login",
        json={
            "email": "lockout@example.com",
            "password": "CorrectPass123!",
        },
    )
    assert locked_response.status_code == 400

    with app.app_context():
        user = db.session.get(User, user_id)
        assert user.failed_login_attempts == 5
        assert user.locked_until is not None
        user.locked_until = (
            utc_now() - timedelta(minutes=1)
        )
        db.session.commit()

    unlocked_response = client.post(
        "/auth/login",
        json={
            "email": "lockout@example.com",
            "password": "CorrectPass123!",
        },
    )
    assert unlocked_response.status_code == 200


def test_admin_password_reset_invalidates_employee_session(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Reset Admin",
        "reset-admin@example.com",
        role="Admin",
    )
    member_id = create_test_user(
        app,
        "Reset Member",
        "reset-member@example.com",
        password="OldPassword123!",
    )

    employee_client = app.test_client()
    login_as(employee_client, member_id)
    assert employee_client.get("/").status_code == 200

    login_as(client, admin_id)
    reset_page = client.get(
        f"/admin/users/{member_id}/reset-password"
    )
    csrf_token = extract_csrf_token(reset_page)
    response = client.post(
        f"/admin/users/{member_id}/reset-password",
        data={
            "password": "ResetPassword456!",
            "confirm_password": "ResetPassword456!",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302
    assert employee_client.get("/").status_code == 302

    login_response = employee_client.post(
        "/auth/login",
        json={
            "email": "reset-member@example.com",
            "password": "ResetPassword456!",
        },
    )
    assert login_response.status_code == 200


def test_successful_updates_create_audit_logs(
    app,
    client,
):
    response = client.post(
        "/auth/register",
        json={
            "name": "Audit Admin",
            "email": "audit-admin@example.com",
            "password": "AuditPassword123!",
        },
    )
    assert response.status_code == 201

    with app.app_context():
        audit_log = AuditLog.query.filter_by(
            action="INITIAL_ADMIN_REGISTER"
        ).one()
        assert audit_log.user_id is not None
        assert audit_log.status_code == 201

    audit_page = client.get("/admin/audit-logs")
    assert audit_page.status_code == 200
    assert "INITIAL_ADMIN_REGISTER" in (
        audit_page.get_data(as_text=True)
    )


def test_failed_login_is_recorded_in_audit_log(
    app,
    client,
):
    create_test_user(
        app,
        "Audit Login User",
        "audit-login@example.com",
        password="CorrectPass123!",
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "audit-login@example.com",
            "password": "WrongPass123!",
        },
    )

    assert response.status_code == 400

    with app.app_context():
        audit_log = AuditLog.query.filter_by(
            action="LOGIN",
            status_code=400,
        ).one()
        assert audit_log.user_id is None


def test_jst_datetime_filter_and_security_headers(app):
    with app.app_context():
        value = datetime(2026, 8, 26, 0, 0)
        formatted = app.jinja_env.filters[
            "format_app_datetime"
        ](value)

    assert formatted == "2026-08-26 09:00"

    client = app.test_client()
    response = client.get("/auth/login")
    assert response.headers[
        "X-Content-Type-Options"
    ] == "nosniff"
    assert response.headers[
        "X-Frame-Options"
    ] == "SAMEORIGIN"
    assert "default-src 'self'" in response.headers[
        "Content-Security-Policy"
    ]


def test_sqlite_backup_is_created_and_verified(
    tmp_path,
):
    database_path = tmp_path / "office.db"
    backup_path = tmp_path / "office-backup.db"
    backup_app = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "backup-test-secret",
            "SQLALCHEMY_DATABASE_URI": (
                f"sqlite:///{database_path}"
            ),
        }
    )

    with backup_app.app_context():
        db.create_all()
        db.session.execute(
            text(
                "CREATE TABLE alembic_version "
                "(version_num VARCHAR(32) NOT NULL)"
            )
        )
        db.session.execute(
            text(
                "INSERT INTO alembic_version "
                "(version_num) VALUES "
                "('b816dc0141f2')"
            )
        )
        db.session.commit()

    runner = backup_app.test_cli_runner()
    result = runner.invoke(
        args=[
            "backup",
            "create",
            "--destination",
            str(backup_path),
        ]
    )

    assert result.exit_code == 0, result.output
    assert backup_path.exists()
    assert "BACKUP VERIFY: PASS" in result.output

    verify_result = runner.invoke(
        args=[
            "backup",
            "verify",
            str(backup_path),
        ]
    )
    assert verify_result.exit_code == 0


def test_production_rejects_insecure_session_cookie():
    try:
        create_app(
            {
                "APP_ENV": "production",
                "SECRET_KEY": "production-test-secret-key",
                "SESSION_COOKIE_SECURE": False,
            }
        )
    except RuntimeError as error:
        assert "SESSION_COOKIE_SECURE" in str(error)
    else:
        raise AssertionError(
            "Insecure production cookie was accepted."
        )
