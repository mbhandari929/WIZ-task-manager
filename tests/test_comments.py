from models import db
from models.comment import Comment
from models.task import Task
from models.user import User
from services.comment_service import create_comment
from tests.helpers import (
    create_test_user,
    extract_csrf_token,
    login_as,
)


def create_task_for_comment_test(
    app,
    owner_id,
):
    with app.app_context():
        owner = db.session.get(
            User,
            owner_id,
        )

        task = Task(
            title="Comment Test Task",
            description="Task discussion test",
            assignee=owner.name,
            assignee_id=owner.id,
            created_by_id=owner.id,
            priority="Medium",
            status="Pending",
        )

        db.session.add(task)
        db.session.commit()

        return task.id


def create_comment_for_test(
    app,
    task_id,
    user_id,
    content="Existing comment",
):
    with app.app_context():
        task = db.session.get(
            Task,
            task_id,
        )
        user = db.session.get(
            User,
            user_id,
        )

        comment = create_comment(
            task,
            user,
            content,
        )

        return comment.id


def test_member_can_add_comment_to_task(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Task Owner",
        "comment-owner@example.com",
    )
    member_id = create_test_user(
        app,
        "Comment Member",
        "comment-member@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        owner_id,
    )

    login_as(client, member_id)

    detail_page = client.get(
        f"/tasks/{task_id}"
    )

    assert detail_page.status_code == 200

    csrf_token = extract_csrf_token(
        detail_page
    )

    response = client.post(
        f"/tasks/{task_id}/comments",
        data={
            "content": "Member comment",
        },
    )

    assert response.status_code == 400

    response = client.post(
        f"/tasks/{task_id}/comments",
        data={
            "content": "Member comment",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302
    assert response.headers[
        "Location"
    ].endswith("#comments")

    with app.app_context():
        comment = Comment.query.one()

        assert comment.task_id == task_id
        assert comment.user_id == member_id
        assert comment.content == "Member comment"


def test_comment_validation(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Validation User",
        "comment-validation@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        user_id,
    )

    login_as(client, user_id)

    detail_page = client.get(
        f"/tasks/{task_id}"
    )
    csrf_token = extract_csrf_token(
        detail_page
    )

    response = client.post(
        f"/tasks/{task_id}/comments",
        data={
            "content": "   ",
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 400

    response = client.post(
        f"/tasks/{task_id}/comments",
        data={
            "content": "a" * 1001,
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 400

    with app.app_context():
        assert Comment.query.count() == 0


def test_comment_author_can_delete_comment(
    app,
    client,
):
    user_id = create_test_user(
        app,
        "Comment Author",
        "comment-author@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        user_id,
    )
    comment_id = create_comment_for_test(
        app,
        task_id,
        user_id,
    )

    login_as(client, user_id)

    detail_page = client.get(
        f"/tasks/{task_id}"
    )
    csrf_token = extract_csrf_token(
        detail_page
    )

    response = client.post(
        f"/comments/{comment_id}/delete",
        data={
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        assert (
            db.session.get(
                Comment,
                comment_id,
            )
            is None
        )


def test_other_member_cannot_delete_comment(
    app,
    client,
):
    author_id = create_test_user(
        app,
        "Comment Author",
        "protected-author@example.com",
    )
    outsider_id = create_test_user(
        app,
        "Other Member",
        "protected-outsider@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        author_id,
    )
    comment_id = create_comment_for_test(
        app,
        task_id,
        author_id,
    )

    login_as(client, outsider_id)

    detail_page = client.get(
        f"/tasks/{task_id}"
    )
    csrf_token = extract_csrf_token(
        detail_page
    )

    response = client.post(
        f"/comments/{comment_id}/delete",
        data={
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 403

    with app.app_context():
        assert (
            db.session.get(
                Comment,
                comment_id,
            )
            is not None
        )


def test_admin_can_delete_any_comment(
    app,
    client,
):
    author_id = create_test_user(
        app,
        "Comment Author",
        "admin-delete-author@example.com",
    )
    admin_id = create_test_user(
        app,
        "Comment Admin",
        "comment-admin@example.com",
        role="Admin",
    )
    task_id = create_task_for_comment_test(
        app,
        author_id,
    )
    comment_id = create_comment_for_test(
        app,
        task_id,
        author_id,
    )

    login_as(client, admin_id)

    detail_page = client.get(
        f"/tasks/{task_id}"
    )
    csrf_token = extract_csrf_token(
        detail_page
    )

    response = client.post(
        f"/comments/{comment_id}/delete",
        data={
            "csrf_token": csrf_token,
        },
    )

    assert response.status_code == 302

    with app.app_context():
        assert (
            db.session.get(
                Comment,
                comment_id,
            )
            is None
        )


def test_deleting_task_cascades_to_comments(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Cascade Owner",
        "cascade-owner@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        owner_id,
    )
    comment_id = create_comment_for_test(
        app,
        task_id,
        owner_id,
    )

    login_as(client, owner_id)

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
        assert db.session.get(Task, task_id) is None
        assert (
            db.session.get(Comment, comment_id)
            is None
        )


def test_task_detail_hides_edit_from_outsider(
    app,
    client,
):
    owner_id = create_test_user(
        app,
        "Task Owner",
        "detail-owner@example.com",
    )
    outsider_id = create_test_user(
        app,
        "Detail Viewer",
        "detail-viewer@example.com",
    )
    task_id = create_task_for_comment_test(
        app,
        owner_id,
    )

    comment_id = create_comment_for_test(
        app,
        task_id,
        owner_id,
        content="Visible discussion",
    )

    login_as(client, outsider_id)

    response = client.get(
        f"/tasks/{task_id}"
    )
    html = response.get_data(
        as_text=True
    )

    assert response.status_code == 200
    assert "Comment Test Task" in html
    assert "Visible discussion" in html
    assert (
        f"/tasks/{task_id}/edit"
        not in html
    )
    assert (
        f"/comments/{comment_id}/delete"
        not in html
    )
