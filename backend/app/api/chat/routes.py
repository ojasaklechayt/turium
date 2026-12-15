from fastapi import APIRouter, status

from app.api.chat.schemas import ChatResponse
from app.db.database import DbSession
from app.usecase import chat

router = APIRouter(prefix="/chats", tags=["chats"])


@router.post("", status_code=status.HTTP_201_CREATED)
def create_chat(session: DbSession) -> ChatResponse:
    return ChatResponse.model_validate(chat.create_chat(session))


@router.get("")
def list_chats(session: DbSession) -> list[ChatResponse]:
    return [
        ChatResponse(id=row.id, created_at=row.created_at, title=chat_title(first_message))
        for row, first_message in chat.list_chats(session)
    ]


def chat_title(first_message: str | None) -> str | None:
    if not first_message:
        return None
    words = first_message.split()
    title = " ".join(words[:6])
    return title[:64].rstrip() + "…" if len(words) > 6 or len(title) > 64 else title
