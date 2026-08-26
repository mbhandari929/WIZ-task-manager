from datetime import timedelta

from flask import current_app
from werkzeug.security import (
    check_password_hash,
    generate_password_hash,
)
from sqlalchemy.orm import selectinload

from models import db
from models.user import User
from utils.time_utils import utc_now


MEMBER_ROLE = "Member"
ADMIN_ROLE = "Admin"

VALID_USER_ROLES = {
    MEMBER_ROLE,
    ADMIN_ROLE,
}

DUMMY_PASSWORD_HASH = generate_password_hash(
    "dummy-password-used-for-timing-protection"
)


def normalize_user_role(role):
    if not isinstance(role, str):
        return None

    normalized_role = role.strip().title()

    if normalized_role not in VALID_USER_ROLES:
        return None

    return normalized_role


def create_user(
    name,
    email,
    password,
    role=MEMBER_ROLE,
    is_active=True,
):
    normalized_role = normalize_user_role(
        role
    )

    if normalized_role is None:
        raise ValueError(
            "Invalid user role."
        )

    user = User(
        name=name.strip(),
        email=email.strip().lower(),
        password_hash=generate_password_hash(
            password
        ),
        role=normalized_role,
        is_active=bool(is_active),
        password_changed_at=utc_now(),
    )

    try:
        db.session.add(user)
        db.session.commit()
        return user
    except Exception:
        db.session.rollback()
        raise


def get_user_by_email(email):
    return User.query.filter_by(
        email=email.strip().lower()
    ).first()


def get_user_by_id(user_id):
    return db.session.get(
        User,
        user_id,
    )


def get_all_users(
    include_task_relationships=False,
    active_only=False,
):
    query = User.query

    if active_only:
        query = query.filter_by(
            is_active=True
        )

    if include_task_relationships:
        query = query.options(
            selectinload(User.created_tasks),
            selectinload(User.assigned_tasks),
        )

    return query.order_by(
        User.name.asc(),
        User.id.asc(),
    ).all()


def count_users():
    return User.query.count()


def count_users_by_role(role):
    normalized_role = normalize_user_role(
        role
    )

    if normalized_role is None:
        raise ValueError(
            "Invalid user role."
        )

    return User.query.filter_by(
        role=normalized_role
    ).count()


def count_admins():
    return count_users_by_role(
        ADMIN_ROLE
    )


def count_active_admins():
    return User.query.filter_by(
        role=ADMIN_ROLE,
        is_active=True,
    ).count()


def count_active_users():
    return User.query.filter_by(
        is_active=True
    ).count()


def update_user_role(user, role):
    normalized_role = normalize_user_role(
        role
    )

    if normalized_role is None:
        raise ValueError(
            "Invalid user role."
        )

    user.role = normalized_role

    try:
        db.session.commit()
        return user
    except Exception:
        db.session.rollback()
        raise


def update_user_status(user, is_active):
    user.is_active = bool(is_active)
    user.failed_login_attempts = 0
    user.locked_until = None
    user.session_version += 1

    try:
        db.session.commit()
        return user
    except Exception:
        db.session.rollback()
        raise


def verify_user_password(user, password):
    if user is None:
        return False

    return check_password_hash(
        user.password_hash,
        password,
    )


def update_user_password(user, password):
    user.password_hash = generate_password_hash(
        password
    )
    user.password_changed_at = utc_now()
    user.failed_login_attempts = 0
    user.locked_until = None
    user.session_version += 1

    try:
        db.session.commit()
        return user
    except Exception:
        db.session.rollback()
        raise


def _get_login_limits():
    max_attempts = int(
        current_app.config.get(
            "MAX_LOGIN_ATTEMPTS",
            5,
        )
    )
    lockout_minutes = int(
        current_app.config.get(
            "LOGIN_LOCKOUT_MINUTES",
            15,
        )
    )

    return max(1, max_attempts), max(
        1,
        lockout_minutes,
    )


def _register_failed_login(user):
    max_attempts, lockout_minutes = (
        _get_login_limits()
    )

    user.failed_login_attempts += 1

    if user.failed_login_attempts >= max_attempts:
        user.locked_until = (
            utc_now()
            + timedelta(
                minutes=lockout_minutes
            )
        )

    db.session.commit()


def _is_login_locked(user):
    if user.locked_until is None:
        return False

    if user.locked_until > utc_now():
        return True

    user.failed_login_attempts = 0
    user.locked_until = None
    db.session.commit()
    return False


def authenticate_user(email, password):
    user = get_user_by_email(email)

    if user is None:
        check_password_hash(
            DUMMY_PASSWORD_HASH,
            password,
        )
        return None

    if not user.is_active:
        check_password_hash(
            DUMMY_PASSWORD_HASH,
            password,
        )
        return None

    if _is_login_locked(user):
        check_password_hash(
            DUMMY_PASSWORD_HASH,
            password,
        )
        return None

    if not check_password_hash(
        user.password_hash,
        password,
    ):
        _register_failed_login(user)
        return None

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = utc_now()
    db.session.commit()

    return user
