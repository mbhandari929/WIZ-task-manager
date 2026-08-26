from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from flask import current_app


DEFAULT_TIMEZONE = "Asia/Tokyo"


def utc_now():
    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


def get_application_timezone():
    timezone_name = current_app.config.get(
        "APP_TIMEZONE",
        DEFAULT_TIMEZONE,
    )

    try:
        return ZoneInfo(timezone_name)
    except (KeyError, ValueError):
        return ZoneInfo(DEFAULT_TIMEZONE)


def to_application_time(value):
    if value is None:
        return None

    if value.tzinfo is None:
        value = value.replace(
            tzinfo=timezone.utc
        )

    return value.astimezone(
        get_application_timezone()
    )


def application_today():
    return datetime.now(
        get_application_timezone()
    ).date()


def format_application_datetime(
    value,
    format_string="%Y-%m-%d %H:%M",
):
    local_value = to_application_time(value)

    if local_value is None:
        return "-"

    return local_value.strftime(format_string)
