from datetime import datetime
from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel, ConfigDict, computed_field


class ItemResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    source_type: Literal["note", "url", "file"]
    content: str
    created_at: datetime

    @computed_field
    @property
    def filename(self) -> str | None:
        return PurePosixPath(self.content).name if self.source_type == "file" else None


class IndexedItemResponse(ItemResponse):
    indexed_chunks: int = 0
    indexing_error: str | None = None
