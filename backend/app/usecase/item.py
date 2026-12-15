import os
import shutil
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from sqlalchemy.orm import Session

from app.db.item import repository
from app.db.item.model import Item
from app.db.source_chunk.repository import replace_chunks
from integrations.rag.ingestion import ingest_source


def list_items(session: Session) -> list[Item]:
    return repository.list_items(session)


def index_item(session: Session, item: Item) -> int:
    chunks = ingest_source(
        item.id,
        item.source_type,
        item.content,
        uploads_dir=Path(os.environ["UPLOADS_DIR"]) if item.source_type == "file" else None,
    )
    with session.begin():
        # Serialize replacement for this item so retries cannot duplicate chunks.
        session.get(Item, item.id, with_for_update=True)
        replace_chunks(session, item.id, chunks)
    return len(chunks)


def save_text(session: Session, source_type: str, content: str) -> Item:
    with session.begin():
        return repository.create_item(session, source_type, content)


def save_file(session: Session, filename: str, stream: BinaryIO) -> Item:
    root = Path(os.environ["UPLOADS_DIR"])
    directory = root / uuid4().hex
    directory.mkdir(parents=True)
    destination = directory / filename
    try:
        with destination.open("xb") as output:
            shutil.copyfileobj(stream, output)
        return save_text(session, "file", destination.relative_to(root).as_posix())
    except Exception:
        destination.unlink(missing_ok=True)
        directory.rmdir()
        raise
