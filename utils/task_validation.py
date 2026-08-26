from datetime import datetime


VALID_PRIORITIES = {"Low", "Medium", "High"}
VALID_STATUSES = {"Pending", "In Progress", "Done"}
MAX_TASK_TITLE_LENGTH = 200


def validate_task_form(form):
    title = form.get("title", "").strip()
    description = form.get(
        "description",
        "",
    ).strip()
    assignee_id_text = form.get(
        "assignee_id",
        "",
    ).strip()
    priority = form.get(
        "priority",
        "Medium",
    )
    status = form.get(
        "status",
        "Pending",
    )
    due_date_text = form.get(
        "due_date",
        "",
    ).strip()

    if not title:
        return None, (
            "タイトルは必須です。",
            400,
        )

    if len(title) > MAX_TASK_TITLE_LENGTH:
        return None, (
            "タイトルは200文字以内で入力してください。",
            400,
        )

    if not assignee_id_text:
        return None, (
            "担当者を選択してください。",
            400,
        )

    try:
        assignee_id = int(assignee_id_text)
    except (TypeError, ValueError):
        return None, (
            "担当者が正しくありません。",
            400,
        )

    if assignee_id <= 0:
        return None, (
            "担当者が正しくありません。",
            400,
        )

    if priority not in VALID_PRIORITIES:
        return None, (
            "優先度が正しくありません。",
            400,
        )

    if status not in VALID_STATUSES:
        return None, (
            "ステータスが正しくありません。",
            400,
        )

    due_date = None

    if due_date_text:
        try:
            due_date = datetime.strptime(
                due_date_text,
                "%Y-%m-%d",
            ).date()
        except ValueError:
            return None, (
                "期限の日付が正しくありません。",
                400,
            )

    return {
        "title": title,
        "description": description or None,
        "assignee_id": assignee_id,
        "priority": priority,
        "status": status,
        "due_date": due_date,
    }, None
