from app.core.exceptions import ApplicationError


class ChatThreadNotFoundError(ApplicationError):
    """会话不存在"""

    status_code = 400
    code = "CHAT_THREAD_NOT_FOUND"
    message = "会话不存在"
