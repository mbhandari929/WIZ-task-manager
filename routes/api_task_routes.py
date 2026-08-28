from flask import Blueprint, request

from services.auth_session_service import get_current_user
from services.comment_service import (
    create_comment,
    delete_comment,
    get_comment_by_id,
    get_comments_for_task,
)
from services.task_service import (
    create_task_record,
    delete_task_record,
    get_filtered_tasks,
    get_task_by_id,
    get_valid_assignee,
    update_task_record,
)
from utils.api_decorators import api_login_required
from utils.api_serializers import (
    serialize_comment,
    serialize_task,
)
from utils.api_validation import (
    validate_comment_json,
    validate_task_json,
)
from utils.comment_permissions import can_delete_comment
from utils.task_permissions import can_manage_task


api_task_bp = Blueprint(
    "api_tasks",
    __name__,
    url_prefix="/api",
)


def _task_not_found():
    return {
        "message": "タスクが見つかりません。",
    }, 404


def _permission_denied():
    return {
        "message": "この操作を行う権限がありません。",
    }, 403


def _validation_error(error):
    message, status_code = error
    return {"message": message}, status_code


@api_task_bp.get("/tasks")
@api_login_required
def task_list():
    current_user = get_current_user()
    tasks = get_filtered_tasks(
        keyword=request.args.get("q", "").strip(),
        priority=request.args.get(
            "priority",
            "",
        ).strip(),
        status=request.args.get(
            "status",
            "",
        ).strip(),
    )

    return {
        "tasks": [
            serialize_task(task, current_user)
            for task in tasks
        ]
    }, 200


@api_task_bp.post("/tasks")
@api_login_required
def create_task():
    task_data, error = validate_task_json(
        request.get_json(silent=True)
    )

    if error:
        return _validation_error(error)

    assignee, error = get_valid_assignee(
        task_data
    )

    if error:
        return _validation_error(error)

    current_user = get_current_user()
    task = create_task_record(
        task_data,
        current_user,
        assignee,
    )

    return {
        "task": serialize_task(
            task,
            current_user,
        )
    }, 201


@api_task_bp.get("/tasks/<int:task_id>")
@api_login_required
def task_detail(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return _task_not_found()

    current_user = get_current_user()

    return {
        "task": serialize_task(
            task,
            current_user,
        ),
        "comments": [
            serialize_comment(
                comment,
                current_user,
            )
            for comment in get_comments_for_task(
                task.id
            )
        ],
    }, 200


@api_task_bp.patch("/tasks/<int:task_id>")
@api_login_required
def update_task(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return _task_not_found()

    current_user = get_current_user()

    if not can_manage_task(current_user, task):
        return _permission_denied()

    task_data, error = validate_task_json(
        request.get_json(silent=True)
    )

    if error:
        return _validation_error(error)

    assignee, error = get_valid_assignee(
        task_data
    )

    if error:
        return _validation_error(error)

    update_task_record(
        task,
        task_data,
        assignee,
    )

    return {
        "task": serialize_task(
            task,
            current_user,
        )
    }, 200


@api_task_bp.delete("/tasks/<int:task_id>")
@api_login_required
def delete_task_route(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return _task_not_found()

    current_user = get_current_user()

    if not can_manage_task(current_user, task):
        return _permission_denied()

    delete_task_record(task)

    return {
        "message": "タスクを削除しました。",
    }, 200


@api_task_bp.post(
    "/tasks/<int:task_id>/comments"
)
@api_login_required
def add_task_comment(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return _task_not_found()

    comment_data, error = validate_comment_json(
        request.get_json(silent=True)
    )

    if error:
        return _validation_error(error)

    current_user = get_current_user()
    comment = create_comment(
        task,
        current_user,
        comment_data["content"],
    )

    return {
        "comment": serialize_comment(
            comment,
            current_user,
        )
    }, 201


@api_task_bp.delete(
    "/comments/<int:comment_id>"
)
@api_login_required
def delete_task_comment(comment_id):
    comment = get_comment_by_id(comment_id)

    if comment is None:
        return {
            "message": "コメントが見つかりません。",
        }, 404

    current_user = get_current_user()

    if not can_delete_comment(
        current_user,
        comment,
    ):
        return _permission_denied()

    delete_comment(comment)

    return {
        "message": "コメントを削除しました。",
    }, 200
