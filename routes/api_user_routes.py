from flask import Blueprint

from services.user_service import get_all_users
from utils.api_decorators import api_login_required
from utils.api_serializers import serialize_assignee


api_user_bp = Blueprint(
    "api_users",
    __name__,
    url_prefix="/api/users",
)


@api_user_bp.get("/assignees")
@api_login_required
def assignees():
    users = get_all_users(active_only=True)

    return {
        "users": [
            serialize_assignee(user)
            for user in users
        ]
    }, 200
