from sqlalchemy.orm import selectinload

from models import db
from models.audit_log import AuditLog


AUDITED_ENDPOINTS = {
    "api_admin.create_user_account": "USER_CREATE",
    "api_admin.reset_password": "USER_PASSWORD_RESET",
    "api_admin.update_role": "USER_ROLE_UPDATE",
    "api_admin.update_status": "USER_STATUS_UPDATE",
    "api_tasks.add_task_comment": "COMMENT_CREATE",
    "api_tasks.create_task": "TASK_CREATE",
    "api_tasks.delete_task_comment": "COMMENT_DELETE",
    "api_tasks.delete_task_route": "TASK_DELETE",
    "api_tasks.update_task": "TASK_UPDATE",
    "admin.create_user_account": "USER_CREATE",
    "admin.reset_password": "USER_PASSWORD_RESET",
    "admin.update_role": "USER_ROLE_UPDATE",
    "admin.update_status": "USER_STATUS_UPDATE",
    "auth.change_password": "PASSWORD_CHANGE",
    "auth.login": "LOGIN",
    "auth.logout": "LOGOUT",
    "auth.register": "INITIAL_ADMIN_REGISTER",
    "comments.add_comment": "COMMENT_CREATE",
    "comments.remove_comment": "COMMENT_DELETE",
    "tasks.create_task": "TASK_CREATE",
    "tasks.delete_task": "TASK_DELETE",
    "tasks.edit_task": "TASK_UPDATE",
}


def record_request_audit(
    endpoint,
    method,
    path,
    status_code,
    user_id=None,
    ip_address=None,
):
    action = AUDITED_ENDPOINTS.get(endpoint)

    if action is None:
        return None

    audit_log = AuditLog(
        user_id=user_id,
        action=action,
        method=method,
        path=path[:500],
        status_code=status_code,
        ip_address=(
            ip_address[:45]
            if ip_address
            else None
        ),
    )

    try:
        db.session.add(audit_log)
        db.session.commit()
        return audit_log
    except Exception:
        db.session.rollback()
        return None


def get_recent_audit_logs(limit=100):
    return (
        AuditLog.query
        .options(selectinload(AuditLog.user))
        .order_by(
            AuditLog.created_at.desc(),
            AuditLog.id.desc(),
        )
        .limit(limit)
        .all()
    )
