"""Public API routes. All analysis is asynchronous and pollable."""

from __future__ import annotations

import io
from datetime import datetime, timezone

from fastapi import APIRouter, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import Response

from app import __version__
from app.core.config import settings
from app.engines.matching import engine
from app.engines.portrait import render_portrait
from app.services.jobs import jobs

router = APIRouter(prefix="/api")


MAGIC = {
    b"\xff\xd8\xff": "image/jpeg",
    b"\x89PNG\r\n\x1a\n": "image/png",
}


def _is_webp(head: bytes) -> bool:
    return len(head) >= 12 and head[:4] == b"RIFF" and head[8:12] == b"WEBP"


@router.get("/health")
def health() -> dict[str, object]:
    return {
        "status": "ok" if engine.ready else "warming-up",
        "version": __version__,
        "embedding_backend": engine.embedder.name,
        "characters": len(engine.catalog) if engine.catalog else 0,
        "index_ready": engine.ready,
    }


@router.get("/stats")
def stats() -> dict[str, object]:
    return {
        "characters": len(engine.catalog) if engine.catalog else 0,
        "universes": engine.catalog.universes if engine.catalog else 0,
        "categories": engine.catalog.category_counts() if engine.catalog else [],
        "embedding_backend": engine.embedder.name,
        "index_ready": engine.ready,
        "privacy": "Uploads stay in memory and are deleted immediately after analysis.",
    }


@router.get("/categories")
def categories() -> dict[str, object]:
    return {"categories": engine.catalog.category_counts() if engine.catalog else []}


@router.get("/characters")
def list_characters(limit: int = 8) -> dict[str, object]:
    """A small, visually varied catalog sample for decorative UI strips."""
    if engine.catalog is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Character catalog is still loading.")
    limit = max(1, min(limit, 24))
    return {
        "characters": [
            {
                "id": found.id,
                "name": found.name,
                "universe": found.universe,
                "category_label": found.category_label,
                "image_url": f"/api/characters/{found.id}/image",
                "image_kind": engine.image_kind(found.id),
            }
            for found in engine.catalog.sample(limit)
        ]
    }


@router.get("/characters/{character_id}")
def character(character_id: str) -> dict[str, object]:
    if engine.catalog is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Character catalog is still loading.")
    found = engine.catalog.get(character_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Character not found.")
    return {
        "id": found.id,
        "name": found.name,
        "universe": found.universe,
        "category": found.category,
        "category_label": found.category_label,
        "franchise": found.franchise,
        "tags": found.display_tags,
        "image_url": f"/api/characters/{found.id}/image",
        "image_kind": engine.image_kind(found.id),
        "source_page": engine.photo_sources.get(found.id),
    }


@router.get("/characters/{character_id}/image")
def character_image(character_id: str) -> Response:
    if engine.catalog is None:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "Character catalog is still loading.")
    found = engine.catalog.get(character_id)
    if found is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Character not found.")

    headers = {"Cache-Control": "public, max-age=86400", "Access-Control-Allow-Origin": "*"}
    photo_name = engine.photo_files.get(found.id)
    if photo_name:
        photo_path = settings.seed_path.parent / "character_images" / photo_name
        if photo_path.exists():
            return Response(content=photo_path.read_bytes(), media_type="image/jpeg", headers=headers)

    image = render_portrait(found)
    buffer = io.BytesIO()
    image.save(buffer, format="PNG", optimize=True)
    return Response(content=buffer.getvalue(), media_type="image/png", headers=headers)


@router.post("/analyze", status_code=status.HTTP_202_ACCEPTED)
async def analyze(
    request: Request,
    file: UploadFile = File(...),
    sync: bool = Query(False, description="Process inline and return the result (serverless mode)"),
) -> dict[str, object]:
    if not engine.ready:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, "The multiverse index is warming up. Try again in a moment.")

    client = request.client.host if request.client else "unknown"
    if not jobs.limiter.check(client):
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Too many selfies at once. Give the multiverse a second.")

    data = await file.read(settings.max_upload_bytes + 1)
    if not data:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "No image was uploaded.")
    if len(data) > settings.max_upload_bytes:
        raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "That image is too large. Maximum size is 10 MB.")

    head = data[:12]
    valid = any(head.startswith(prefix) for prefix in MAGIC) or _is_webp(head)
    if not valid:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Use a JPG, PNG or WEBP image.")

    if sync:
        # Stateless/serverless path: one invocation performs the whole analysis.
        job = jobs.create(data)
        await jobs.process(job)
        if job.status == "failed" or job.result is None:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, job.error or "Analysis failed. Please retry.")
        return {
            "job_id": job.id,
            "status": "complete",
            "result": job.result,
            "submitted_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
        }

    job = jobs.submit(data, client)
    return {
        "job_id": job.id,
        "status": job.status,
        "poll_url": f"/api/analyze/{job.id}",
        "submitted_at": datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
    }


@router.get("/analyze/{job_id}")
def analyze_status(job_id: str) -> dict[str, object]:
    job = jobs.get(job_id)
    if job is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "That analysis job was not found or has expired.")
    return job.public()
