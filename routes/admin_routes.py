from flask import (
    Blueprint,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy.exc import IntegrityError

from services.auth_session_service import (
    get_current_user,
)
from services.audit_service import (
    get_recent_audit_logs,
)
from services.user_service import (
    ADMIN_ROLE,
    MEMBER_ROLE,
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
from utils.admin_decorators import (
    admin_required,
)
from utils.auth_validation import (
    validate_admin_user_data,
    validate_password_reset_data,
)


admin_bp = Blueprint(
    "admin",
    __name__,
    url_prefix="/admin",
)


@admin_bp.get("/audit-logs")
@admin_required
def audit_logs():
    return render_template(
        "admin/audit_logs.html",
        audit_logs=get_recent_audit_logs(
            limit=200
        ),
        active_section="audit-logs",
    )


@admin_bp.get("/users")
@admin_required
def user_list():
    return render_template(
        "admin/users.html",
        users=get_all_users(
            include_task_relationships=True
        ),
        total_user_count=count_users(),
        active_user_count=count_active_users(),
        admin_count=count_users_by_role(
            ADMIN_ROLE
        ),
        member_count=count_users_by_role(
            MEMBER_ROLE
        ),
        active_section="users",
    )


@admin_bp.post("/users")
@admin_required
def create_user_account():
    data, validation_error = (
        validate_admin_user_data(
            request.form.to_dict()
        )
    )

    if validation_error:
        flash(validation_error, "error")
        return redirect(
            url_for("admin.user_list")
        )

    if get_user_by_email(data["email"]):
        flash(
            "このメールアドレスは既に登録されています。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    try:
        create_user(
            data["name"],
            data["email"],
            data["password"],
            role=data["role"],
        )
    except IntegrityError:
        flash(
            "このメールアドレスは既に登録されています。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    flash(
        f"{data['name']} のアカウントを作成しました。",
        "success",
    )
    return redirect(
        url_for("admin.user_list")
    )


@admin_bp.post(
    "/users/<int:user_id>/role"
)
@admin_required
def update_role(user_id):
    current_user = get_current_user()
    target_user = get_user_by_id(
        user_id
    )

    if target_user is None:
        return (
            "ユーザーが見つかりません。",
            404,
        )

    requested_role = normalize_user_role(
        request.form.get("role", "")
    )

    if requested_role is None:
        flash(
            "ロールが正しくありません。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    if (
        target_user.id == current_user.id
        and requested_role != ADMIN_ROLE
    ):
        flash(
            "自分自身の管理者権限は解除できません。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    if (
        target_user.role == ADMIN_ROLE
        and requested_role == MEMBER_ROLE
        and target_user.is_active
        and count_active_admins() <= 1
    ):
        flash(
            "最低1人の管理者が必要です。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    if target_user.role == requested_role:
        flash(
            "ロールは変更されていません。",
            "info",
        )
        return redirect(
            url_for("admin.user_list")
        )

    update_user_role(
        target_user,
        requested_role,
    )

    flash(
        (
            f"{target_user.name} のロールを "
            f"{requested_role} に変更しました。"
        ),
        "success",
    )

    return redirect(
        url_for("admin.user_list")
    )


@admin_bp.post(
    "/users/<int:user_id>/status"
)
@admin_required
def update_status(user_id):
    current_user = get_current_user()
    target_user = get_user_by_id(user_id)

    if target_user is None:
        return (
            "ユーザーが見つかりません。",
            404,
        )

    requested_status = request.form.get(
        "is_active",
        "",
    )

    if requested_status not in {"0", "1"}:
        flash(
            "アカウント状態が正しくありません。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    should_activate = requested_status == "1"

    if (
        target_user.id == current_user.id
        and not should_activate
    ):
        flash(
            "自分自身のアカウントは無効化できません。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    if (
        target_user.role == ADMIN_ROLE
        and target_user.is_active
        and not should_activate
        and count_active_admins() <= 1
    ):
        flash(
            "最低1人の有効な管理者が必要です。",
            "error",
        )
        return redirect(
            url_for("admin.user_list")
        )

    if target_user.is_active == should_activate:
        flash(
            "アカウント状態は変更されていません。",
            "info",
        )
        return redirect(
            url_for("admin.user_list")
        )

    update_user_status(
        target_user,
        should_activate,
    )

    status_label = (
        "有効化"
        if should_activate
        else "無効化"
    )
    flash(
        f"{target_user.name} を{status_label}しました。",
        "success",
    )
    return redirect(
        url_for("admin.user_list")
    )


@admin_bp.route(
    "/users/<int:user_id>/reset-password",
    methods=["GET", "POST"],
)
@admin_required
def reset_password(user_id):
    target_user = get_user_by_id(user_id)

    if target_user is None:
        return (
            "ユーザーが見つかりません。",
            404,
        )

    if request.method == "GET":
        return render_template(
            "admin/reset_password.html",
            target_user=target_user,
            active_section="users",
        )

    data, validation_error = (
        validate_password_reset_data(
            request.form.to_dict()
        )
    )

    if validation_error:
        return render_template(
            "admin/reset_password.html",
            target_user=target_user,
            error_message=validation_error,
            active_section="users",
        ), 400

    update_user_password(
        target_user,
        data["password"],
    )

    flash(
        f"{target_user.name} のパスワードを再設定しました。",
        "success",
    )
    return redirect(
        url_for("admin.user_list")
    )
