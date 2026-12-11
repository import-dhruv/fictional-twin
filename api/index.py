"""Vercel Python serverless entry point for the Fictional Twin API.

The whole catalog and precomputed reference matrix are loaded once per cold
start. Uploads are processed synchronously (?sync=1) so a single invocation
returns the finished result — serverless instances do not share memory for
job polling.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

os.environ.setdefault("EMBEDDING_BACKEND", "appearance-v1")

from app.engines.matching import engine  # noqa: E402

engine.initialize()

from app.main import app  # noqa: E402

__all__ = ["app"]
