from functools import wraps

from flask import (
    redirect,
    render_template,
    url_for,
)

from services.auth_session_service import (
    get_current_user,
)
from services.user_service import ADMIN_ROLE


def admin_required(view_function):
    @wraps(view_function)
    def wrapped_view(*args, **kwargs):
        current_user = get_current_user()

        if current_user is None:
            return redirect(
                url_for("auth.login")
            )

        if current_user.role != ADMIN_ROLE:
            return render_template(
                "errors/403.html"
            ), 403

        return view_function(
            *args,
            **kwargs,
        )

    return wrapped_view
