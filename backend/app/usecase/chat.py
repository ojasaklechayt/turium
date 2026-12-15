from sqlalchemy.orm import Session

from app.db.chat import repository as chat
from app.db.chat.model import Chat


def create_chat(session: Session) -> Chat:
    with session.begin():
        return chat.create_chat(session)


def list_chats(session: Session) -> list[tuple[Chat, str | None]]:
    return chat.list_chats(session)
