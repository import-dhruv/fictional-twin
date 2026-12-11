"""In-memory analysis jobs.

Uploaded bytes live in a job object only while processing, are never written
to disk or exposed via a URL, and are dereferenced immediately afterwards.
Results expire after a short TTL. This is intentionally privacy-first and
horizontally replaceable by a queue + object store in a managed deployment.
"""

from __future__ import annotations

import asyncio
import secrets
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.core.config import settings
from app.engines.appearance import (
    InvalidImageError,
    NoFaceError,
    crop_face,
    decode_image,
    detect_face,
    extract_appearance,
)
from app.engines.face import face_engine
from app.engines.matching import engine

STAGES = {
    6: "Preparing your selfie",
    18: "Detecting face",
    34: "Extracting appearance features",
    56: "Searching the multiverse",
    78: "Writing your destiny",
    98: "Finalizing",
    100: "Done",
}


@dataclass
class Job:
    id: str
    status: str = "queued"
    progress: int = 0
    stage: str = "Queued"
    result: dict[str, Any] | None = None
    error: str | None = None
    created_at: float = field(default_factory=time.monotonic)
    image_bytes: bytes | None = None

    def public(self) -> dict[str, Any]:
        return {
            "job_id": self.id,
            "status": self.status,
            "progress": self.progress,
            "stage": self.stage,
            "result": self.result,
            "error": self.error,
        }


class RateLimiter:
    """Fixed-window per-client limiter suitable for a single backend worker."""

    def __init__(self, limit: int, window: int = 60) -> None:
        self.limit = limit
        self.window = window
        self._hits: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def check(self, key: str) -> bool:
        now = time.monotonic()
        with self._lock:
            hits = self._hits.setdefault(key, deque())
            while hits and now - hits[0] > self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return False
            hits.append(now)
            return True


class JobManager:
    def __init__(self) -> None:
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self.limiter = RateLimiter(settings.rate_limit_per_minute)
        self._cleanup_task: asyncio.Task[None] | None = None

    def create(self, data: bytes) -> Job:
        """Create a job without scheduling it (used by the sync serverless path)."""
        job = Job(id="ft_" + secrets.token_urlsafe(12), image_bytes=data)
        with self._lock:
            self._jobs[job.id] = job
        return job

    def submit(self, data: bytes, client_key: str) -> Job:
        job = self.create(data)
        asyncio.create_task(self._process(job))
        return job

    async def process(self, job: Job) -> None:
        """Run the pipeline inline — for stateless serverless deployments."""
        await self._process(job)

    def get(self, job_id: str) -> Job | None:
        with self._lock:
            return self._jobs.get(job_id)

    async def start_cleanup(self) -> None:
        if self._cleanup_task is None:
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())

    async def stop_cleanup(self) -> None:
        if self._cleanup_task:
            self._cleanup_task.cancel()
            self._cleanup_task = None

    async def _cleanup_loop(self) -> None:
        while True:
            await asyncio.sleep(settings.cleanup_interval_seconds)
            now = time.monotonic()
            with self._lock:
                expired = [jid for jid, job in self._jobs.items() if now - job.created_at > settings.job_ttl_seconds]
                for jid in expired:
                    job = self._jobs.pop(jid, None)
                    if job:
                        job.image_bytes = None
                        job.result = None

    @staticmethod
    def _advance(job: Job, progress: int) -> None:
        job.progress = progress
        job.stage = STAGES.get(progress, job.stage)

    async def _process(self, job: Job) -> None:
        job.status = "processing"
        self._advance(job, 6)
        try:
            if not engine.ready:
                raise RuntimeError("The multiverse index is still warming up. Try again in a moment.")

            image = await asyncio.to_thread(decode_image, job.image_bytes)
            self._advance(job, 18)

            box = await asyncio.to_thread(detect_face, image)
            if box is None:
                raise NoFaceError("No face detected. Try a clearer, well-lit selfie with your face looking at the camera.")
            face = await asyncio.to_thread(crop_face, image, box)
            self._advance(job, 34)

            appearance = await asyncio.to_thread(extract_appearance, face)

            # Real face embedding (YuNet + SFace) from the original image.
            embedding = await asyncio.to_thread(face_engine.embed, image)
            self._advance(job, 56)

            result = await asyncio.to_thread(engine.build_result, appearance, job.id, embedding)
            self._advance(job, 78)

            # A visible beat so the animation reflects the real pipeline.
            await asyncio.sleep(0.35)
            job.result = result
            self._advance(job, 100)
            job.status = "complete"
        except (NoFaceError, InvalidImageError) as exc:
            job.status = "failed"
            job.error = str(exc)
        except Exception as exc:  # noqa: BLE001 - never fabricate a result
            job.status = "failed"
            job.error = "Analysis failed. Please try again — no result was generated."
            import logging

            logging.getLogger("fictional_twin.jobs").exception("Analysis failed for %s: %s", job.id, exc)
        finally:
            job.image_bytes = None
            job.created_at = time.monotonic()


jobs = JobManager()
