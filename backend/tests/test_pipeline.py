"""Unit + integration checks for the real visual matching pipeline."""

from __future__ import annotations

import io
import time

import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.core.config import settings
from app.data.loader import load_catalog
from app.engines.appearance import crop_face, decode_image, detect_face, extract_appearance
from app.engines.matching import engine
from app.engines.narrative import DISCLAIMER, entertainment_score, label_for_score
from app.engines.portrait import FACE_BOX, render_portrait
from app.engines.vectorstore import InMemoryIndex
from app.main import app


@pytest.fixture(scope="module")
def catalog():
    path = settings.seed_path if settings.seed_path.exists() else settings.seed_path.with_name("characters_fallback.psv")
    return load_catalog(path)


def test_catalog_integrity(catalog):
    assert len(catalog) > 50
    assert len({c.id for c in catalog.characters}) == len(catalog)
    assert all(c.category for c in catalog.characters)
    assert catalog.universes > 10


def test_portraits_are_deterministic_and_distinct(catalog):
    first, second = catalog.characters[0], catalog.characters[1]
    assert render_portrait(first).size == (512, 512)
    assert np.array_equal(np.asarray(render_portrait(first)), np.asarray(render_portrait(first)))
    assert not np.array_equal(np.asarray(render_portrait(first)), np.asarray(render_portrait(second)))


def test_appearance_embedding(catalog):
    crop = render_portrait(catalog.characters[0]).crop(FACE_BOX).resize((128, 128))
    result = extract_appearance(crop)
    assert result.vector.shape == (44,)
    assert abs(float(np.linalg.norm(result.vector)) - 1.0) < 1e-4
    assert {"hair_color", "skin_tone", "face_shape", "glasses"} <= result.traits.keys()
    assert len(result.observed_traits) >= 4


def test_vector_search_finds_self(catalog):
    vectors = []
    for character in catalog.characters[:40]:
        crop = render_portrait(character).crop(FACE_BOX).resize((128, 128))
        vectors.append(extract_appearance(crop).vector)
    raw = np.stack(vectors)
    index = InMemoryIndex([c.id for c in catalog.characters[:40]], (raw - raw.mean(0)) / (raw.std(0) + 1e-6))
    subject = catalog.characters[0]
    crop = render_portrait(subject).crop(FACE_BOX).resize((128, 128))
    query = extract_appearance(crop).vector
    hits = index.search((query - raw.mean(0)) / (raw.std(0) + 1e-6), 3)
    assert hits[0].id == subject.id
    assert hits[0].score >= hits[1].score


def test_entertainment_score_and_labels():
    assert 52 <= entertainment_score(0.2) <= 98
    assert entertainment_score(0.95) > entertainment_score(0.6)
    assert label_for_score(96) == "Multiverse Royalty."
    assert label_for_score(72) == "Villain Origin Story."


def test_real_face_matching(catalog):
    """If a real-face index exists, an image of a character must match itself."""
    engine.initialize()
    if engine.face_index is None or not engine.face_ids:
        pytest.skip("No real-face index built yet")
    from app.engines.face import face_engine

    data_dir = settings.seed_path.parent
    character_id = sorted(engine.face_ids)[0]
    record = next(
        (r for r in __import__("json").loads((data_dir / "photo_index.json").read_text()) if r["id"] == character_id),
        None,
    )
    if record is None or face_engine.embed(Image.open(data_dir / "character_images" / record["file"])) is None:
        pytest.skip("Stored face image is no longer available")
    embedding = face_engine.embed(Image.open(data_dir / "character_images" / record["file"]))
    hits = engine.search_faces(embedding, k=4)
    assert hits
    assert any(hit.character.id == character_id for hit in hits)


def test_api_end_to_end(catalog):
    """Upload an image -> poll a real job -> receive a grounded result."""
    engine.initialize()
    assert engine.ready, engine.error

    subject = next((c for c in catalog.characters if c.name == "Harry Potter"), catalog.characters[0])
    buffer = io.BytesIO()
    render_portrait(subject).save(buffer, format="PNG")

    with TestClient(app) as client:
        assert client.get("/api/health").json()["index_ready"] is True
        assert len(client.get("/api/categories").json()["categories"]) > 0

        image = client.get(f"/api/characters/{subject.id}/image")
        assert image.status_code == 200
        assert image.headers["content-type"] in {"image/png", "image/jpeg"}
        size = Image.open(io.BytesIO(image.content)).size
        assert size[0] > 80 and size[1] > 80

        upload = client.post(
            "/api/analyze",
            files={"file": ("selfie.png", buffer.getvalue(), "image/png")},
        )
        assert upload.status_code == 202, upload.text
        job_id = upload.json()["job_id"]

        deadline = time.monotonic() + 60
        while True:
            status = client.get(f"/api/analyze/{job_id}").json()
            if status["status"] in {"complete", "failed"}:
                break
            assert 0 <= status["progress"] <= 100
            assert status["stage"]
            assert time.monotonic() < deadline, "analysis timed out"
            time.sleep(0.2)

        assert status["status"] == "complete", status
        result = status["result"]
        assert result["id"].startswith("res_")
        assert result["match"]["name"]
        assert 52 <= result["match"]["similarity"] <= 98
        assert len(result["alternatives"]) == 3
        assert all(52 <= alt["similarity"] <= 98 for alt in result["alternatives"])
        assert len(result["match"]["comparison"]) == 3
        assert result["match"]["explanation"]
        assert result["disclaimer"] == DISCLAIMER
        assert result["observed_traits"]
        assert client.get("/api/analyze/does-not-exist").status_code == 404


def test_invalid_upload_rejected():
    with TestClient(app) as client:
        response = client.post("/api/analyze", files={"file": ("bad.txt", b"not an image", "text/plain")})
        assert response.status_code == 400
