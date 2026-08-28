from functools import wraps

from services.auth_session_service import get_current_user
from services.user_service import ADMIN_ROLE


def api_login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if get_current_user() is None:
            return {
                "message": "ログインが必要です。",
            }, 401

        return view_function(*args, **kwargs)

    return wrapped_view


def api_admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        current_user = get_current_user()

        if current_user is None:
            return {
                "message": "ログインが必要です。",
            }, 401

        if current_user.role != ADMIN_ROLE:
            return {
                "message": "管理者権限が必要です。",
            }, 403

        return view_function(*args, **kwargs)

    return wrapped_view
