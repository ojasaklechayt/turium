from collections.abc import Sequence
from contextlib import nullcontext

from sqlalchemy.orm import Session

from app.db.source_chunk.repository import ChunkMatch, has_chunks, search_chunks
from integrations.google.embeddings import embed_query
from integrations.rag.retrieval import answer_with_sources

TOP_K = 5


class QueryEmbeddingError(RuntimeError):
    pass


def query_sources(
    session: Session,
    question: str,
    *,
    history: Sequence[tuple[str, str]] = (),
) -> tuple[str, list[ChunkMatch]]:
    # Standalone queries own their read transactions. A chat turn already owns
    # a transaction and holds its chat lock until both messages are saved.
    with nullcontext() if session.in_transaction() else session.begin():
        indexed = has_chunks(session)
    if not indexed:
        return "There are no indexed sources to search yet.", []

    try:
        vector = embed_query(question)
    except Exception as exc:
        raise QueryEmbeddingError("Could not embed the question.") from exc

    with nullcontext() if session.in_transaction() else session.begin():
        matches = search_chunks(session, vector, TOP_K)
    if not matches:
        return "There are no indexed sources to search yet.", []

    answer = answer_with_sources(question, [match.snippet for match in matches], history=history)
    return answer, matches
