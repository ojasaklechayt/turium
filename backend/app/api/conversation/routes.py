from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, status

from app.api.conversation.schemas import MessageInput, MessageResponse, TurnResponse
from app.db.database import DbSession
from app.usecase import conversation
from app.usecase.query import QueryEmbeddingError
from integrations.google.gemini import GeminiReplyError

router = APIRouter(prefix="/chats/{chat_id}/conversation", tags=["conversations"])
ChatId = Annotated[int, Path(gt=0, le=2**63 - 1)]


@router.get("")
def get_conversation(chat_id: ChatId, session: DbSession) -> list[MessageResponse]:
    try:
        messages = conversation.get_conversation(session, chat_id)
    except conversation.ChatNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found.") from exc
    return [MessageResponse.model_validate(message) for message in messages]


@router.post("", status_code=status.HTTP_201_CREATED)
def add_turn(chat_id: ChatId, body: MessageInput, session: DbSession) -> TurnResponse:
    try:
        user, assistant = conversation.add_turn(session, chat_id, body.message)
    except conversation.ChatNotFound as exc:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Chat not found.") from exc
    except QueryEmbeddingError as exc:
        raise HTTPException(502, "Could not prepare the question for source search.") from exc
    except GeminiReplyError as exc:
        raise HTTPException(502, "Could not generate an answer from the retrieved sources.") from exc
    return TurnResponse(
        user=MessageResponse.model_validate(user),
        assistant=MessageResponse.model_validate(assistant),
    )
