import calendar
from datetime import timedelta

from models.task import Task
from utils.time_utils import application_today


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
