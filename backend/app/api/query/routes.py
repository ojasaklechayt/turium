from dataclasses import asdict

from fastapi import APIRouter, HTTPException

from app.api.query.schemas import QueryRequest, QueryResponse, QuerySource
from app.db.database import DbSession
from app.usecase.query import QueryEmbeddingError, query_sources
from integrations.google.gemini import GeminiReplyError

router = APIRouter(tags=["retrieval"])


@router.post("/query")
def query(body: QueryRequest, session: DbSession) -> QueryResponse:
    try:
        answer, matches = query_sources(session, body.question)
    except (QueryEmbeddingError, GeminiReplyError) as exc:
        raise HTTPException(502, "Gemini could not complete the source query.") from exc
    return QueryResponse(
        answer=answer,
        sources=[QuerySource(number=number, **asdict(match)) for number, match in enumerate(matches, 1)],
    )
