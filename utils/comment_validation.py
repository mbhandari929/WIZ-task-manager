MAX_COMMENT_LENGTH = 1000


def validate_comment_form(form):
    content = form.get(
        "content",
        "",
    ).strip()

    if not content:
        return None, (
            "コメントを入力してください。",
            400,
        )

    if len(content) > MAX_COMMENT_LENGTH:
        return None, (
            (
                "コメントは1000文字以内で"
                "入力してください。"
            ),
            400,
        )

    return {
        "content": content,
    }, None
