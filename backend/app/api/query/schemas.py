from typing import Annotated

from pydantic import BaseModel, StringConstraints


class QueryRequest(BaseModel):
    question: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=4000)]


class QuerySource(BaseModel):
    number: int
    chunk_id: int
    item_id: int
    source_type: str
    source: str | None
    snippet: str
    similarity: float


class QueryResponse(BaseModel):
    answer: str
    sources: list[QuerySource]
