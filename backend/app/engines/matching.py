"""The multiverse matching engine: character index, similarity search, results.

Two real visual signals are combined:

* Face-to-face similarity — YuNet detects the face and SFace embeds it; the
  query face is compared against SFace embeddings of actual character images.
* Appearance similarity — the offline appearance embedder compares face
  colour/shape statistics against all characters, including animation and
  characters without a usable face photo.

Face matches are preferred when available; appearance matches fill remaining
slots so animated and illustration-only characters remain discoverable.
"""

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
from app.engines.narrative import entertainment_score, label_for_score, make_result_id, result_payload
from app.engines.portrait import render_portrait
from app.engines.vectorstore import InMemoryIndex, VectorIndex, build_index
from app.models.character import Character

logger = logging.getLogger("fictional_twin.matching")


class Match:
    __slots__ = ("character", "cosine", "source")

    def __init__(self, character: Character, cosine: float, source: str = "appearance") -> None:
        self.character = character
        self.cosine = float(cosine)
        self.source = source


def face_entertainment_score(cosine: float, rank: int = 0) -> int:
    """Map SFace cosine distance to an entertainment-only percentage."""
    normalized = max(0.0, min(1.0, (float(cosine) - 0.18) / 0.45))
    score = 60.0 + 38.0 * normalized - rank * 3.5
    return int(max(55, min(98, round(score))))


class MultiverseEngine:
    """Builds reference indexes once and serves similarity searches."""

    def __init__(self) -> None:
        self.catalog: CharacterCatalog | None = None
        self.embedder: Embedder = build_embedder()
        self.index: VectorIndex | None = None
        self.face_index: InMemoryIndex | None = None
        self.face_ids: set[str] = set()
        self.photo_ids: set[str] = set()
        self.photo_files: dict[str, str] = {}
        self.photo_sources: dict[str, str] = {}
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

                photo_file = data_dir / "photo_index.json"
                if photo_file.exists():
                    records = json.loads(photo_file.read_text(encoding="utf-8"))
                    self.photo_ids = {record["id"] for record in records}
                    self.photo_files = {record["id"]: record["file"] for record in records}
                    self.photo_sources = {record["id"]: record["source"] for record in records}

                # --- Appearance reference index (all characters) -------------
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
                            logger.info("Loaded precomputed appearance matrix (%d vectors)", len(ids))
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Ignoring stale appearance cache: %s", exc)

                if raw is None:
                    vectors = [self.embedder.embed_reference(render_portrait(c)) for c in self.catalog.characters]
                    ids = [c.id for c in self.catalog.characters]
                    raw = np.stack(vectors)
                self._mean = raw.mean(axis=0)
                self._std = raw.std(axis=0) + 1e-6
                self.index = build_index(ids, (raw - self._mean) / self._std, settings.database_url or None)

                # --- Real face index (characters with a detectable face) -----
                face_file = data_dir / "face_index.npy"
                face_ids_file = data_dir / "face_ids.json"
                if face_file.exists() and face_ids_file.exists():
                    try:
                        face_vectors = np.load(face_file)
                        face_ids = json.loads(face_ids_file.read_text(encoding="utf-8"))
                        self.face_ids = set(face_ids)
                        self.face_index = InMemoryIndex(face_ids, face_vectors)
                        logger.info("Loaded real face index (%d faces)", len(face_ids))
                    except Exception as exc:  # noqa: BLE001
                        logger.warning("Could not load face index: %s", exc)

                self.ready = True
                self.error = None
                logger.info(
                    "Multiverse index ready: %d appearance vectors, %d face vectors, %d photos",
                    len(ids), len(self.face_ids), len(self.photo_ids),
                )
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
        return [Match(character, hit.score) for hit in hits if (character := self.catalog.get(hit.id)) is not None]

    def search_faces(self, embedding: np.ndarray, k: int | None = None) -> list[Match]:
        if not self.ready or self.face_index is None or self.catalog is None:
            return []
        hits = self.face_index.search(embedding, k or settings.top_k)
        return [Match(character, hit.score, "face") for hit in hits if (character := self.catalog.get(hit.id)) is not None]

    def image_kind(self, character_id: str) -> str:
        return "photo" if character_id in self.photo_ids else "illustration"

    def build_result(self, appearance: AppearanceResult, seed: str, face_embedding: np.ndarray | None = None) -> dict:
        wanted = settings.top_k
        face_matches = self.search_faces(face_embedding, k=wanted) if face_embedding is not None else []
        appearance_matches = self.search(appearance, k=wanted * 2)

        matches: list[Match] = list(face_matches)
        seen = {match.character.id for match in matches}
        for match in appearance_matches:
            if match.character.id in seen:
                continue
            matches.append(match)
            seen.add(match.character.id)
            if len(matches) >= wanted:
                break
        if not matches:
            raise RuntimeError("No characters available to compare.")

        created_at = datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")
        result_id = make_result_id(seed)
        gap = max(0.0, matches[0].cosine - (matches[1].cosine if len(matches) > 1 else 0.0))

        def score_for(match: Match, rank: int) -> int:
            return face_entertainment_score(match.cosine, rank) if match.source == "face" else entertainment_score(match.cosine, rank)

        top = matches[0]
        payload = result_payload(
            result_id=result_id,
            created_at=created_at,
            character=top.character,
            cosine=top.cosine,
            rank=0,
            gap=gap,
            appearance=appearance,
            embedder_name=self.embedder.name,
            score=score_for(top, 0),
        )
        payload["match"]["image_kind"] = self.image_kind(top.character.id)
        payload["match"]["match_basis"] = top.source
        payload["debug"]["face_model"] = "sface" if face_matches else "unavailable"

        for rank, match in enumerate(matches[1:4], start=1):
            payload["alternatives"].append(
                {
                    "id": match.character.id,
                    "name": match.character.name,
                    "universe": match.character.universe,
                    "category_label": match.character.category_label,
                    "image_url": f"/api/characters/{match.character.id}/image",
                    "image_kind": self.image_kind(match.character.id),
                    "match_basis": match.source,
                    "similarity": score_for(match, rank),
                }
            )
        return payload


engine = MultiverseEngine()
