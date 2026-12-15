from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.item.model import Item


def create_item(session: Session, source_type: str, content: str, *, raw_content: bytes | None = None) -> Item:
    item = Item(source_type=source_type, content=content, raw_content=raw_content)
    session.add(item)
    session.flush()
    return item


def list_items(session: Session) -> list[Item]:
    return list(session.scalars(select(Item).order_by(Item.id.desc())))
