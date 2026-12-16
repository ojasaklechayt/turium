import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.api.chat.routes import router as chat_router
from app.api.conversation.routes import router as conversation_router
from app.api.diagnostics import log_request
from app.api.health import router as health_router
from app.api.item.routes import router as item_router
from app.api.query.routes import router as query_router
from app.db.database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
    try:
        initialize_database(engine)
        app.state.session_factory = sessionmaker(engine, expire_on_commit=False)
        yield
    finally:
        engine.dispose()


app = FastAPI(title="Turium AI Knowledge Inbox", lifespan=lifespan)
app.middleware("http")(log_request)
app.include_router(health_router)
app.include_router(chat_router)
app.include_router(conversation_router)
app.include_router(item_router)
app.include_router(query_router)

if os.getenv("ENABLE_DB_PREVIEW") == "1":
    from app.api.db_preview import router as db_preview_router

    app.include_router(db_preview_router)
