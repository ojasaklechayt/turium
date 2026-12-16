import json
import logging
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, Request, UploadFile
from pydantic import HttpUrl, ValidationError

from app.api.item.schemas import IndexedItemResponse, ItemResponse
from app.db.item.model import Item
from app.db.database import DbSession
from app.usecase import item

router = APIRouter(tags=["sources"])
MAX_FILE_SIZE = 20 * 1024 * 1024
logger = logging.getLogger("uvicorn.error.ingest")


def is_standalone_url(content: str) -> bool:
    if not content.lower().startswith(("https://", "http://")) or any(char.isspace() for char in content):
        return False
    try:
        HttpUrl(content)
    except ValidationError:
        return False
    return True


def index_response(
    session: DbSession, source: Item, request_id: str | None, *, page_text: str | None = None
) -> IndexedItemResponse:
    result = IndexedItemResponse.model_validate(source)
    try:
        result.indexed_chunks = item.index_item(session, source, page_text=page_text)
    except Exception as exc:
        logger.warning("%s", json.dumps({
            "event": "source_indexing_failed",
            "request_id": request_id,
            "item_id": result.id,
            "source_type": result.source_type,
            "error_type": type(exc).__name__,
        }))
        result.indexing_error = "Source saved, but its text could not be indexed."
    return result


@router.get("/items")
def list_items(session: DbSession) -> list[ItemResponse]:
    return [ItemResponse.model_validate(row) for row in item.list_items(session)]


@router.post("/ingest", status_code=201)
def ingest(
    request: Request,
    session: DbSession,
    source_type: Annotated[Literal["note", "url", "file"], Form()],
    content: Annotated[str, Form()] = "",
    file: Annotated[UploadFile | None, File()] = None,
) -> IndexedItemResponse:
    request_id = getattr(request.state, "request_id", None)
    if source_type == "file":
        if file is None or content.strip():
            raise HTTPException(422, "Provide one file.")
        filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
        if not filename or filename in {".", ".."} or "\x00" in filename or len(filename.encode()) > 255:
            raise HTTPException(422, "Invalid filename.")
        if file.size is not None and file.size > MAX_FILE_SIZE:
            raise HTTPException(413, "Files must be 20 MiB or smaller.")
        return index_response(session, item.save_file(session, filename, file.file), request_id)

    content = content.strip()
    if file is not None or not content or "\x00" in content or len(content) > 20_000:
        raise HTTPException(422, "Provide valid text up to 20,000 characters.")
    if source_type == "url" or is_standalone_url(content):
        try:
            HttpUrl(content)
        except ValidationError as exc:
            raise HTTPException(422, "Enter an HTTP or HTTPS URL.") from exc
        try:
            source, page_text = item.save_url(session, content)
        except item.URLFetchTimeout as exc:
            raise HTTPException(504, "The source website took too long to respond.") from exc
        except item.URLFetchError as exc:
            raise HTTPException(502, str(exc)) from exc
        return index_response(session, source, request_id, page_text=page_text)
    return index_response(session, item.save_text(session, source_type, content), request_id)
