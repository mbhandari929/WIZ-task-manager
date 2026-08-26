from . import db


class Comment(db.Model):
    __tablename__ = "comments"

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    task_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "tasks.id",
            name="fk_comments_task_id_tasks",
            ondelete="CASCADE",
        ),
        nullable=False,
        index=True,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_comments_user_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    content = db.Column(
        db.Text,
        nullable=False,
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

    task = db.relationship(
        "Task",
        back_populates="comments",
    )

    author = db.relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="comments",
    )

    __table_args__ = (
        db.CheckConstraint(
            (
                "length(trim(content)) "
                "BETWEEN 1 AND 1000"
            ),
            name="ck_comments_content_length",
        ),
    )

    def __repr__(self):
        return (
            f"<Comment {self.id} "
            f"task={self.task_id}>"
        )
