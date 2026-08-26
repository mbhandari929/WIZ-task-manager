from . import db
from utils.time_utils import utc_now


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    name = db.Column(
        db.String(100),
        nullable=False,
    )

    email = db.Column(
        db.String(120),
        nullable=False,
        unique=True,
        index=True,
    )

    password_hash = db.Column(
        db.String(255),
        nullable=False,
    )

    role = db.Column(
        db.String(20),
        nullable=False,
        default="Member",
    )

    is_active = db.Column(
        db.Boolean,
        nullable=False,
        default=True,
        index=True,
    )

    failed_login_attempts = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    locked_until = db.Column(
        db.DateTime,
        nullable=True,
    )

    last_login_at = db.Column(
        db.DateTime,
        nullable=True,
    )

    password_changed_at = db.Column(
        db.DateTime,
        nullable=True,
    )

    session_version = db.Column(
        db.Integer,
        nullable=False,
        default=0,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
    )

    assigned_tasks = db.relationship(
        "Task",
        foreign_keys="Task.assignee_id",
        back_populates="assignee_user",
    )

    created_tasks = db.relationship(
        "Task",
        foreign_keys="Task.created_by_id",
        back_populates="created_by_user",
    )

    comments = db.relationship(
        "Comment",
        foreign_keys="Comment.user_id",
        back_populates="author",
        passive_deletes=True,
    )

    audit_logs = db.relationship(
        "AuditLog",
        foreign_keys="AuditLog.user_id",
        back_populates="user",
        passive_deletes=True,
    )

    __table_args__ = (
        db.CheckConstraint(
            "role IN ('Member', 'Admin')",
            name="ck_users_role",
        ),
        db.CheckConstraint(
            "failed_login_attempts >= 0",
            name="ck_users_failed_login_attempts",
        ),
        db.CheckConstraint(
            "session_version >= 0",
            name="ck_users_session_version",
        ),
    )

    def __repr__(self):
        return f"<User {self.email}>"
