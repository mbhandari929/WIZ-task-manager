from services.user_service import (
    get_user_by_id,
    verify_user_password,
)
from tests.helpers import (
    create_test_user,
    login_as,
)


def csrf_headers(client):
    response = client.get(
        "/api/csrf-token"
    )

    assert response.status_code == 200

    return {
        "X-CSRFToken": response.get_json()[
            "csrfToken"
        ]
    }


def test_json_login_and_current_user(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Member User",
        "member@example.com",
    )

    response = client.post(
        "/auth/login",
        json={
            "email": "member@example.com",
            "password": "TestPass123!",
        },
    )

    assert response.status_code == 200
    assert response.get_json()["id"] == user_id

    current_user = client.get("/auth/me")

    assert current_user.status_code == 200
    assert current_user.get_json()[
        "email"
    ] == "member@example.com"


def test_task_and_comment_json_api(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Task Owner",
        "owner@example.com",
    )
    assignee_id = create_test_user(
        app,
        "Task Assignee",
        "assignee@example.com",
    )

    login_as(client, owner_id)
    headers = csrf_headers(client)

    created = client.post(
        "/api/tasks",
        json={
            "title": "React API task",
            "description": "API integration test",
            "assigneeId": assignee_id,
            "priority": "High",
            "status": "Pending",
            "dueDate": "2026-08-30",
        },
        headers=headers,
    )

    assert created.status_code == 201
    task = created.get_json()["task"]
    task_id = task["id"]
    assert task["canManage"] is True
    assert task["assignee"]["id"] == assignee_id
    assert task["createdBy"]["id"] == owner_id
    assert "+09:00" in task["createdAt"]

    filtered = client.get(
        "/api/tasks?q=React&priority=High&status=Pending"
    )

    assert filtered.status_code == 200
    assert len(filtered.get_json()["tasks"]) == 1

    updated = client.patch(
        f"/api/tasks/{task_id}",
        json={
            "title": "React API task updated",
            "description": "Updated",
            "assigneeId": assignee_id,
            "priority": "Medium",
            "status": "In Progress",
            "dueDate": "2026-08-31",
        },
        headers=headers,
    )

    assert updated.status_code == 200
    assert updated.get_json()["task"][
        "status"
    ] == "In Progress"

    comment = client.post(
        f"/api/tasks/{task_id}/comments",
        json={"content": "確認しました。"},
        headers=headers,
    )

    assert comment.status_code == 201
    comment_data = comment.get_json()["comment"]
    comment_id = comment_data["id"]
    assert comment_data["authorRole"] == "Member"
    assert "+09:00" in comment_data["createdAt"]

    detail = client.get(
        f"/api/tasks/{task_id}"
    )

    assert detail.status_code == 200
    assert len(detail.get_json()["comments"]) == 1

    deleted_comment = client.delete(
        f"/api/comments/{comment_id}",
        headers=headers,
    )

    assert deleted_comment.status_code == 200

    deleted_task = client.delete(
        f"/api/tasks/{task_id}",
        headers=headers,
    )

    assert deleted_task.status_code == 200


def test_dashboard_and_assignee_json_api(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Dashboard User",
        "dashboard@example.com",
    )

    login_as(client, user_id)

    dashboard = client.get("/api/dashboard")

    assert dashboard.status_code == 200
    payload = dashboard.get_json()
    assert payload["summary"]["total"] == 0
    assert payload["recentActivity"] == []

    assignees = client.get("/api/users/assignees")

    assert assignees.status_code == 200
    assert assignees.get_json()["users"] == [
        {
            "id": user_id,
            "name": "Dashboard User",
        }
    ]


def test_admin_json_api(
    app,
    client,
):
    admin_id = create_test_user(
        app,
        "Admin User",
        "admin@example.com",
        role="Admin",
    )
    member_id = create_test_user(
        app,
        "Member User",
        "member@example.com",
    )

    login_as(client, admin_id)
    headers = csrf_headers(client)

    users = client.get("/api/admin/users")

    assert users.status_code == 200
    assert users.get_json()["summary"][
        "total"
    ] == 2

    created = client.post(
        "/api/admin/users",
        json={
            "name": "New Member",
            "email": "new-member@example.com",
            "password": "NewMember123!",
            "role": "Member",
        },
        headers=headers,
    )

    assert created.status_code == 201

    role_update = client.patch(
        f"/api/admin/users/{member_id}/role",
        json={"role": "Admin"},
        headers=headers,
    )

    assert role_update.status_code == 200
    assert role_update.get_json()["user"][
        "role"
    ] == "Admin"

    status_update = client.patch(
        f"/api/admin/users/{member_id}/status",
        json={"isActive": False},
        headers=headers,
    )

    assert status_update.status_code == 200
    assert status_update.get_json()["user"][
        "isActive"
    ] is False

    password_reset = client.post(
        f"/api/admin/users/{member_id}/reset-password",
        json={
            "password": "ChangedPass123!",
            "confirmPassword": "ChangedPass123!",
        },
        headers=headers,
    )

    assert password_reset.status_code == 200

    audit_logs = client.get(
        "/api/admin/audit-logs"
    )

    assert audit_logs.status_code == 200
    assert audit_logs.get_json()[
        "auditLogs"
    ]


def test_json_change_password(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Password User",
        "password@example.com",
    )

    login_as(client, user_id)
    headers = csrf_headers(client)

    response = client.post(
        "/auth/change-password",
        json={
            "currentPassword": "TestPass123!",
            "newPassword": "ChangedPass123!",
            "confirmPassword": "ChangedPass123!",
        },
        headers=headers,
    )

    assert response.status_code == 200

    with app.app_context():
        user = get_user_by_id(user_id)
        assert verify_user_password(
            user,
            "ChangedPass123!",
        )
        assert not verify_user_password(
            user,
            "TestPass123!",
        )


def test_json_api_requires_login_and_csrf(
    app,
    client,
):
    unauthorized = client.get("/api/tasks")

    assert unauthorized.status_code == 401
    assert unauthorized.get_json()["message"]

    user_id = create_test_user(
        app,
        "CSRF User",
        "csrf@example.com",
    )
    assignee_id = create_test_user(
        app,
        "CSRF Assignee",
        "csrf-assignee@example.com",
    )

    login_as(client, user_id)

    rejected = client.post(
        "/api/tasks",
        json={
            "title": "Missing CSRF",
            "description": "Should be rejected",
            "assigneeId": assignee_id,
            "priority": "Medium",
            "status": "Pending",
            "dueDate": "2026-08-30",
        },
    )

    assert rejected.status_code == 400


def test_member_cannot_access_admin_json_api(
    app,
    client,
):
    member_id = create_test_user(
        app,
        "Member Only",
        "member-only@example.com",
    )

    login_as(client, member_id)

    response = client.get("/api/admin/users")

    assert response.status_code == 403
    assert response.get_json()["message"]
