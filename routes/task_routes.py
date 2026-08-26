from flask import Blueprint, redirect, render_template, request, url_for
from sqlalchemy.orm import selectinload

from models import db
from models.task import Task
from services.auth_session_service import get_current_user
from services.comment_service import get_comments_for_task
from services.task_service import (
    get_recent_activity,
    get_task_calendar,
    get_task_summary,
    get_today_tasks,
    get_upcoming_deadlines,
    group_tasks_by_status,
)
from services.user_service import (
    get_all_users,
    get_user_by_id,
)
from utils.auth_decorators import login_required
from utils.task_permissions import can_manage_task
from utils.task_validation import (
    VALID_PRIORITIES,
    VALID_STATUSES,
    validate_task_form,
)


task_bp = Blueprint("tasks", __name__)


def get_valid_assignee(task_data):
    assignee = get_user_by_id(
        task_data["assignee_id"]
    )

    if assignee is None or not assignee.is_active:
        return None, (
            "選択した担当者が見つかりません。",
            400,
        )

    return assignee, None


def permission_denied():
    return render_template(
        "errors/403.html"
    ), 403


@task_bp.get("/")
@login_required
def task_list():
    keyword = request.args.get(
        "q",
        "",
    ).strip()
    selected_priority = request.args.get(
        "priority",
        "",
    ).strip()
    selected_status = request.args.get(
        "status",
        "",
    ).strip()

    if (
        selected_priority
        and selected_priority not in VALID_PRIORITIES
    ):
        selected_priority = ""

    if (
        selected_status
        and selected_status not in VALID_STATUSES
    ):
        selected_status = ""

    query = Task.query.options(
        selectinload(Task.comments)
    )

    if keyword:
        query = query.filter(
            db.or_(
                Task.title.contains(keyword),
                Task.assignee.contains(keyword),
            )
        )

    if selected_priority:
        query = query.filter(
            Task.priority == selected_priority
        )

    if selected_status:
        query = query.filter(
            Task.status == selected_status
        )

    tasks = query.order_by(
        Task.created_at.desc()
    ).all()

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
    task = db.session.get(
        Task,
        task_id,
    )

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    return render_template(
        "task_detail.html",
        task=task,
        comments=get_comments_for_task(
            task.id
        ),
    )


@task_bp.post("/tasks")
@login_required
def create_task():
    task_data, error = validate_task_form(
        request.form
    )

    if error:
        return error

    assignee, error = get_valid_assignee(
        task_data
    )

    if error:
        return error

    current_user = get_current_user()

    if current_user is None:
        return redirect(
            url_for("auth.login")
        )

    task = Task(
        title=task_data["title"],
        description=task_data["description"],
        assignee=assignee.name,
        assignee_id=assignee.id,
        created_by_id=current_user.id,
        priority=task_data["priority"],
        status=task_data["status"],
        due_date=task_data["due_date"],
    )

    try:
        db.session.add(task)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(
        url_for("tasks.task_list")
    )


@task_bp.route(
    "/tasks/<int:task_id>/edit",
    methods=["GET", "POST"],
)
@login_required
def edit_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    current_user = get_current_user()

    if not can_manage_task(
        current_user,
        task,
    ):
        return permission_denied()

    if request.method == "GET":
        return render_template(
            "edit.html",
            task=task,
            users=get_all_users(active_only=True),
        )

    task_data, error = validate_task_form(
        request.form
    )

    if error:
        return error

    assignee, error = get_valid_assignee(
        task_data
    )

    if error:
        return error

    task.title = task_data["title"]
    task.description = task_data["description"]
    task.assignee = assignee.name
    task.assignee_id = assignee.id
    task.priority = task_data["priority"]
    task.status = task_data["status"]
    task.due_date = task_data["due_date"]

    try:
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(
        url_for("tasks.task_list")
    )


@task_bp.post("/tasks/<int:task_id>/delete")
@login_required
def delete_task(task_id):
    task = db.session.get(Task, task_id)

    if task is None:
        return (
            "タスクが見つかりません。",
            404,
        )

    current_user = get_current_user()

    if not can_manage_task(
        current_user,
        task,
    ):
        return permission_denied()

    try:
        db.session.delete(task)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise

    return redirect(
        url_for("tasks.task_list")
    )
