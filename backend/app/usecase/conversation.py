from dataclasses import asdict

from sqlalchemy.orm import Session

from app.db.chat import repository as chat
from app.db.conversation import repository as conversation
from app.db.conversation.model import Message
from app.usecase.query import query_sources


class ChatNotFound(Exception):
    pass


def get_conversation(session: Session, chat_id: int) -> list[Message]:
    if chat.find_chat(session, chat_id) is None:
        raise ChatNotFound(chat_id)
    return conversation.list_messages(session, chat_id)


def add_turn(session: Session, chat_id: int, message: str) -> tuple[Message, Message]:
    with session.begin():
        # Serialize turns in this chat so each reply sees the latest saved history.
        if chat.find_chat(session, chat_id, lock=True) is None:
            raise ChatNotFound(chat_id)
        history = [(row.role, row.content) for row in conversation.list_messages(session, chat_id)]
        reply, sources = query_sources(session, message, history=history)
        excerpts = [dict(number=number, **asdict(match)) for number, match in enumerate(sources, 1)]
        return conversation.store_turn(session, chat_id, message, reply, sources=excerpts)
