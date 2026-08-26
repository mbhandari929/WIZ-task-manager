from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)

from models import db
from models.task import Task
from services.auth_session_service import (
    get_current_user,
)
from services.comment_service import (
    create_comment,
    delete_comment,
    get_comment_by_id,
    get_comments_for_task,
)
from utils.auth_decorators import (
    login_required,
)
from utils.comment_permissions import (
    can_delete_comment,
)
from utils.comment_validation import (
    validate_comment_form,
)


comment_bp = Blueprint(
    "comments",
    __name__,
)


def _task_not_found():
    return (
        "タスクが見つかりません。",
        404,
    )


def _comment_not_found():
    return (
        "コメントが見つかりません。",
        404,
    )


def _comment_permission_denied():
    return render_template(
        "errors/403.html"
    ), 403


@comment_bp.post(
    "/tasks/<int:task_id>/comments"
)
@login_required
def add_comment(task_id):
    task = db.session.get(
        Task,
        task_id,
    )

    if task is None:
        return _task_not_found()

    comment_data, error = (
        validate_comment_form(
            request.form
        )
    )

    if error:
        message, status_code = error

        return render_template(
            "task_detail.html",
            task=task,
            comments=get_comments_for_task(
                task.id
            ),
            comment_error=message,
            comment_form_content=request.form.get(
                "content",
                "",
            ),
        ), status_code

    create_comment(
        task,
        get_current_user(),
        comment_data["content"],
    )

    flash(
        "コメントを追加しました。",
        "success",
    )

    return redirect(
        (
            url_for(
                "tasks.task_detail",
                task_id=task.id,
            )
            + "#comments"
        )
    )


@comment_bp.post(
    "/comments/<int:comment_id>/delete"
)
@login_required
def remove_comment(comment_id):
    comment = get_comment_by_id(
        comment_id
    )

    if comment is None:
        return _comment_not_found()

    if not can_delete_comment(
        get_current_user(),
        comment,
    ):
        return _comment_permission_denied()

    task_id = comment.task_id

    delete_comment(comment)

    flash(
        "コメントを削除しました。",
        "success",
    )

    return redirect(
        (
            url_for(
                "tasks.task_detail",
                task_id=task_id,
            )
            + "#comments"
        )
    )
