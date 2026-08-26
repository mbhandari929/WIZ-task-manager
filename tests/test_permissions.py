from datetime import date

from models import db
from models.task import Task
from models.user import User
from tests.helpers import (
    create_test_user,
    extract_csrf_token,
    login_as,
)


def create_owner_task(app, owner_id):
    with app.app_context():
        owner = db.session.get(
            User,
            owner_id,
        )

        task = Task(
            title="Protected Task",
            description="Permission test",
            assignee=owner.name,
            assignee_id=owner.id,
            created_by_id=owner.id,
            priority="Medium",
            status="Pending",
            due_date=date.today(),
        )

        db.session.add(task)
        db.session.commit()

        return task.id


def test_member_cannot_modify_other_users_task(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Owner",
        "owner@example.com",
    )
    outsider_id = create_test_user(
        app,
        "Outsider",
        "outsider@example.com",
    )
    task_id = create_owner_task(
        app,
        owner_id,
    )

    login_as(client, outsider_id)

    response = client.get(
        f"/tasks/{task_id}/edit"
    )

    assert response.status_code == 403

    dashboard = client.get("/")
    csrf_token = extract_csrf_token(
        dashboard
    )

    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": csrf_token},
    )

    assert response.status_code == 403

    html = dashboard.get_data(
        as_text=True
    )
    read_only_label = (
        "\u95b2\u89a7\u306e\u307f"
    )

    assert dashboard.status_code == 200
    assert read_only_label in html
    assert f"/tasks/{task_id}/edit" not in html

    with app.app_context():
        assert (
            db.session.get(Task, task_id)
            is not None
        )


def test_admin_can_delete_any_task(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Owner",
        "admin-owner@example.com",
    )
    admin_id = create_test_user(
        app,
        "Administrator",
        "admin@example.com",
        role="Admin",
    )
    task_id = create_owner_task(
        app,
        owner_id,
    )

    login_as(client, admin_id)

    dashboard = client.get("/")
    csrf_token = extract_csrf_token(
        dashboard
    )

    response = client.post(
        f"/tasks/{task_id}/delete",
        data={"csrf_token": csrf_token},
    )

    assert response.status_code == 302

    with app.app_context():
        assert (
            db.session.get(Task, task_id)
            is None
        )


def test_json_task_delete_requires_csrf(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Owner",
        "json-delete-owner@example.com",
    )
    admin_id = create_test_user(
        app,
        "Administrator",
        "json-delete-admin@example.com",
        role="Admin",
    )
    task_id = create_owner_task(
        app,
        owner_id,
    )

    login_as(client, admin_id)

    response = client.post(
        f"/tasks/{task_id}/delete",
        json={},
    )

    assert response.status_code == 400

    with app.app_context():
        assert (
            db.session.get(Task, task_id)
            is not None
        )
