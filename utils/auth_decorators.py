from functools import wraps

from flask import redirect, url_for

from services.auth_session_service import get_current_user


def login_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        if get_current_user() is None:
            return redirect(url_for("auth.login"))

        return view_function(*args, **kwargs)

    return wrapped_view
