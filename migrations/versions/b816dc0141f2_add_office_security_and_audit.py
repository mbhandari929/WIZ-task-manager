"""Add office security and audit

Revision ID: b816dc0141f2
Revises: 29726c7793df
Create Date: 2026-08-26 10:30:00

"""
from alembic import op
import sqlalchemy as sa


revision = "b816dc0141f2"
down_revision = "29726c7793df"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table(
        "users",
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "is_active",
                sa.Boolean(),
                nullable=False,
                server_default=sa.true(),
            )
        )
        batch_op.add_column(
            sa.Column(
                "failed_login_attempts",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )
        batch_op.add_column(
            sa.Column(
                "locked_until",
                sa.DateTime(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "last_login_at",
                sa.DateTime(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "password_changed_at",
                sa.DateTime(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "session_version",
                sa.Integer(),
                nullable=False,
                server_default="0",
            )
        )
        batch_op.create_index(
            batch_op.f("ix_users_is_active"),
            ["is_active"],
            unique=False,
        )
        batch_op.create_check_constraint(
            "ck_users_role",
            "role IN ('Member', 'Admin')",
        )
        batch_op.create_check_constraint(
            "ck_users_failed_login_attempts",
            "failed_login_attempts >= 0",
        )
        batch_op.create_check_constraint(
            "ck_users_session_version",
            "session_version >= 0",
        )

    op.create_table(
        "audit_logs",
        sa.Column(
            "id",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "user_id",
            sa.Integer(),
            nullable=True,
        ),
        sa.Column(
            "action",
            sa.String(length=100),
            nullable=False,
        ),
        sa.Column(
            "method",
            sa.String(length=10),
            nullable=False,
        ),
        sa.Column(
            "path",
            sa.String(length=500),
            nullable=False,
        ),
        sa.Column(
            "status_code",
            sa.Integer(),
            nullable=False,
        ),
        sa.Column(
            "ip_address",
            sa.String(length=45),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text(
                "(CURRENT_TIMESTAMP)"
            ),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["user_id"],
            ["users.id"],
            name="fk_audit_logs_user_id_users",
            ondelete="SET NULL",
        ),
        sa.PrimaryKeyConstraint("id"),
    )

    with op.batch_alter_table(
        "audit_logs",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_audit_logs_action"),
            ["action"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_audit_logs_created_at"),
            ["created_at"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_audit_logs_user_id"),
            ["user_id"],
            unique=False,
        )


def downgrade():
    with op.batch_alter_table(
        "audit_logs",
        schema=None,
    ) as batch_op:
        batch_op.drop_index(
            batch_op.f("ix_audit_logs_user_id")
        )
        batch_op.drop_index(
            batch_op.f("ix_audit_logs_created_at")
        )
        batch_op.drop_index(
            batch_op.f("ix_audit_logs_action")
        )

    op.drop_table("audit_logs")

    with op.batch_alter_table(
        "users",
        schema=None,
    ) as batch_op:
        batch_op.drop_constraint(
            "ck_users_session_version",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_users_failed_login_attempts",
            type_="check",
        )
        batch_op.drop_constraint(
            "ck_users_role",
            type_="check",
        )
        batch_op.drop_index(
            batch_op.f("ix_users_is_active")
        )
        batch_op.drop_column("session_version")
        batch_op.drop_column("password_changed_at")
        batch_op.drop_column("last_login_at")
        batch_op.drop_column("locked_until")
        batch_op.drop_column(
            "failed_login_attempts"
        )
        batch_op.drop_column("is_active")
