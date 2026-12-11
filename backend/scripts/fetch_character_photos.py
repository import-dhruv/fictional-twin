"""Fetch real character images from Wikipedia REST summaries.

Sources are Wikipedia article lead images (Wikimedia Commons and, for
non-free character stills, Wikipedia's `en` namespace). Source pages are
recorded in photo_index.json for attribution. Use of non-free stills here is
for a non-commercial demonstration; review licences before commercial use.

Usage: PYTHONPATH=. python scripts/fetch_character_photos.py
"""

from __future__ import annotations

import io
import json
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

import requests
from PIL import Image

from app.core.config import settings
from app.data.loader import load_catalog

UA = {"User-Agent": "FictionalTwinDemo/1.0 (educational demo)"}
SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary/"
OUT_DIR = settings.seed_path.parent / "character_images"
INDEX_FILE = settings.seed_path.parent / "photo_index.json"
MAX_BYTES = 4 * 1024 * 1024


def fetch_one(name: str) -> tuple[str, str, str] | None:
    session = requests.Session()
    session.headers.update(UA)
    url = SUMMARY + requests.utils.quote(name.replace(" ", "_"), safe="")
    for attempt in range(4):
        try:
            response = session.get(url, timeout=30)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            thumb = (data.get("thumbnail") or {}).get("source")
            if not thumb:
                return None
            source_page = data.get("content_urls", {}).get("desktop", {}).get("page", "https://en.wikipedia.org")
            return name, thumb, source_page
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (attempt + 1))
    return None


def download(item: tuple[str, str, str]) -> tuple[str, str, str, bytes] | None:
    name, thumb, source_page = item
    session = requests.Session()
    session.headers.update(UA)
    try:
        response = session.get(thumb, timeout=30)
        response.raise_for_status()
        if len(response.content) > MAX_BYTES:
            return None
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
        if image.width < 80 or image.height < 80:
            return None
        return name, source_page, thumb, response.content
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog(settings.seed_path)
    names = [c.name for c in catalog.characters]
    print(f"Fetching {len(names)} Wikipedia summaries...", flush=True)
    found: list[tuple[str, str, str]] = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(fetch_one, name): name for name in names}
        for number, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            if result:
                found.append(result)
            if number % 250 == 0:
                print(f"  {number}/{len(names)} summaries, {len(found)} images", flush=True)
    print(f"Downloading {len(found)} images...", flush=True)

    by_name = {c.name: c for c in catalog.characters}
    records: list[dict] = []
    with ThreadPoolExecutor(max_workers=10) as pool:
        futures = {pool.submit(download, item): item for item in found}
        for future in as_completed(futures):
            outcome = future.result()
            if outcome is None:
                continue
            name, source_page, thumb, raw = outcome
            character = by_name.get(name)
            if character is None:
                continue
            path = OUT_DIR / f"{character.id}.jpg"
            image = Image.open(io.BytesIO(raw)).convert("RGB")
            image.thumbnail((512, 512), Image.Resampling.LANCZOS)
            image.save(path, "JPEG", quality=86, optimize=True)
            records.append(
                {
                    "id": character.id,
                    "name": character.name,
                    "file": path.name,
                    "source": source_page,
                    "thumbnail": thumb,
                }
            )
    records.sort(key=lambda record: record["id"])
    INDEX_FILE.write_text(json.dumps(records, indent=1), encoding="utf-8")
    print(f"Saved {len(records)} real character images to {OUT_DIR}")


if __name__ == "__main__":
    main()
