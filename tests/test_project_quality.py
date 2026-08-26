from pathlib import Path

import pytest
from sqlalchemy import text

from app import (
    DEVELOPMENT_SECRET_KEY,
    create_app,
)
from extensions import db


PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_all_css_components_are_imported_once():
    style_source = (
        PROJECT_ROOT / "static" / "style.css"
    ).read_text(encoding="utf-8")
    css_directory = PROJECT_ROOT / "static" / "css"

    for css_file in css_directory.glob("*.css"):
        expected_import = (
            f'@import url("./css/{css_file.name}");'
        )
        assert style_source.count(expected_import) == 1


def test_all_jinja_templates_compile(app):
    template_root = PROJECT_ROOT / "templates"

    for template_file in template_root.rglob("*.html"):
        template_name = template_file.relative_to(
            template_root
        ).as_posix()
        app.jinja_env.get_template(template_name)


def test_windows_timezone_fallback_is_declared():
    requirements = (
        PROJECT_ROOT / "requirements.txt"
    ).read_text(encoding="utf-8").splitlines()

    assert "tzdata==2026.3" in requirements


def test_sqlite_foreign_keys_are_enabled(app):
    with app.app_context():
        foreign_keys_enabled = db.session.execute(
            text("PRAGMA foreign_keys")
        ).scalar_one()

    assert foreign_keys_enabled == 1


def test_production_rejects_default_secret_key():
    with pytest.raises(
        RuntimeError,
        match="secure SECRET_KEY",
    ):
        create_app(
            {
                "APP_ENV": "production",
                "SECRET_KEY": DEVELOPMENT_SECRET_KEY,
            }
        )


def test_production_disables_debug_by_default():
    production_app = create_app(
        {
            "APP_ENV": "production",
            "SECRET_KEY": "production-test-secret-key",
            "SESSION_COOKIE_SECURE": True,
        }
    )

    assert production_app.config["DEBUG"] is False


def test_production_rejects_example_secret_key():
    with pytest.raises(
        RuntimeError,
        match="secure SECRET_KEY",
    ):
        create_app(
            {
                "APP_ENV": "production",
                "SECRET_KEY": "replace-with-a-long-random-secret",
                "SESSION_COOKIE_SECURE": True,
            }
        )


def test_production_forces_debug_off():
    production_app = create_app(
        {
            "APP_ENV": "production",
            "SECRET_KEY": "production-test-secret-key",
            "SESSION_COOKIE_SECURE": True,
            "DEBUG": True,
        }
    )

    assert production_app.config["DEBUG"] is False


def test_production_scripts_load_environment_and_require_database_url():
    run_script = (
        PROJECT_ROOT / "scripts" / "run_production.ps1"
    ).read_text(encoding="utf-8")
    backup_script = (
        PROJECT_ROOT / "scripts" / "backup_database.ps1"
    ).read_text(encoding="utf-8")

    for script_source in (run_script, backup_script):
        assert "production-env.ps1" in script_source
        assert "$env:DATABASE_URL" in script_source
        assert '$env:FLASK_DEBUG = "0"' in script_source
