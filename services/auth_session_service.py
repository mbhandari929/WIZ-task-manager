from flask import session

from models import db
from models.user import User


def start_user_session(user):
    session.clear()
    session.permanent = True
    session["user_id"] = user.id
    session["session_version"] = (
        user.session_version
    )


def get_current_user():
    user_id = session.get("user_id")

    if user_id is None:
        return None

    user = db.session.get(User, user_id)

    if user is None:
        session.clear()

    elif (
        not user.is_active
        or session.get("session_version")
        != user.session_version
    ):
        session.clear()
        return None

    return user


def end_user_session():
    session.clear()
