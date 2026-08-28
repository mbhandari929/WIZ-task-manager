from flask import Blueprint, redirect, render_template, request, url_for

from services.auth_session_service import get_current_user
from services.comment_service import get_comments_for_task
from services.task_service import (
    create_task_record,
    delete_task_record,
    get_filtered_tasks,
    get_recent_activity,
    get_task_by_id,
    get_task_calendar,
    get_task_summary,
    get_today_tasks,
    get_upcoming_deadlines,
    get_valid_assignee,
    group_tasks_by_status,
    normalize_task_filters,
    update_task_record,
)
from services.user_service import get_all_users
from utils.auth_decorators import login_required
from utils.task_permissions import can_manage_task
from utils.task_validation import validate_task_form


task_bp = Blueprint("tasks", __name__)


def permission_denied():
    return render_template(
        "errors/403.html"
    ), 403


@task_bp.get("/")
@login_required
def task_list():
    keyword, selected_priority, selected_status = normalize_task_filters(
        request.args.get("q", ""),
        request.args.get("priority", ""),
        request.args.get("status", ""),
    )
    tasks = get_filtered_tasks(
        keyword=keyword,
        priority=selected_priority,
        status=selected_status,
    )

    return render_template(
        "index.html",
        tasks=tasks,
        users=get_all_users(active_only=True),
        keyword=keyword,
        selected_priority=selected_priority,
        selected_status=selected_status,
        summary=get_task_summary(),
        kanban_tasks=group_tasks_by_status(tasks),
        calendar_data=get_task_calendar(tasks),
        today_tasks=get_today_tasks(),
        upcoming_deadlines=get_upcoming_deadlines(),
        recent_activity=get_recent_activity(),
    )


@task_bp.get("/tasks/<int:task_id>")
@login_required
def task_detail(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    return render_template(
        "task_detail.html",
        task=task,
        comments=get_comments_for_task(task.id),
    )


@task_bp.post("/tasks")
@login_required
def create_task():
    task_data, error = validate_task_form(request.form)

    if error:
        return error

    assignee, error = get_valid_assignee(task_data)

    if error:
        return error

    current_user = get_current_user()

    if current_user is None:
        return redirect(url_for("auth.login"))

    create_task_record(task_data, current_user, assignee)

    return redirect(url_for("tasks.task_list"))


@task_bp.route(
    "/tasks/<int:task_id>/edit",
    methods=["GET", "POST"],
)
@login_required
def edit_task(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    current_user = get_current_user()

    if not can_manage_task(current_user, task):
        return permission_denied()

    if request.method == "GET":
        return render_template(
            "edit.html",
            task=task,
            users=get_all_users(active_only=True),
        )

    task_data, error = validate_task_form(request.form)

    if error:
        return error

    assignee, error = get_valid_assignee(task_data)

    if error:
        return error

    update_task_record(task, task_data, assignee)

    return redirect(url_for("tasks.task_list"))


@task_bp.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id):
    task = get_task_by_id(task_id)

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    current_user = get_current_user()

    if not can_manage_task(current_user, task):
        return permission_denied()

    delete_task_record(task)

    return redirect(url_for("tasks.task_list"))
