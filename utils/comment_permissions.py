from services.user_service import ADMIN_ROLE


def can_delete_comment(user, comment):
    if user is None or comment is None:
        return False

    if user.role == ADMIN_ROLE:
        return True

    return comment.user_id == user.id
