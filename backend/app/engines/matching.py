"""The multiverse matching engine: character index, similarity search, results."""

from __future__ import annotations

import json
import logging
import threading
from datetime import datetime, timezone

import numpy as np

from app.core.config import settings
from app.data.loader import CharacterCatalog, load_catalog
from app.engines.appearance import AppearanceResult
from app.engines.embeddings import Embedder, build_embedder
from app.engines.narrative import make_result_id, result_payload
from app.engines.portrait import render_portrait
from app.engines.vectorstore import VectorIndex, build_index
from app.models.character import Character

logger = logging.getLogger("fictional_twin.matching")


class Match:
    __slots__ = ("character", "cosine")

    def __init__(self, character: Character, cosine: float) -> None:
        self.character = character
        self.cosine = float(cosine)


class MultiverseEngine:
    """Builds the reference index once and serves similarity searches."""

    def __init__(self) -> None:
        self.catalog: CharacterCatalog | None = None
        self.embedder: Embedder = build_embedder()
        self.index: VectorIndex | None = None
        self._mean: np.ndarray | None = None
        self._std: np.ndarray | None = None
        self._lock = threading.Lock()
        self.ready = False
        self.error: str | None = None

    def initialize(self) -> None:
        with self._lock:
            if self.ready:
                return
            try:
                path = settings.seed_path
                if not path.exists():
                    path = settings.seed_path.with_name("characters_fallback.psv")
                self.catalog = load_catalog(path)
                logger.info("Loaded %d characters from %s", len(self.catalog), path.name)

                data_dir = path.parent
                matrix_file = data_dir / "reference_embeddings.npy"
                ids_file = data_dir / "reference_ids.json"
                meta_file = data_dir / "reference_meta.json"
                raw: np.ndarray | None = None
                ids: list[str] = []

                if matrix_file.exists() and ids_file.exists() and meta_file.exists():
                    try:
                        meta = json.loads(meta_file.read_text(encoding="utf-8"))
                        ids = json.loads(ids_file.read_text(encoding="utf-8"))
                        cached = np.load(matrix_file)
                        if (
                            meta.get("count") == len(self.catalog)
                            and meta.get("embedder") == self.embedder.name
                            and ids == [c.id for c in self.catalog.characters]
                            and cached.shape[0] == len(ids)
                        ):
                            raw = cached
                            logger.info("Loaded precomputed reference matrix (%d vectors)", len(ids))
                    except Exception as exc:  # noqa: BLE001 - stale/corrupt cache
                        logger.warning("Ignoring stale reference cache: %s", exc)

                if raw is None:
                    vectors: list[np.ndarray] = []
                    ids = []
                    for number, character in enumerate(self.catalog.characters, start=1):
                        vectors.append(self.embedder.embed_reference(render_portrait(character)))
                        ids.append(character.id)
                        if number % 250 == 0:
                            logger.info("Indexed %d/%d reference portraits", number, len(self.catalog))
                    raw = np.stack(vectors)
                # Feature standardization learned from the reference corpus:
                # emphasizes dimensions that actually differentiate characters.
                self._mean = raw.mean(axis=0)
                self._std = raw.std(axis=0) + 1e-6
                normalized = (raw - self._mean) / self._std
                self.index = build_index(ids, normalized, settings.database_url or None)
                self.ready = True
                self.error = None
                logger.info("Multiverse index ready: %d vectors, backend=%s", len(ids), self.embedder.name)
            except Exception as exc:  # noqa: BLE001 - startup must not crash the API
                self.error = str(exc)
                logger.exception("Failed to build multiverse index")

    def search(self, appearance: AppearanceResult, k: int | None = None) -> list[Match]:
        if not self.ready or self.index is None or self.catalog is None:
            raise RuntimeError("Character index is not ready yet.")
        vector = appearance.vector
        if self._mean is not None and self._std is not None:
            vector = (vector - self._mean) / self._std
        hits = self.index.search(vector, k or settings.top_k)
        return [Match(self.catalog.get(hit.id), hit.score) for hit in hits if self.catalog.get(hit.id) is not None]  # type: ignore[arg-type]

    def build_result(self, appearance: AppearanceResult, seed: str) -> dict:
        matches = self.search(appearance, k=settings.top_k)
        if not matches:
            raise RuntimeError("No characters available to compare.")
        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        result_id = make_result_id(seed)
        gap = max(0.0, matches[0].cosine - (matches[1].cosine if len(matches) > 1 else 0.0))

        payload = result_payload(
            result_id=result_id,
            created_at=created_at,
            character=matches[0].character,
            cosine=matches[0].cosine,
            rank=0,
            gap=gap,
            appearance=appearance,
            embedder_name=self.embedder.name,
        )
        for rank, match in enumerate(matches[1:4], start=1):
            payload["alternatives"].append(
                {
                    "id": match.character.id,
                    "name": match.character.name,
                    "universe": match.character.universe,
                    "category_label": match.character.category_label,
                    "image_url": f"/api/characters/{match.character.id}/image",
                    "similarity": result_payload_score(match.cosine, rank),
                }
            )
        return payload


def result_payload_score(cosine: float, rank: int) -> int:
    from app.engines.narrative import entertainment_score

    return entertainment_score(cosine, rank)


engine = MultiverseEngine()
