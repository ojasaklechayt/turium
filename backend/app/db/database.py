from sqlalchemy import create_engine, text

from app.db.models import Base


def initialize_database(database_url: str) -> None:
    engine = create_engine(database_url)
    try:
        with engine.begin() as connection:
            connection.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            Base.metadata.create_all(connection)
    finally:
        engine.dispose()
