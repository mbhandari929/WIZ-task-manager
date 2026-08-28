from flask import Blueprint, request
from sqlalchemy.exc import IntegrityError

from services.audit_service import get_recent_audit_logs
from services.auth_session_service import get_current_user
from services.user_service import (
    ADMIN_ROLE,
    count_active_admins,
    count_active_users,
    count_users,
    count_users_by_role,
    create_user,
    get_all_users,
    get_user_by_email,
    get_user_by_id,
    normalize_user_role,
    update_user_password,
    update_user_role,
    update_user_status,
)
from utils.api_decorators import api_admin_required
from utils.api_serializers import (
    serialize_admin_user,
    serialize_audit_log,
)
from utils.auth_validation import (
    validate_admin_user_data,
    validate_password_reset_data,
)


api_admin_bp = Blueprint(
    "api_admin",
    __name__,
    url_prefix="/api/admin",
)


def _user_not_found():
    return {
        "message": "ユーザーが見つかりません。",
    }, 404


def _json_payload():
    payload = request.get_json(silent=True)
    return payload if isinstance(payload, dict) else {}


@api_admin_bp.get("/users")
@api_admin_required
def user_list():
    users = get_all_users(
        include_task_relationships=True
    )

    return {
        "users": [
            serialize_admin_user(user)
            for user in users
        ],
        "summary": {
            "total": count_users(),
            "active": count_active_users(),
            "admins": count_users_by_role(
                ADMIN_ROLE
            ),
            "members": count_users_by_role(
                "Member"
            ),
        },
    }, 200


@api_admin_bp.post("/users")
@api_admin_required
def create_user_account():
    data, validation_error = (
        validate_admin_user_data(
            _json_payload()
        )
    )

    if validation_error:
        return {
            "message": validation_error,
        }, 400

    if get_user_by_email(data["email"]):
        return {
            "message": (
                "このメールアドレスは既に登録されています。"
            )
        }, 400

    try:
        user = create_user(
            data["name"],
            data["email"],
            data["password"],
            role=data["role"],
        )
    except IntegrityError:
        return {
            "message": (
                "このメールアドレスは既に登録されています。"
            )
        }, 400

    return {
        "user": serialize_admin_user(user),
    }, 201


@api_admin_bp.patch(
    "/users/<int:user_id>/role"
)
@api_admin_required
def update_role(user_id):
    current_user = get_current_user()
    target_user = get_user_by_id(user_id)

    if target_user is None:
        return _user_not_found()

    requested_role = normalize_user_role(
        _json_payload().get("role", "")
    )

    if requested_role is None:
        return {
            "message": "ロールが正しくありません。",
        }, 400

    if (
        target_user.id == current_user.id
        and requested_role != ADMIN_ROLE
    ):
        return {
            "message": (
                "自分自身の管理者権限は解除できません。"
            )
        }, 400

    if (
        target_user.role == ADMIN_ROLE
        and requested_role != ADMIN_ROLE
        and target_user.is_active
        and count_active_admins() <= 1
    ):
        return {
            "message": "最低1人の管理者が必要です。",
        }, 400

    if target_user.role == requested_role:
        return {
            "user": serialize_admin_user(
                target_user
            )
        }, 200

    update_user_role(
        target_user,
        requested_role,
    )

    return {
        "user": serialize_admin_user(
            target_user
        )
    }, 200


@api_admin_bp.patch(
    "/users/<int:user_id>/status"
)
@api_admin_required
def update_status(user_id):
    current_user = get_current_user()
    target_user = get_user_by_id(user_id)

    if target_user is None:
        return _user_not_found()

    is_active = _json_payload().get(
        "isActive"
    )

    if not isinstance(is_active, bool):
        return {
            "message": "アカウント状態が正しくありません。",
        }, 400

    if (
        target_user.id == current_user.id
        and not is_active
    ):
        return {
            "message": (
                "自分自身のアカウントは無効化できません。"
            )
        }, 400

    if (
        target_user.role == ADMIN_ROLE
        and target_user.is_active
        and not is_active
        and count_active_admins() <= 1
    ):
        return {
            "message": (
                "最低1人の有効な管理者が必要です。"
            )
        }, 400

    if target_user.is_active == is_active:
        return {
            "user": serialize_admin_user(
                target_user
            )
        }, 200

    update_user_status(
        target_user,
        is_active,
    )

    return {
        "user": serialize_admin_user(
            target_user
        )
    }, 200


@api_admin_bp.post(
    "/users/<int:user_id>/reset-password"
)
@api_admin_required
def reset_password(user_id):
    target_user = get_user_by_id(user_id)

    if target_user is None:
        return _user_not_found()

    payload = _json_payload()
    data, validation_error = (
        validate_password_reset_data(
            {
                "password": payload.get(
                    "password",
                    "",
                ),
                "confirm_password": payload.get(
                    "confirmPassword",
                    "",
                ),
            }
        )
    )

    if validation_error:
        return {
            "message": validation_error,
        }, 400

    update_user_password(
        target_user,
        data["password"],
    )

    return {
        "message": "パスワードを再設定しました。",
    }, 200


@api_admin_bp.get("/audit-logs")
@api_admin_required
def audit_logs():
    return {
        "auditLogs": [
            serialize_audit_log(audit_log)
            for audit_log in get_recent_audit_logs(
                limit=200
            )
        ]
    }, 200
