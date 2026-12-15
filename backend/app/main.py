import os
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api.health import router as health_router
from app.db.database import initialize_database


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database(os.environ["DATABASE_URL"])
    yield


app = FastAPI(title="Turium AI Knowledge Inbox", lifespan=lifespan)
app.include_router(health_router)
