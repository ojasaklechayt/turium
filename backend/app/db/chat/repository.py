from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.chat.model import Chat
from app.db.conversation.model import Message


def create_chat(session: Session) -> Chat:
    chat = Chat()
    session.add(chat)
    session.flush()
    return chat


def list_chats(session: Session) -> list[tuple[Chat, str | None]]:
    first_message = (
        select(Message.content)
        .where(Message.conversation_id == Chat.id, Message.role == "user")
        .order_by(Message.id)
        .limit(1)
        .scalar_subquery()
    )
    return [(chat, text) for chat, text in session.execute(select(Chat, first_message).order_by(Chat.id.desc()))]


def find_chat(session: Session, chat_id: int, *, lock: bool = False) -> Chat | None:
    return session.get(Chat, chat_id, with_for_update=lock)
