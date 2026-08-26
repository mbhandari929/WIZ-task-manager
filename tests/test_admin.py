from models import db
from models.user import User
from tests.helpers import (
    create_test_user,
    extract_csrf_token,
    login_as,
)


def test_member_cannot_access_admin_page(
    app,
    client,
):
    member_id = create_test_user(
        app,
        "Member User",
        "member-access@example.com",
    )

    login_as(client, member_id)

    response = client.get("/admin/users")

    assert response.status_code == 403

    dashboard = client.get("/")
    html = dashboard.get_data(as_text=True)

    assert 'href="/admin/users"' not in html


def test_admin_can_view_user_management(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Admin User",
        "admin-view@example.com",
        role="Admin",
    )
    member_id = create_test_user(
        app,
        "Member User",
        "member-view@example.com",
    )

    login_as(client, admin_id)

    response = client.get("/admin/users")
    html = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "member-view@example.com" in html
    assert 'href="/admin/users"' in html
    assert (
        f'action="/admin/users/{member_id}/role"'
        in html
    )
    assert 'name="csrf_token"' in html


def test_admin_can_change_member_role(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Admin User",
        "admin-change@example.com",
        role="Admin",
    )
    member_id = create_test_user(
        app,
        "Member User",
        "member-change@example.com",
    )

    login_as(client, admin_id)

    response = client.post(
        f"/admin/users/{member_id}/role",
        data={"role": "Admin"},
    )

    assert response.status_code == 400

    admin_page = client.get("/admin/users")
    csrf_token = extract_csrf_token(
        admin_page
    )

    response = client.post(
        f"/admin/users/{member_id}/role",
        data={
            "role": "Admin",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        member = db.session.get(
            User,
            member_id,
        )

        assert member.role == "Admin"


def test_admin_cannot_demote_self(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Admin User",
        "admin-self@example.com",
        role="Admin",
    )

    login_as(client, admin_id)

    admin_page = client.get("/admin/users")
    csrf_token = extract_csrf_token(
        admin_page
    )

    response = client.post(
        f"/admin/users/{admin_id}/role",
        data={
            "role": "Member",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        admin = db.session.get(
            User,
            admin_id,
        )

        assert admin.role == "Admin"


def test_cli_can_create_first_admin(
    app,
    runner,
):
    user_id = create_test_user(
        app,
        "First Admin",
        "first-admin@example.com",
    )

    result = runner.invoke(
        args=[
            "users",
            "set-role",
            "--email",
            "first-admin@example.com",
            "--role",
            "Admin",
        ]
    )

    assert result.exit_code == 0
    assert "-> Admin" in result.output

    with app.app_context():
        user = db.session.get(
            User,
            user_id,
        )

        assert user.role == "Admin"


def test_cli_cannot_demote_last_admin(
    app,
    runner,
):
    admin_id = create_test_user(
        app,
        "Only Admin",
        "only-admin@example.com",
        role="Admin",
    )

    result = runner.invoke(
        args=[
            "users",
            "set-role",
            "--email",
            "only-admin@example.com",
            "--role",
            "Member",
        ]
    )

    assert result.exit_code != 0
    assert "At least one Admin" in result.output

    with app.app_context():
        admin = db.session.get(
            User,
            admin_id,
        )

        assert admin.role == "Admin"
