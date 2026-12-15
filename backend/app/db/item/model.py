from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, Identity, LargeBinary, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Item(Base):
    __tablename__ = "items"
    __table_args__ = (
        CheckConstraint("source_type IN ('note', 'url', 'file')", name="items_source_type_check"),
        CheckConstraint("btrim(content) <> ''", name="items_content_check"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    source_type: Mapped[str] = mapped_column(Text)
    # For files, content is the path relative to the local uploads directory.
    content: Mapped[str] = mapped_column(Text)
    raw_content: Mapped[bytes | None] = mapped_column(LargeBinary, deferred=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
