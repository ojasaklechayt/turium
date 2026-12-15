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
    return [ChatResponse.model_validate(row) for row in chat.list_chats(session)]
