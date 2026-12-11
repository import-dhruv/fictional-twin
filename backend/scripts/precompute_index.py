"""Precompute the character reference embedding matrix for fast startup.

Run after changing the character catalog:
    PYTHONPATH=. python scripts/precompute_index.py

Outputs app/data/reference_embeddings.npy, reference_ids.json and
reference_meta.json. The engine loads these instead of re-rendering every
portrait, and falls back to rendering if they are missing or stale.
"""

from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import numpy as np

from app.core.config import settings
from app.data.loader import load_catalog
from app.engines.embeddings import build_embedder
from app.engines.portrait import render_portrait


def main() -> int:
    data_dir = settings.seed_path.parent
    catalog = load_catalog(settings.seed_path)
    embedder = build_embedder()
    started = time.monotonic()

    vectors = []
    ids = []
    for number, character in enumerate(catalog.characters, start=1):
        vectors.append(embedder.embed_reference(render_portrait(character)))
        ids.append(character.id)
        if number % 250 == 0:
            print(f"  embedded {number}/{len(catalog)}", flush=True)

    matrix = np.stack(vectors)
    np.save(data_dir / "reference_embeddings.npy", matrix)
    (data_dir / "reference_ids.json").write_text(json.dumps(ids), encoding="utf-8")
    (data_dir / "reference_meta.json").write_text(
        json.dumps(
            {
                "count": len(ids),
                "dim": int(matrix.shape[1]),
                "embedder": embedder.name,
                "portrait_scale": "see app/engines/portrait.py",
            }
        ),
        encoding="utf-8",
    )
    print(f"Saved {len(ids)} vectors ({matrix.shape[1]} dims) in {time.monotonic() - started:.1f}s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
