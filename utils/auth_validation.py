import re


EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
MIN_PASSWORD_LENGTH = 10
MAX_PASSWORD_LENGTH = 128


def _get_clean_text(data, key):
    value = data.get(key)
    return value.strip() if isinstance(value, str) else ""


def _get_password(data):
    value = data.get("password")
    return value if isinstance(value, str) else ""


def validate_password_strength(password):
    if (
        len(password) < MIN_PASSWORD_LENGTH
        or len(password) > MAX_PASSWORD_LENGTH
    ):
        return "パスワードは10文字以上128文字以内で入力してください。"

    if not re.search(r"[a-z]", password):
        return "パスワードには英小文字を含めてください。"

    if not re.search(r"[A-Z]", password):
        return "パスワードには英大文字を含めてください。"

    if not re.search(r"[0-9]", password):
        return "パスワードには数字を含めてください。"

    return None


def validate_registration_data(data):
    if not isinstance(data, dict):
        return None, "入力データが正しくありません。"

    name = _get_clean_text(data, "name")
    email = _get_clean_text(data, "email").lower()
    password = _get_password(data)

    if not name or not email or not password.strip():
        return None, "名前、メールアドレス、パスワードは必須です。"

    if len(name) > 100:
        return None, "名前は100文字以内で入力してください。"

    if len(email) > 120 or not EMAIL_PATTERN.fullmatch(email):
        return None, "メールアドレスが正しくありません。"

    password_error = validate_password_strength(
        password
    )

    if password_error:
        return None, password_error

    return {
        "name": name,
        "email": email,
        "password": password,
    }, None


def validate_login_data(data):
    if not isinstance(data, dict):
        return None, "入力データが正しくありません。"

    email = _get_clean_text(data, "email").lower()
    password = _get_password(data)

    if not email or not password:
        return None, "メールアドレスとパスワードは必須です。"

    if len(email) > 120 or not EMAIL_PATTERN.fullmatch(email):
        return None, "メールアドレスが正しくありません。"

    if len(password) > MAX_PASSWORD_LENGTH:
        return None, "メールアドレスまたはパスワードが正しくありません。"

    return {
        "email": email,
        "password": password,
    }, None


def validate_password_change_data(data):
    if not isinstance(data, dict):
        return None, "入力データが正しくありません。"

    current_password = data.get(
        "current_password",
        "",
    )
    new_password = data.get(
        "new_password",
        "",
    )
    confirm_password = data.get(
        "confirm_password",
        "",
    )

    if not all(
        isinstance(value, str)
        for value in (
            current_password,
            new_password,
            confirm_password,
        )
    ):
        return None, "入力データが正しくありません。"

    if (
        not current_password
        or not new_password
        or not confirm_password
    ):
        return None, "すべてのパスワード項目を入力してください。"

    password_error = validate_password_strength(
        new_password
    )

    if password_error:
        return None, password_error

    if new_password != confirm_password:
        return None, "新しいパスワードが一致しません。"

    if current_password == new_password:
        return None, "現在と異なるパスワードを設定してください。"

    return {
        "current_password": current_password,
        "new_password": new_password,
    }, None


def validate_admin_user_data(data):
    validated_data, error = (
        validate_registration_data(data)
    )

    if error:
        return None, error

    role = _get_clean_text(
        data,
        "role",
    ).title()

    if role not in {"Admin", "Member"}:
        return None, "ロールが正しくありません。"

    validated_data["role"] = role
    return validated_data, None


def validate_password_reset_data(data):
    if not isinstance(data, dict):
        return None, "入力データが正しくありません。"

    password = data.get("password", "")
    confirm_password = data.get(
        "confirm_password",
        "",
    )

    if not isinstance(password, str) or not isinstance(
        confirm_password,
        str,
    ):
        return None, "入力データが正しくありません。"

    password_error = validate_password_strength(
        password
    )

    if password_error:
        return None, password_error

    if password != confirm_password:
        return None, "新しいパスワードが一致しません。"

    return {"password": password}, None
