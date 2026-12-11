"""Build the real-face embedding index from downloaded character images.

Usage: PYTHONPATH=. python scripts/build_face_index.py
"""

from __future__ import annotations

import json
import time
from pathlib import Path

import numpy as np
from PIL import Image

from app.core.config import settings
from app.engines.face import face_engine

DATA = settings.seed_path.parent
INDEX = DATA / "photo_index.json"
OUT = DATA / "face_index.npy"
IDS_OUT = DATA / "face_ids.json"
META_OUT = DATA / "face_meta.json"


def main() -> None:
    if not face_engine.available:
        raise SystemExit("Face models are unavailable; cannot build a face index.")
    records = json.loads(INDEX.read_text(encoding="utf-8"))
    vectors: list[np.ndarray] = []
    ids: list[str] = []
    started = time.monotonic()
    for number, record in enumerate(records, start=1):
        path = DATA / "character_images" / record["file"]
        if not path.exists():
            continue
        try:
            embedding = face_engine.embed(Image.open(path))
        except Exception:  # noqa: BLE001 - skip bad images
            embedding = None
        if embedding is not None:
            vectors.append(embedding)
            ids.append(record["id"])
        if number % 250 == 0:
            print(f"  scanned {number}/{len(records)}, faces {len(ids)}", flush=True)
    if not vectors:
        raise SystemExit("No faces found in character images.")
    np.save(OUT, np.stack(vectors))
    IDS_OUT.write_text(json.dumps(ids), encoding="utf-8")
    META_OUT.write_text(json.dumps({"count": len(ids), "dim": int(vectors[0].shape[0]), "model": "sface"}), encoding="utf-8")
    print(f"Saved {len(ids)} face embeddings in {time.monotonic() - started:.1f}s")


if __name__ == "__main__":
    main()
