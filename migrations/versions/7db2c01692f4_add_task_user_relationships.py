"""Add task user relationships

Revision ID: 7db2c01692f4
Revises: 711db80df41f
Create Date: 2026-08-25 01:44:17.840229

"""
from alembic import op
import sqlalchemy as sa


revision = "7db2c01692f4"
down_revision = "711db80df41f"
branch_labels = None
depends_on = None


ASSIGNEE_FOREIGN_KEY = "fk_tasks_assignee_id_users"
CREATOR_FOREIGN_KEY = "fk_tasks_created_by_id_users"


def upgrade():
    with op.batch_alter_table(
        "tasks",
        schema=None,
    ) as batch_op:
        batch_op.add_column(
            sa.Column(
                "assignee_id",
                sa.Integer(),
                nullable=True,
            )
        )
        batch_op.add_column(
            sa.Column(
                "created_by_id",
                sa.Integer(),
                nullable=True,
            )
        )

    connection = op.get_bind()

    connection.execute(
        sa.text(
            """
            UPDATE tasks
            SET assignee_id = (
                SELECT users.id
                FROM users
                WHERE lower(trim(users.name))
                    = lower(trim(tasks.assignee))
                LIMIT 1
            )
            WHERE assignee_id IS NULL
            """
        )
    )

    user_ids = connection.execute(
        sa.text(
            "SELECT id FROM users ORDER BY id"
        )
    ).scalars().all()

    if len(user_ids) == 1:
        connection.execute(
            sa.text(
                """
                UPDATE tasks
                SET created_by_id = :user_id
                WHERE created_by_id IS NULL
                """
            ),
            {"user_id": user_ids[0]},
        )

    with op.batch_alter_table(
        "tasks",
        schema=None,
    ) as batch_op:
        batch_op.create_index(
            batch_op.f("ix_tasks_assignee_id"),
            ["assignee_id"],
            unique=False,
        )
        batch_op.create_index(
            batch_op.f("ix_tasks_created_by_id"),
            ["created_by_id"],
            unique=False,
        )
        batch_op.create_foreign_key(
            CREATOR_FOREIGN_KEY,
            "users",
            ["created_by_id"],
            ["id"],
            ondelete="SET NULL",
        )
        batch_op.create_foreign_key(
            ASSIGNEE_FOREIGN_KEY,
            "users",
            ["assignee_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade():
    with op.batch_alter_table(
        "tasks",
        schema=None,
    ) as batch_op:
        batch_op.drop_constraint(
            CREATOR_FOREIGN_KEY,
            type_="foreignkey",
        )
        batch_op.drop_constraint(
            ASSIGNEE_FOREIGN_KEY,
            type_="foreignkey",
        )
        batch_op.drop_index(
            batch_op.f(
                "ix_tasks_created_by_id"
            )
        )
        batch_op.drop_index(
            batch_op.f(
                "ix_tasks_assignee_id"
            )
        )
        batch_op.drop_column("created_by_id")
        batch_op.drop_column("assignee_id")
