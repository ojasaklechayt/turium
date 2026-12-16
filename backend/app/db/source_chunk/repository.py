from dataclasses import dataclass
from pathlib import PurePosixPath

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db.source_chunk.model import SourceChunk
from app.db.item.model import Item
from integrations.google.embeddings import MODEL
from integrations.rag.ingestion import EmbeddedChunk


@dataclass(frozen=True)
class ChunkMatch:
    chunk_id: int
    item_id: int
    source_type: str
    source: str | None
    snippet: str
    similarity: float


def has_chunks(session: Session) -> bool:
    return session.scalar(select(SourceChunk.id).where(SourceChunk.embedding_model == MODEL).limit(1)) is not None


def search_chunks(session: Session, vector: list[float], limit: int) -> list[ChunkMatch]:
    distance = SourceChunk.embedding.cosine_distance(vector)
    statement = (
        select(SourceChunk.id, Item.id, Item.source_type, Item.content, SourceChunk.content, distance)
        .join(Item, Item.id == SourceChunk.item_id)
        .where(SourceChunk.embedding_model == MODEL)
        .order_by(distance, SourceChunk.id)
        .limit(limit)
    )
    matches = []
    for chunk_id, item_id, kind, content, snippet, score in session.execute(statement):
        source = PurePosixPath(content).name if kind == "file" else content if kind == "url" else None
        matches.append(ChunkMatch(chunk_id, item_id, kind, source, snippet, 1.0 - score))
    return matches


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
            embedding_model=MODEL,
        )
        for chunk in chunks
    ])
