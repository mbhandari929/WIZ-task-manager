import re

from services.user_service import create_user


CSRF_PATTERN = re.compile(
    r'name="csrf_token"\s+value="([^"]+)"'
)


def extract_csrf_token(response):
    html = response.get_data(as_text=True)
    match = CSRF_PATTERN.search(html)

    if match is None:
        raise AssertionError(
            "CSRF token was not found."
        )

    return match.group(1)


def login_as(client, user_id):
    from models import db
    from models.user import User

    with client.application.app_context():
        user = db.session.get(User, user_id)
        session_version = user.session_version

    with client.session_transaction() as session:
        session["user_id"] = user_id
        session["session_version"] = (
            session_version
        )
        session["_permanent"] = True


def create_test_user(
    app,
    name,
    email,
    password="TestPass123!",
    role="Member",
):
    with app.app_context():
        user = create_user(
            name,
            email,
            password,
            role=role,
        )

        return user.id
