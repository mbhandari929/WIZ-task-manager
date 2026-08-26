from . import db


class AuditLog(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    user_id = db.Column(
        db.Integer,
        db.ForeignKey(
            "users.id",
            name="fk_audit_logs_user_id_users",
            ondelete="SET NULL",
        ),
        nullable=True,
        index=True,
    )

    action = db.Column(
        db.String(100),
        nullable=False,
        index=True,
    )

    method = db.Column(
        db.String(10),
        nullable=False,
    )

    path = db.Column(
        db.String(500),
        nullable=False,
    )

    status_code = db.Column(
        db.Integer,
        nullable=False,
    )

    ip_address = db.Column(
        db.String(45),
        nullable=True,
    )

    created_at = db.Column(
        db.DateTime,
        nullable=False,
        server_default=db.func.now(),
        index=True,
    )

    user = db.relationship(
        "User",
        foreign_keys=[user_id],
        back_populates="audit_logs",
    )

    def __repr__(self):
        return (
            f"<AuditLog {self.id}: "
            f"{self.action}>"
        )
