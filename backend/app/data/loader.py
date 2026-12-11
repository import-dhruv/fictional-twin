"""Load and validate the expandable character seed catalog.

The catalog is a pipe-delimited text file so new characters can be added by
editing data only — no code changes required. Format:

    Name|Universe|Category|Franchise|tag1,tag2,tag3
"""

from __future__ import annotations

from collections import Counter
from pathlib import Path

from app.models.character import CATEGORY_LABELS, Character, build_character


class CharacterCatalog:
    def __init__(self, characters: list[Character]) -> None:
        self.characters: tuple[Character, ...] = tuple(characters)
        self._by_id = {c.id: c for c in characters}

    def get(self, character_id: str) -> Character | None:
        return self._by_id.get(character_id)

    def category_counts(self) -> list[dict[str, object]]:
        counts = Counter(c.category for c in self.characters)
        return [
            {"key": key, "label": CATEGORY_LABELS.get(key, key.title()), "count": count}
            for key, count in sorted(counts.items(), key=lambda kv: (-kv[1], kv[0]))
            if key in CATEGORY_LABELS
        ]

    @property
    def universes(self) -> int:
        return len({c.universe for c in self.characters})

    def sample(self, limit: int = 8) -> list[Character]:
        """Pick a visually varied sample: one character per category, round-robin."""
        by_category: dict[str, list[Character]] = {}
        for character in self.characters:
            by_category.setdefault(character.category, []).append(character)
        keys = list(by_category)
        result: list[Character] = []
        index = 0
        while len(result) < min(limit, len(self.characters)):
            added = False
            for key in keys:
                pool = by_category[key]
                if index < len(pool):
                    result.append(pool[index])
                    added = True
                    if len(result) >= limit:
                        break
            if not added:
                break
            index += 1
        return result

    def __len__(self) -> int:
        return len(self.characters)


def load_catalog(path: Path) -> CharacterCatalog:
    if not path.exists():
        raise FileNotFoundError(f"Character seed file missing: {path}")

    characters: list[Character] = []
    seen: set[str] = set()
    issues: list[str] = []

    for line_number, raw_line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split("|")
        if len(parts) != 5:
            issues.append(f"line {line_number}: expected 5 fields, got {len(parts)}")
            continue
        name, universe, category, franchise, tags = (part.strip() for part in parts)
        if not name or not universe or not tags:
            issues.append(f"line {line_number}: empty required field")
            continue
        if category not in CATEGORY_LABELS:
            issues.append(f"line {line_number}: unknown category '{category}'")
            continue

        character = build_character(name, universe, category, franchise, tags)
        if character.id in seen:
            issues.append(f"line {line_number}: duplicate id {character.id}")
            continue
        seen.add(character.id)
        characters.append(character)

    if not characters:
        raise ValueError(f"No usable characters found in {path}. Issues: {issues[:5]}")

    return CharacterCatalog(characters)
