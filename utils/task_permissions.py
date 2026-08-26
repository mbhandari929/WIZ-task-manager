from services.user_service import ADMIN_ROLE


def can_manage_task(user, task):
    if user is None or task is None:
        return False

    if user.role == ADMIN_ROLE:
        return True

    return task.created_by_id == user.id
