"""Fetch real character images from Wikipedia REST summaries (resumable).

Usage: PYTHONPATH=. python scripts/fetch_character_photos.py

Sources are Wikipedia article lead images (Wikimedia Commons and Wikipedia's
non-free `en` namespace). Source pages are recorded in photo_index.json for
attribution. Non-free stills are used here for a non-commercial demo only.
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
DATA = settings.seed_path.parent
OUT_DIR = DATA / "character_images"
INDEX_FILE = DATA / "photo_index.json"
CACHE_FILE = DATA / "summary_cache.json"
MAX_BYTES = 4 * 1024 * 1024


def load_cache() -> dict[str, dict]:
    cache: dict[str, dict] = {}
    if CACHE_FILE.exists():
        cache.update(json.loads(CACHE_FILE.read_text(encoding="utf-8")))
    if INDEX_FILE.exists():
        for record in json.loads(INDEX_FILE.read_text(encoding="utf-8")):
            cache.setdefault(
                record["name"],
                {"thumbnail": record.get("thumbnail", ""), "source": record.get("source", "https://en.wikipedia.org")},
            )
    return cache


def save_cache(cache: dict[str, dict]) -> None:
    CACHE_FILE.write_text(json.dumps(cache), encoding="utf-8")


def fetch_one(name: str) -> tuple[str, dict] | None:
    session = requests.Session()
    session.headers.update(UA)
    url = SUMMARY + requests.utils.quote(name.replace(" ", "_"), safe="")
    for attempt in range(2):
        try:
            response = session.get(url, timeout=20)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            data = response.json()
            thumb = (data.get("thumbnail") or {}).get("source")
            if not thumb:
                return None
            source = data.get("content_urls", {}).get("desktop", {}).get("page", "https://en.wikipedia.org")
            return name, {"thumbnail": thumb, "source": source}
        except Exception:  # noqa: BLE001
            time.sleep(0.6 * (attempt + 1))
    return None


def download(item: tuple[str, dict]) -> tuple[str, dict, bytes] | None:
    name, meta = item
    try:
        response = requests.get(meta["thumbnail"], headers=UA, timeout=20)
        response.raise_for_status()
        if len(response.content) > MAX_BYTES:
            return None
        image = Image.open(io.BytesIO(response.content)).convert("RGB")
        if image.width < 80 or image.height < 80:
            return None
        return name, meta, response.content
    except Exception:  # noqa: BLE001
        return None


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    catalog = load_catalog(settings.seed_path)
    names = [character.name for character in catalog.characters]
    cache = load_cache()
    pending = [name for name in names if name not in cache]
    print(f"{len(cache)} cached, fetching {len(pending)} summaries...", flush=True)

    with ThreadPoolExecutor(max_workers=5) as pool:
        futures = {pool.submit(fetch_one, name): name for name in pending}
        for number, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            if result:
                cache[result[0]] = result[1]
            if number % 100 == 0:
                save_cache(cache)
                print(f"  {number}/{len(pending)} summaries, {len(cache)} images cached", flush=True)
    save_cache(cache)

    by_name = {character.name: character for character in catalog.characters}
    found = [(name, meta) for name, meta in cache.items() if name in by_name and meta.get("thumbnail")]
    print(f"Downloading {len(found)} images...", flush=True)

    records: list[dict] = []
    with ThreadPoolExecutor(max_workers=8) as pool:
        futures = {pool.submit(download, item): item for item in found}
        for future in as_completed(futures):
            outcome = future.result()
            if outcome is None:
                continue
            name, meta, raw = outcome
            character = by_name[name]
            path = OUT_DIR / f"{character.id}.jpg"
            image = Image.open(io.BytesIO(raw)).convert("RGB")
            image.thumbnail((512, 512), Image.Resampling.LANCZOS)
            image.save(path, "JPEG", quality=86, optimize=True)
            records.append(
                {"id": character.id, "name": name, "file": path.name, "source": meta["source"], "thumbnail": meta["thumbnail"]}
            )
    records.sort(key=lambda record: record["id"])
    INDEX_FILE.write_text(json.dumps(records, indent=1), encoding="utf-8")
    print(f"Saved {len(records)} real character images to {OUT_DIR}")


if __name__ == "__main__":
    main()
