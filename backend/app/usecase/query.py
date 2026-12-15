import json
import logging
import os
from collections.abc import Sequence
from contextlib import nullcontext
from time import perf_counter

from sqlalchemy.orm import Session

from app.db.source_chunk.repository import ChunkMatch, has_chunks, search_chunks
from integrations.google.embeddings import DIMENSIONS, MODEL, embed_query
from integrations.rag.retrieval import answer_with_sources

TOP_K = 5
logger = logging.getLogger("uvicorn.error.rag")


class QueryEmbeddingError(RuntimeError):
    pass


def query_sources(
    session: Session,
    question: str,
    *,
    history: Sequence[tuple[str, str]] = (),
) -> tuple[str, list[ChunkMatch]]:
    # Reuse an active chat transaction to hold its lock through generation.
    with nullcontext() if session.in_transaction() else session.begin():
        indexed = has_chunks(session)
    if not indexed:
        return "There are no indexed sources to search yet.", []

    started = perf_counter()
    try:
        vector = embed_query(question)
    except Exception as exc:
        raise QueryEmbeddingError("Could not embed the question.") from exc

    search_started = perf_counter()
    with nullcontext() if session.in_transaction() else session.begin():
        matches = search_chunks(session, vector, TOP_K)
    if logger.isEnabledFor(logging.DEBUG):
        log_content = os.getenv("RAG_DEBUG_CONTENT") == "1"
        event = {
            "event": "rag_retrieval",
            "model": MODEL,
            "dimensions": DIMENSIONS,
            "top_k": TOP_K,
            "embedding_ms": round((search_started - started) * 1000, 1),
            "search_ms": round((perf_counter() - search_started) * 1000, 1),
            "matches": [
                {
                    "rank": rank,
                    "item_id": match.item_id,
                    "chunk_id": match.chunk_id,
                    "source_type": match.source_type,
                    "similarity": match.similarity,
                    **({
                        "source_url": match.source if match.source_type == "url" else None,
                        "preview": match.snippet[:160],
                    } if log_content else {}),
                }
                for rank, match in enumerate(matches, 1)
            ],
        }
        if log_content:
            event["question"] = question
        logger.debug("%s", json.dumps(event))
    if not matches:
        return "There are no indexed sources to search yet.", []

    answer = answer_with_sources(question, [match.snippet for match in matches], history=history)
    return answer, matches
