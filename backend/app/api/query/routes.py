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
    except QueryEmbeddingError as exc:
        raise HTTPException(502, "Could not prepare the question for source search.") from exc
    except GeminiReplyError as exc:
        raise HTTPException(502, "Could not generate an answer from the retrieved sources.") from exc
    return QueryResponse(
        answer=answer,
        sources=[QuerySource(number=number, **asdict(match)) for number, match in enumerate(matches, 1)],
    )
