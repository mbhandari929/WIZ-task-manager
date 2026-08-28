from flask import Blueprint
from flask_wtf.csrf import generate_csrf

from services.auth_session_service import get_current_user
from services.task_service import (
    get_recent_activity,
    get_task_summary,
    get_today_tasks,
    get_upcoming_deadlines,
)
from utils.api_decorators import api_login_required
from utils.api_serializers import serialize_task


api_system_bp = Blueprint(
    "api_system",
    __name__,
    url_prefix="/api",
)


@api_system_bp.get("/csrf-token")
def csrf_token():
    return {
        "csrfToken": generate_csrf(),
    }, 200


@api_system_bp.get("/dashboard")
@api_login_required
def dashboard():
    current_user = get_current_user()
    summary = get_task_summary()

    return {
        "summary": {
            "total": summary["total"],
            "pending": summary["pending"],
            "inProgress": summary[
                "in_progress"
            ],
            "done": summary["done"],
            "overdue": summary["overdue"],
        },
        "todayTasks": [
            serialize_task(task, current_user)
            for task in get_today_tasks()
        ],
        "upcomingDeadlines": [
            serialize_task(task, current_user)
            for task in get_upcoming_deadlines()
        ],
        "recentActivity": [
            serialize_task(task, current_user)
            for task in get_recent_activity()
        ],
    }, 200
