import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import click
from flask import current_app
from flask.cli import AppGroup

from models import db


backup_cli = AppGroup(
    "backup",
    help="Create and verify database backups.",
)


def _sqlite_database_path():
    database_url = db.engine.url

    if database_url.get_backend_name() != "sqlite":
        raise click.ClickException(
            "This command supports SQLite only. "
            "Use the database vendor backup tool."
        )

    database_name = database_url.database

    if not database_name or database_name == ":memory:":
        raise click.ClickException(
            "A file-based SQLite database is required."
        )

    return Path(database_name).resolve()


def verify_sqlite_backup(backup_path):
    connection = sqlite3.connect(
        str(backup_path)
    )

    try:
        integrity_result = connection.execute(
            "PRAGMA integrity_check"
        ).fetchone()[0]
        tables = {
            row[0]
            for row in connection.execute(
                (
                    "SELECT name FROM sqlite_master "
                    "WHERE type='table'"
                )
            ).fetchall()
        }
    finally:
        connection.close()

    required_tables = {
        "users",
        "tasks",
        "comments",
        "audit_logs",
        "alembic_version",
    }

    if integrity_result != "ok":
        raise click.ClickException(
            f"Backup integrity check failed: {integrity_result}"
        )

    missing_tables = required_tables - tables

    if missing_tables:
        raise click.ClickException(
            "Backup is missing tables: "
            + ", ".join(sorted(missing_tables))
        )

    return True


@backup_cli.command("create")
@click.option(
    "--destination",
    type=click.Path(
        path_type=Path,
        dir_okay=False,
    ),
)
@click.option(
    "--retain-days",
    type=click.IntRange(min=1, max=3650),
    default=30,
    show_default=True,
)
def create_backup_command(
    destination,
    retain_days,
):
    source_path = _sqlite_database_path()

    if destination is None:
        backup_directory = (
            Path(current_app.instance_path)
            / "backups"
        )
        timestamp = datetime.now(
            timezone.utc
        ).strftime("%Y%m%d_%H%M%S")
        destination = (
            backup_directory
            / f"tasks_{timestamp}.db"
        )
    else:
        destination = destination.resolve()

    destination.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    source_connection = sqlite3.connect(
        str(source_path)
    )
    destination_connection = sqlite3.connect(
        str(destination)
    )

    try:
        source_connection.backup(
            destination_connection
        )
    finally:
        destination_connection.close()
        source_connection.close()

    verify_sqlite_backup(destination)

    cutoff = datetime.now(
        timezone.utc
    ) - timedelta(days=retain_days)

    for backup_file in destination.parent.glob(
        "tasks_*.db"
    ):
        modified_at = datetime.fromtimestamp(
            backup_file.stat().st_mtime,
            timezone.utc,
        )

        if (
            backup_file != destination
            and modified_at < cutoff
        ):
            backup_file.unlink()

    click.echo(f"BACKUP CREATED: {destination}")
    click.echo("BACKUP VERIFY: PASS")


@backup_cli.command("verify")
@click.argument(
    "backup_path",
    type=click.Path(
        exists=True,
        path_type=Path,
        dir_okay=False,
    ),
)
def verify_backup_command(backup_path):
    verify_sqlite_backup(
        backup_path.resolve()
    )
    click.echo("BACKUP VERIFY: PASS")
