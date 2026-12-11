"""Pluggable image embedding backends.

`appearance-v1` (default) is dependency-light and works offline.
`clip-*` optionally uses OpenCLIP when torch/open_clip and weights are
available; otherwise the factory falls back safely with a logged warning.
Both backends embed uploaded face crops and generated reference portraits
into the same vector space.
"""

from __future__ import annotations

import logging
from typing import Protocol

import numpy as np
from PIL import Image

from app.core.config import settings
from app.engines.appearance import AppearanceResult, crop_face, detect_face, extract_appearance
from app.engines.portrait import FACE_BOX

logger = logging.getLogger("fictional_twin.embeddings")


class Embedder(Protocol):
    name: str
    dimension: int

    def embed_face(self, image: Image.Image) -> np.ndarray: ...

    def embed_reference(self, image: Image.Image) -> np.ndarray: ...


class AppearanceEmbedder:
    """Default offline appearance-feature embedder."""

    name = "appearance-v1"
    dimension = 44

    def embed_face(self, image: Image.Image) -> np.ndarray:
        return extract_appearance(image).vector

    def embed_reference(self, image: Image.Image) -> np.ndarray:
        # Run the very same detector/alignment used for uploads so selfie and
        # reference vectors live in comparable crops. FACE_BOX is the fallback.
        box = detect_face(image) or FACE_BOX
        return extract_appearance(crop_face(image, box)).vector

    def appearance(self, image: Image.Image) -> AppearanceResult:
        return extract_appearance(image)


class ClipEmbedder:
    """Optional neural image embedding via OpenCLIP (self-contained loader)."""

    def __init__(self, model_name: str, pretrained: str) -> None:
        import torch  # type: ignore[import-not-found]
        import open_clip  # type: ignore[import-not-found]

        self._torch = torch
        self.name = f"clip-{model_name}"
        self._model, _, self._preprocess = open_clip.create_model_and_transforms(model_name, pretrained=pretrained)
        self._model.eval()
        self.dimension = int(self._model.visual.output_dim)

    def _embed(self, image: Image.Image) -> np.ndarray:
        tensor = self._preprocess(image.convert("RGB")).unsqueeze(0)
        with self._torch.no_grad():
            features = self._model.encode_image(tensor)
            features = features / features.norm(dim=-1, keepdim=True)
        return features.numpy().ravel().astype(np.float32)

    def embed_face(self, image: Image.Image) -> np.ndarray:
        return self._embed(image)

    def embed_reference(self, image: Image.Image) -> np.ndarray:
        return self._embed(image)


def build_embedder() -> Embedder:
    backend = settings.embedding_backend
    if backend.startswith("clip"):
        try:
            return ClipEmbedder(settings.clip_model, settings.clip_pretrained)
        except Exception as exc:  # noqa: BLE001 - optional dependency
            logger.warning("CLIP backend unavailable (%s); using %s instead.", exc, AppearanceEmbedder.name)
    return AppearanceEmbedder()
