"""Fictional Twin — FastAPI application entry point."""

from __future__ import annotations

import asyncio
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.api.routes import router
from app.core.config import settings
from app.engines.matching import engine
from app.services.jobs import jobs

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("fictional_twin")


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Index in a worker thread so the HTTP server can answer health checks
    # while the multiverse warms up. Analysis requests get a friendly 503.
    asyncio.create_task(asyncio.to_thread(engine.initialize))
    await jobs.start_cleanup()
    yield
    await jobs.stop_cleanup()


app = FastAPI(
    title="Fictional Twin API",
    version=__version__,
    description="Visual lookalike matching against an expandable fictional character index.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_origin_regex=r"https://.*\.vercel\.app",
    allow_credentials=False,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/")
def root() -> dict[str, object]:
    return {
        "name": "Fictional Twin",
        "tagline": "Your face. Their character. One questionable destiny.",
        "docs": "/docs",
        "api": "/api/health",
    }
