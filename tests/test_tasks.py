from models import db
from models.task import Task
from tests.helpers import (
    create_test_user,
    extract_csrf_token,
    login_as,
)


def test_task_crud_with_relationships_and_csrf(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Task Owner",
        "task-owner@example.com",
    )

    login_as(client, user_id)

    dashboard = client.get("/")
    csrf_token = extract_csrf_token(
        dashboard
    )

    task_data = {
        "title": "Automated Task",
        "description": "Create test",
        "assignee_id": str(user_id),
        "priority": "Medium",
        "status": "Pending",
        "due_date": "2026-08-31",
    }

    response = client.post(
        "/tasks",
        data=task_data,
    )

    assert response.status_code == 400

    task_data["csrf_token"] = csrf_token

    response = client.post(
        "/tasks",
        data=task_data,
    )

    assert response.status_code == 302
    assert response.headers["Location"].endswith(
        "/"
    )

    with app.app_context():
        task = Task.query.filter_by(
            title="Automated Task"
        ).first()

        assert task is not None
        assert task.assignee == "Task Owner"
        assert task.assignee_id == user_id
        assert task.created_by_id == user_id

        task_id = task.id

    edit_page = client.get(
        f"/tasks/{task_id}/edit"
    )
    edit_token = extract_csrf_token(
        edit_page
    )

    response = client.post(
        f"/tasks/{task_id}/edit",
        data={
            "title": "Updated Task",
            "description": "Update test",
            "assignee_id": str(user_id),
            "priority": "High",
            "status": "In Progress",
            "due_date": "2026-09-01",
            "csrf_token": edit_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        task = db.session.get(
            Task,
            task_id,
        )

        assert task is not None
        assert task.title == "Updated Task"
        assert task.priority == "High"
        assert task.status == "In Progress"

    dashboard = client.get("/")
    delete_token = extract_csrf_token(
        dashboard
    )

    response = client.post(
        f"/tasks/{task_id}/delete",
        data={
            "csrf_token": delete_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        assert (
            db.session.get(Task, task_id)
            is None
        )


def test_task_title_length_is_validated(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Title Validator",
        "title-validator@example.com",
    )
    login_as(client, user_id)

    dashboard = client.get("/")
    csrf_token = extract_csrf_token(
        dashboard
    )

    response = client.post(
        "/tasks",
        data={
            "title": "a" * 201,
            "description": "",
            "assignee_id": str(user_id),
            "priority": "Medium",
            "status": "Pending",
            "due_date": "",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 400

    with app.app_context():
        assert Task.query.count() == 0
