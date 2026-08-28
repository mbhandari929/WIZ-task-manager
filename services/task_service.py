import calendar
from datetime import timedelta

from sqlalchemy.orm import selectinload

from models import db
from models.task import Task
from services.user_service import get_user_by_id
from utils.task_validation import (
    VALID_PRIORITIES,
    VALID_STATUSES,
)
from utils.time_utils import application_today


def normalize_task_filters(
    keyword="",
    priority="",
    status="",
):
    keyword = (
        keyword.strip()
        if isinstance(keyword, str)
        else ""
    )
    priority = (
        priority.strip()
        if isinstance(priority, str)
        else ""
    )
    status = (
        status.strip()
        if isinstance(status, str)
        else ""
    )

    if priority not in VALID_PRIORITIES:
        priority = ""

    if status not in VALID_STATUSES:
        status = ""

    return keyword, priority, status


def get_filtered_tasks(
    keyword="",
    priority="",
    status="",
):
    keyword, priority, status = normalize_task_filters(
        keyword,
        priority,
        status,
    )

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

    if priority:
        query = query.filter(
            Task.priority == priority
        )

    if status:
        query = query.filter(
            Task.status == status
        )

    return query.order_by(
        Task.created_at.desc()
    ).all()


def get_task_by_id(task_id):
    return db.session.get(
        Task,
        task_id,
    )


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


def create_task_record(
    task_data,
    creator,
    assignee,
):
    task = Task(
        title=task_data["title"],
        description=task_data["description"],
        assignee=assignee.name,
        assignee_id=assignee.id,
        created_by_id=creator.id,
        priority=task_data["priority"],
        status=task_data["status"],
        due_date=task_data["due_date"],
    )

    try:
        db.session.add(task)
        db.session.commit()
        return task
    except Exception:
        db.session.rollback()
        raise


def update_task_record(
    task,
    task_data,
    assignee,
):
    task.title = task_data["title"]
    task.description = task_data["description"]
    task.assignee = assignee.name
    task.assignee_id = assignee.id
    task.priority = task_data["priority"]
    task.status = task_data["status"]
    task.due_date = task_data["due_date"]

    try:
        db.session.commit()
        return task
    except Exception:
        db.session.rollback()
        raise


def delete_task_record(task):
    try:
        db.session.delete(task)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise


def get_task_summary():
    today = application_today()

    return {
        "total": Task.query.count(),
        "pending": Task.query.filter_by(status="Pending").count(),
        "in_progress": Task.query.filter_by(status="In Progress").count(),
        "done": Task.query.filter_by(status="Done").count(),
        "overdue": Task.query.filter(
            Task.due_date.isnot(None),
            Task.due_date < today,
            Task.status != "Done",
        ).count(),
    }


def group_tasks_by_status(tasks):
    grouped_tasks = {
        "Pending": [],
        "In Progress": [],
        "Done": [],
    }

    for task in tasks:
        if task.status in grouped_tasks:
            grouped_tasks[task.status].append(task)

    return grouped_tasks


def get_task_calendar(tasks):
    today = application_today()

    weeks = calendar.Calendar(
        firstweekday=0
    ).monthdayscalendar(
        today.year,
        today.month,
    )

    tasks_by_day = {}

    for task in tasks:
        if (
            task.due_date
            and task.due_date.year == today.year
            and task.due_date.month == today.month
        ):
            tasks_by_day.setdefault(
                task.due_date.day,
                [],
            ).append(task)

    return {
        "year": today.year,
        "month": today.month,
        "weeks": weeks,
        "tasks_by_day": tasks_by_day,
        "today": today,
    }


def get_today_tasks():
    today = application_today()

    return (
        Task.query
        .filter(Task.due_date == today)
        .order_by(Task.created_at.desc())
        .all()
    )


def get_upcoming_deadlines(days=7):
    today = application_today()
    end_date = today + timedelta(days=days)

    return (
        Task.query
        .filter(
            Task.due_date > today,
            Task.due_date <= end_date,
            Task.status != "Done",
        )
        .order_by(Task.due_date.asc())
        .all()
    )


def get_recent_activity(limit=5):
    return (
        Task.query
        .order_by(Task.updated_at.desc())
        .limit(limit)
        .all()
    )
