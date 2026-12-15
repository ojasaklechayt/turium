from datetime import datetime

from sqlalchemy import BigInteger, CheckConstraint, DateTime, ForeignKey, Identity, Index, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class Message(Base):
    # This table stores the individual messages in a chat thread.
    __tablename__ = "chats"
    __table_args__ = (
        CheckConstraint("role IN ('user', 'assistant')", name="chats_role_check"),
        CheckConstraint("btrim(content) <> ''", name="chats_content_check"),
        Index("chats_conversation_id_id_idx", "conversation_id", "id"),
    )

    id: Mapped[int] = mapped_column(BigInteger, Identity(always=True), primary_key=True)
    conversation_id: Mapped[int] = mapped_column(ForeignKey("conversations.id", ondelete="CASCADE"))
    role: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
