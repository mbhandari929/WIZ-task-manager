import click
from flask.cli import AppGroup
from sqlalchemy.exc import IntegrityError

from services.user_service import (
    ADMIN_ROLE,
    MEMBER_ROLE,
    count_active_admins,
    create_user,
    get_user_by_email,
    normalize_user_role,
    update_user_role,
)
from utils.auth_validation import (
    validate_registration_data,
)


user_cli = AppGroup(
    "users",
    help="Manage application users.",
)


@user_cli.command("create-admin")
@click.option(
    "--name",
    prompt="Admin name",
)
@click.option(
    "--email",
    prompt="Admin email",
)
@click.password_option(
    prompt="Admin password",
    confirmation_prompt=True,
)
def create_admin_command(
    name,
    email,
    password,
):
    data, validation_error = (
        validate_registration_data(
            {
                "name": name,
                "email": email,
                "password": password,
            }
        )
    )

    if validation_error:
        raise click.ClickException(
            validation_error
        )

    if get_user_by_email(data["email"]):
        raise click.ClickException(
            "The email address is already registered."
        )

    try:
        user = create_user(
            data["name"],
            data["email"],
            data["password"],
            role=ADMIN_ROLE,
        )
    except IntegrityError as error:
        raise click.ClickException(
            "The email address is already registered."
        ) from error

    click.echo(
        f"ADMIN CREATED: {user.email}"
    )


@user_cli.command("set-role")
@click.option(
    "--email",
    required=True,
    help="Registered user email address.",
)
@click.option(
    "--role",
    required=True,
    type=click.Choice(
        [
            ADMIN_ROLE,
            MEMBER_ROLE,
        ],
        case_sensitive=False,
    ),
)
def set_user_role_command(
    email,
    role,
):
    user = get_user_by_email(email)

    if user is None:
        raise click.ClickException(
            "Registered user was not found."
        )

    normalized_role = normalize_user_role(
        role
    )

    if (
        user.role == ADMIN_ROLE
        and normalized_role == MEMBER_ROLE
        and user.is_active
        and count_active_admins() <= 1
    ):
        raise click.ClickException(
            "At least one Admin user is required."
        )

    update_user_role(
        user,
        normalized_role,
    )

    click.echo(
        (
            f"UPDATED: {user.email} "
            f"-> {user.role}"
        )
    )
