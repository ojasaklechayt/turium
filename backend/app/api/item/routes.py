import logging
from typing import Annotated, Literal

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from pydantic import HttpUrl, ValidationError

from app.api.item.schemas import IndexedItemResponse, ItemResponse
from app.db.item.model import Item
from app.db.database import DbSession
from app.usecase import item

router = APIRouter(tags=["sources"])
MAX_FILE_SIZE = 20 * 1024 * 1024
logger = logging.getLogger(__name__)


def index_response(session: DbSession, source: Item) -> IndexedItemResponse:
    result = IndexedItemResponse.model_validate(source)
    try:
        result.indexed_chunks = item.index_item(session, source)
    except Exception as exc:
        logger.warning("Source %s indexing failed (%s, code=%s)", result.id, type(exc).__name__, getattr(exc, "code", None))
        result.indexing_error = "Source saved, but its text could not be indexed."
    return result


@router.get("/items")
def list_items(session: DbSession) -> list[ItemResponse]:
    return [ItemResponse.model_validate(row) for row in item.list_items(session)]


@router.post("/ingest", status_code=201)
def ingest(
    session: DbSession,
    source_type: Annotated[Literal["note", "url", "file"], Form()],
    content: Annotated[str, Form()] = "",
    file: Annotated[UploadFile | None, File()] = None,
) -> IndexedItemResponse:
    if source_type == "file":
        if file is None or content.strip():
            raise HTTPException(422, "Provide one file.")
        filename = (file.filename or "").replace("\\", "/").rsplit("/", 1)[-1].strip()
        if not filename or filename in {".", ".."} or "\x00" in filename or len(filename.encode()) > 255:
            raise HTTPException(422, "Invalid filename.")
        if file.size is not None and file.size > MAX_FILE_SIZE:
            raise HTTPException(413, "Files must be 20 MiB or smaller.")
        return index_response(session, item.save_file(session, filename, file.file))

    content = content.strip()
    if file is not None or not content or "\x00" in content or len(content) > 20_000:
        raise HTTPException(422, "Provide valid text up to 20,000 characters.")
    if source_type == "url":
        try:
            HttpUrl(content)
        except ValidationError as exc:
            raise HTTPException(422, "Enter an HTTP or HTTPS URL.") from exc
    return index_response(session, item.save_text(session, source_type, content))
