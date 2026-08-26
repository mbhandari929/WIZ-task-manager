from models import db
from models.comment import Comment
from sqlalchemy.orm import selectinload


def get_comment_by_id(comment_id):
    return db.session.get(
        Comment,
        comment_id,
    )


def get_comments_for_task(task_id):
    return (
        Comment.query
        .options(selectinload(Comment.author))
        .filter_by(task_id=task_id)
        .order_by(
            Comment.created_at.asc(),
            Comment.id.asc(),
        )
        .all()
    )


def create_comment(
    task,
    user,
    content,
):
    comment = Comment(
        task_id=task.id,
        user_id=user.id,
        content=content,
    )

    try:
        db.session.add(comment)
        db.session.commit()
        return comment
    except Exception:
        db.session.rollback()
        raise


def delete_comment(comment):
    try:
        db.session.delete(comment)
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
