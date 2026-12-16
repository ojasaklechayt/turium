from collections.abc import Iterator
from typing import Annotated

from fastapi import Depends, Request
from sqlalchemy import Engine, text
from sqlalchemy.orm import Session

from app.db.base import Base


def initialize_database(engine: Engine) -> None:
    with engine.begin() as connection:
        connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
        Base.metadata.create_all(connection)
        connection.execute(text("ALTER TABLE items ADD COLUMN IF NOT EXISTS raw_content BYTEA"))
        connection.execute(text("ALTER TABLE chats ADD COLUMN IF NOT EXISTS sources JSONB NOT NULL DEFAULT '[]'"))


def get_session(request: Request) -> Iterator[Session]:
    with request.app.state.session_factory() as session:
        yield session


DbSession = Annotated[Session, Depends(get_session)]
