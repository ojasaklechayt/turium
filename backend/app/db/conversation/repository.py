from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.conversation.model import Message


def list_messages(session: Session, chat_id: int) -> list[Message]:
    statement = select(Message).where(Message.conversation_id == chat_id).order_by(Message.id)
    return list(session.scalars(statement))


def store_turn(
    session: Session, chat_id: int, message: str, reply: str, *, sources: list[dict]
) -> tuple[Message, Message]:
    user_message = Message(conversation_id=chat_id, role="user", content=message)
    assistant_message = Message(conversation_id=chat_id, role="assistant", content=reply, sources=sources)
    session.add_all([user_message, assistant_message])
    session.flush()
    return user_message, assistant_message
