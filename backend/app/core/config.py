"""Environment-driven settings. No secrets are required for local operation."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[2]


def _env_int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, str(default)))
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    # Server
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = _env_int("PORT", 8000)
    cors_origins: tuple[str, ...] = tuple(
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://127.0.0.1:3000,http://localhost:3001",
        ).split(",")
        if origin.strip()
    )

    # Upload limits & privacy
    max_upload_bytes: int = _env_int("MAX_UPLOAD_BYTES", 10 * 1024 * 1024)
    rate_limit_per_minute: int = _env_int("RATE_LIMIT_PER_MINUTE", 12)
    job_ttl_seconds: int = _env_int("JOB_TTL_SECONDS", 600)
    cleanup_interval_seconds: int = _env_int("CLEANUP_INTERVAL_SECONDS", 60)

    # Matching
    embedding_backend: str = os.getenv("EMBEDDING_BACKEND", "appearance-v1").lower()
    clip_model: str = os.getenv("CLIP_MODEL", "ViT-B-32")
    clip_pretrained: str = os.getenv("CLIP_PRETRAINED", "laion2b_s34b_b79k")
    top_k: int = _env_int("TOP_K", 4)

    # Optional managed vector store (pgvector). If unset, the fast in-memory
    # index is used. See docs/ARCHITECTURE.md.
    database_url: str | None = os.getenv("DATABASE_URL") or None

    seed_path: Path = BACKEND_ROOT / "app" / "data" / "characters_seed.psv"

    @property
    def allowed_mime(self) -> frozenset[str]:
        return frozenset({"image/jpeg", "image/png", "image/webp"})


settings = Settings()
