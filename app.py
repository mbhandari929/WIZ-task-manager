import os
from datetime import timedelta
from logging.handlers import RotatingFileHandler
import logging

from flask import Flask, g, request

from commands.user_commands import user_cli
from commands.backup_commands import backup_cli
from extensions import csrf, db, migrate
from models.comment import Comment
from models.audit_log import AuditLog
from models.task import Task
from models.user import User
from routes.admin_routes import admin_bp
from routes.api_admin_routes import api_admin_bp
from routes.api_system_routes import api_system_bp
from routes.api_task_routes import api_task_bp
from routes.api_user_routes import api_user_bp
from routes.auth_routes import auth_bp
from routes.comment_routes import comment_bp
from routes.task_routes import task_bp
from services.audit_service import record_request_audit
from services.auth_session_service import get_current_user
from utils.comment_permissions import can_delete_comment
from utils.navigation import get_active_section
from utils.task_permissions import can_manage_task
from utils.time_utils import (
    DEFAULT_TIMEZONE,
    format_application_datetime,
)


PROTECTED_METHODS = {
    "POST",
    "PUT",
    "PATCH",
    "DELETE",
}

DEVELOPMENT_SECRET_KEY = (
    "development-secret-key-change-before-production"
)
EXAMPLE_PRODUCTION_SECRET_KEY = (
    "replace-with-a-long-random-secret"
)
INSECURE_PRODUCTION_SECRET_KEYS = {
    DEVELOPMENT_SECRET_KEY,
    EXAMPLE_PRODUCTION_SECRET_KEY,
}

JSON_CSRF_EXEMPT_ENDPOINTS = {
    "auth.login",
    "auth.register",
}


def _environment_flag(name, default="0"):
    return os.environ.get(
        name,
        default,
    ).strip() == "1"


def _configure_file_logging(app):
    if app.testing:
        return

    os.makedirs(app.instance_path, exist_ok=True)
    log_path = os.path.join(
        app.instance_path,
        "application.log",
    )
    handler = RotatingFileHandler(
        log_path,
        maxBytes=1_000_000,
        backupCount=5,
        encoding="utf-8",
    )
    handler.setFormatter(
        logging.Formatter(
            "%(asctime)s %(levelname)s "
            "%(name)s %(message)s"
        )
    )
    handler.setLevel(logging.INFO)
    app.logger.addHandler(handler)
    app.logger.setLevel(logging.INFO)


def create_app(test_config=None):
    app = Flask(__name__)

    app.config.update(
        SQLALCHEMY_DATABASE_URI=os.environ.get(
            "DATABASE_URL",
            "sqlite:///tasks.db",
        ),
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY=os.environ.get(
            "SECRET_KEY",
            DEVELOPMENT_SECRET_KEY,
        ),
        APP_ENV=os.environ.get(
            "APP_ENV",
            "development",
        ).strip().lower(),
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
        SESSION_COOKIE_SECURE=(
            _environment_flag(
                "SESSION_COOKIE_SECURE"
            )
        ),
        SESSION_COOKIE_NAME="wiz_task_session",
        PERMANENT_SESSION_LIFETIME=timedelta(
            hours=8
        ),
        APP_TIMEZONE=os.environ.get(
            "APP_TIMEZONE",
            DEFAULT_TIMEZONE,
        ),
        MAX_LOGIN_ATTEMPTS=int(
            os.environ.get(
                "MAX_LOGIN_ATTEMPTS",
                "5",
            )
        ),
        LOGIN_LOCKOUT_MINUTES=int(
            os.environ.get(
                "LOGIN_LOCKOUT_MINUTES",
                "15",
            )
        ),
        MAX_CONTENT_LENGTH=1_000_000,
        WTF_CSRF_CHECK_DEFAULT=False,
    )

    if test_config:
        app.config.update(test_config)

    if not test_config or "DEBUG" not in test_config:
        debug_environment_value = os.environ.get(
            "FLASK_DEBUG"
        )

        if debug_environment_value is None:
            app.config["DEBUG"] = (
                app.config["APP_ENV"]
                != "production"
            )
        else:
            app.config["DEBUG"] = (
                debug_environment_value == "1"
            )

    if app.config["APP_ENV"] == "production":
        app.config["DEBUG"] = False

    if (
        app.config["APP_ENV"] == "production"
        and app.config["SECRET_KEY"]
        in INSECURE_PRODUCTION_SECRET_KEYS
    ):
        raise RuntimeError(
            "A secure SECRET_KEY must be set in production."
        )

    if (
        app.config["APP_ENV"] == "production"
        and not app.config["SESSION_COOKIE_SECURE"]
    ):
        raise RuntimeError(
            "SESSION_COOKIE_SECURE must be enabled "
            "in production."
        )

    allowed_hosts = os.environ.get(
        "ALLOWED_HOSTS",
        "",
    ).strip()

    if allowed_hosts:
        app.config["TRUSTED_HOSTS"] = [
            host.strip()
            for host in allowed_hosts.split(",")
            if host.strip()
        ]

    db.init_app(app)
    csrf.init_app(app)

    migrate.init_app(
        app,
        db,
        render_as_batch=True,
    )

    app.register_blueprint(auth_bp)
    app.register_blueprint(comment_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(api_admin_bp)
    app.register_blueprint(api_system_bp)
    app.register_blueprint(api_task_bp)
    app.register_blueprint(api_user_bp)
    app.register_blueprint(task_bp)

    app.cli.add_command(user_cli)
    app.cli.add_command(backup_cli)

    _configure_file_logging(app)

    @app.before_request
    def protect_web_forms():
        if request.method not in PROTECTED_METHODS:
            return None

        if (
            request.is_json
            and request.endpoint
            in JSON_CSRF_EXEMPT_ENDPOINTS
        ):
            return None

        csrf.protect(
            apply_exemptions=True
        )

        return None

    @app.before_request
    def capture_audit_actor():
        user = get_current_user()
        g.audit_actor_id = (
            user.id
            if user is not None
            else None
        )

    @app.after_request
    def apply_security_and_audit(response):
        response.headers.setdefault(
            "X-Content-Type-Options",
            "nosniff",
        )
        response.headers.setdefault(
            "X-Frame-Options",
            "SAMEORIGIN",
        )
        response.headers.setdefault(
            "Referrer-Policy",
            "strict-origin-when-cross-origin",
        )
        response.headers.setdefault(
            "Content-Security-Policy",
            (
                "default-src 'self'; "
                "img-src 'self' data:; "
                "style-src 'self'; "
                "script-src 'self'; "
                "form-action 'self'; "
                "frame-ancestors 'self'"
            ),
        )

        if request.method in PROTECTED_METHODS:
            user = get_current_user()
            user_id = getattr(
                g,
                "audit_actor_id",
                None,
            )

            if user_id is None and user is not None:
                user_id = user.id

            record_request_audit(
                endpoint=request.endpoint,
                method=request.method,
                path=request.path,
                status_code=response.status_code,
                user_id=user_id,
                ip_address=request.remote_addr,
            )

        return response

    @app.context_processor
    def inject_application_context():
        return {
            "active_section": get_active_section(
                request.args
            ),
            "can_manage_task": can_manage_task,
            "can_delete_comment": can_delete_comment,
        }

    app.jinja_env.filters[
        "format_app_datetime"
    ] = format_application_datetime

    return app


app = create_app()


if __name__ == "__main__":
    app.run(debug=app.config["DEBUG"])
