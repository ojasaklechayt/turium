from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.chat.model import Chat


def create_chat(session: Session) -> Chat:
    chat = Chat()
    session.add(chat)
    session.flush()
    return chat


def list_chats(session: Session) -> list[Chat]:
    return list(session.scalars(select(Chat).order_by(Chat.id.desc())))


def find_chat(session: Session, chat_id: int, *, lock: bool = False) -> Chat | None:
    return session.get(Chat, chat_id, with_for_update=lock)
