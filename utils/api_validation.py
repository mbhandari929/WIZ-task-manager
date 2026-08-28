from utils.comment_validation import validate_comment_form
from utils.task_validation import validate_task_form


def _text(value):
    if value is None:
        return ""

    if isinstance(value, str):
        return value

    return str(value)


def validate_task_json(payload):
    if not isinstance(payload, dict):
        return None, (
            "入力データが正しくありません。",
            400,
        )

    form_data = {
        "title": _text(payload.get("title")),
        "description": _text(
            payload.get("description")
        ),
        "assignee_id": _text(
            payload.get("assigneeId")
        ),
        "priority": _text(
            payload.get("priority", "Medium")
        ),
        "status": _text(
            payload.get("status", "Pending")
        ),
        "due_date": _text(
            payload.get("dueDate")
        ),
    }

    return validate_task_form(form_data)


def validate_comment_json(payload):
    if not isinstance(payload, dict):
        return None, (
            "入力データが正しくありません。",
            400,
        )

    return validate_comment_form(
        {
            "content": _text(
                payload.get("content")
            )
        }
    )
