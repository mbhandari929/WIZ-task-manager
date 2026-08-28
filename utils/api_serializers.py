from utils.comment_permissions import can_delete_comment
from utils.task_permissions import can_manage_task
from utils.time_utils import to_application_time


def _datetime_value(value):
    local_value = to_application_time(value)

    if local_value is None:
        return ""

    return local_value.isoformat()


def _date_value(value):
    return value.isoformat() if value is not None else None


def serialize_assignee(user):
    return {
        "id": user.id,
        "name": user.name,
    }


def serialize_task(task, current_user):
    assignee = task.assignee_user
    creator = task.created_by_user

    return {
        "id": task.id,
        "title": task.title,
        "description": task.description,
        "assignee": {
            "id": task.assignee_id,
            "name": (
                assignee.name
                if assignee is not None
                else task.assignee
            ),
        },
        "createdBy": (
            {
                "id": creator.id,
                "name": creator.name,
            }
            if creator is not None
            else None
        ),
        "priority": task.priority,
        "status": task.status,
        "dueDate": _date_value(task.due_date),
        "createdAt": _datetime_value(task.created_at),
        "updatedAt": _datetime_value(task.updated_at),
        "commentCount": len(task.comments),
        "canManage": can_manage_task(current_user, task),
    }


def serialize_comment(comment, current_user):
    author = comment.author

    return {
        "id": comment.id,
        "content": comment.content,
        "authorName": author.name if author is not None else "削除済みユーザー",
        "authorRole": author.role if author is not None else None,
        "createdAt": _datetime_value(comment.created_at),
        "canDelete": can_delete_comment(current_user, comment),
    }


def serialize_admin_user(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
        "isActive": user.is_active,
        "createdTaskCount": len(user.created_tasks),
        "assignedTaskCount": len(user.assigned_tasks),
        "createdAt": _datetime_value(user.created_at),
    }


def serialize_audit_log(audit_log):
    return {
        "id": audit_log.id,
        "userName": (
            audit_log.user.name
            if audit_log.user is not None
            else None
        ),
        "action": audit_log.action,
        "method": audit_log.method,
        "path": audit_log.path,
        "statusCode": audit_log.status_code,
        "ipAddress": audit_log.ip_address,
        "createdAt": _datetime_value(audit_log.created_at),
    }
