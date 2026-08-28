from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    url_for,
)
from sqlalchemy.exc import IntegrityError

from services.auth_session_service import (
    end_user_session,
    get_current_user,
    start_user_session,
)
from services.user_service import (
    ADMIN_ROLE,
    authenticate_user,
    count_users,
    create_user,
    get_user_by_email,
    update_user_password,
    verify_user_password,
)
from utils.auth_validation import (
    validate_login_data,
    validate_password_change_data,
    validate_registration_data,
)


auth_bp = Blueprint(
    "auth",
    __name__,
    url_prefix="/auth",
)


def _user_response(user):
    return {
        "id": user.id,
        "name": user.name,
        "email": user.email,
        "role": user.role,
    }


def _request_data():
    if request.is_json:
        return request.get_json(silent=True)

    return request.form.to_dict()


def _validation_error_response(
    template_name,
    message,
    form_values,
):
    if request.is_json:
        return {"message": message}, 400

    return render_template(
        template_name,
        error_message=message,
        form_values=form_values,
    ), 400


@auth_bp.app_context_processor
def inject_current_user():
    return {"current_user": get_current_user()}


@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    if current_app.config["APP_ENV"] == "production":
        message = (
            "本番環境の初期管理者は管理コマンドで作成してください。"
        )

        if request.is_json:
            return {"message": message}, 403

        flash(message, "info")
        return redirect(url_for("auth.login"))

    if count_users() > 0:
        if request.is_json:
            return {
                "message": (
                    "アカウントは管理者が作成します。"
                )
            }, 403

        flash(
            "アカウントの作成は管理者に依頼してください。",
            "info",
        )
        return redirect(url_for("auth.login"))

    if request.method == "GET":
        return render_template("auth/register.html")

    form_values = _request_data()
    data, validation_error = validate_registration_data(
        form_values
    )

    if validation_error:
        return _validation_error_response(
            "auth/register.html",
            validation_error,
            form_values,
        )

    if get_user_by_email(data["email"]):
        return _validation_error_response(
            "auth/register.html",
            "このメールアドレスは既に登録されています。",
            form_values,
        )

    try:
        user = create_user(
            data["name"],
            data["email"],
            data["password"],
            role=ADMIN_ROLE,
        )
    except IntegrityError:
        return _validation_error_response(
            "auth/register.html",
            "このメールアドレスは既に登録されています。",
            form_values,
        )

    start_user_session(user)

    if request.is_json:
        return _user_response(user), 201

    return redirect(url_for("tasks.task_list"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        if get_current_user() is not None:
            return redirect(url_for("tasks.task_list"))

        return render_template("auth/login.html")

    form_values = _request_data()
    data, validation_error = validate_login_data(
        form_values
    )

    if validation_error:
        return _validation_error_response(
            "auth/login.html",
            validation_error,
            form_values,
        )

    user = authenticate_user(
        data["email"],
        data["password"],
    )

    if user is None:
        return _validation_error_response(
            "auth/login.html",
            (
                "メールアドレス、パスワード、または"
                "アカウントの状態を確認してください。"
            ),
            form_values,
        )

    start_user_session(user)

    if request.is_json:
        return _user_response(user), 200

    return redirect(url_for("tasks.task_list"))


@auth_bp.post("/logout")
def logout():
    web_request = request.form.get("_web") == "1"
    end_user_session()

    if web_request:
        return redirect(url_for("auth.login"))

    return {"message": "ログアウトしました。"}, 200


@auth_bp.get("/me")
def current_user():
    user = get_current_user()

    if user is None:
        return {"message": "ログインが必要です。"}, 401

    return _user_response(user), 200


@auth_bp.route(
    "/change-password",
    methods=["GET", "POST"],
)
def change_password():
    user = get_current_user()

    if user is None:
        if request.is_json:
            return {"message": "ログインが必要です。"}, 401

        return redirect(url_for("auth.login"))

    if request.method == "GET":
        return render_template(
            "auth/change_password.html"
        )

    request_data = _request_data()

    if request.is_json and isinstance(request_data, dict):
        request_data = {
            "current_password": request_data.get(
                "currentPassword",
                "",
            ),
            "new_password": request_data.get(
                "newPassword",
                "",
            ),
            "confirm_password": request_data.get(
                "confirmPassword",
                "",
            ),
        }

    data, validation_error = (
        validate_password_change_data(request_data)
    )

    if validation_error:
        if request.is_json:
            return {"message": validation_error}, 400

        return render_template(
            "auth/change_password.html",
            error_message=validation_error,
        ), 400

    if not verify_user_password(
        user,
        data["current_password"],
    ):
        message = "現在のパスワードが正しくありません。"

        if request.is_json:
            return {"message": message}, 400

        return render_template(
            "auth/change_password.html",
            error_message=message,
        ), 400

    update_user_password(
        user,
        data["new_password"],
    )
    start_user_session(user)

    if request.is_json:
        return {"message": "パスワードを変更しました。"}, 200

    flash(
        "パスワードを変更しました。",
        "success",
    )

    return redirect(
        url_for("tasks.task_list")
    )
