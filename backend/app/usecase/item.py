import os
import shutil
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from sqlalchemy.orm import Session

from app.db.item import repository
from app.db.item.model import Item


def list_items(session: Session) -> list[Item]:
    return repository.list_items(session)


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
