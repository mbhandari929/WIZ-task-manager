from . import db


class Task(db.Model):
    __tablename__ = "tasks"

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    title = db.Column(
        db.String(200),
        nullable=False,
    )

    description = db.Column(
        db.Text,
        nullable=True,
    )

    assignee = db.Column(
        db.String(100),
        nullable=False,
    )

    assignee_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_tasks_assignee_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_tasks_created_by_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    priority = db.Column(
        db.String(20),
        nullable=False,
        default="Medium",
        index=True,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending",
        index=True,
    )

    due_date = db.Column(
        db.Date,
        nullable=True,
        index=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now(),
    )

    updated_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now(),
        onupdate=db.func.now(),
    )

    assignee_user = db.relationship(
        "User",
        foreign_keys=[assignee_id],
        back_populates="assigned_tasks",
    )

    created_by_user = db.relationship(
        "User",
        foreign_keys=[created_by_id],
        back_populates="created_tasks",
    )

    comments = db.relationship(
        "Comment",
        back_populates="task",
        cascade="all, delete-orphan",
        order_by="Comment.created_at.asc()",
    )

    __table_args__ = (
        db.CheckConstraint(
            "priority IN ('Low', 'Medium', 'High')",
            name="ck_tasks_priority",
        ),
        db.CheckConstraint(
            "status IN ('Pending', 'In Progress', 'Done')",
            name="ck_tasks_status",
        ),
    )

    def __repr__(self):
        return f"<Task {self.id}: {self.title}>"
