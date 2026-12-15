from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.db.source_chunk.model import SourceChunk
from integrations.rag.ingestion import EmbeddedChunk


def replace_chunks(session: Session, item_id: int, chunks: list[EmbeddedChunk]) -> None:
    session.execute(delete(SourceChunk).where(SourceChunk.item_id == item_id))
    session.add_all([
        SourceChunk(
            item_id=item_id,
            chunk_index=chunk.metadata.chunk_index,
            start_char=chunk.metadata.start_char,
            end_char=chunk.metadata.end_char,
            content=chunk.text,
            embedding=chunk.embedding,
        )
        for chunk in chunks
    ])
