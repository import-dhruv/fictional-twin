"""Character metadata model and canonical category labels."""

from __future__ import annotations

from dataclasses import dataclass
from typing import FrozenSet

CATEGORY_LABELS: dict[str, str] = {
    "movie": "Movie",
    "bollywood": "Bollywood",
    "anime": "Anime",
    "manga": "Manga",
    "disney": "Disney / Pixar",
    "dreamworks": "DreamWorks",
    "cartoon": "Cartoon Network",
    "nickelodeon": "Nickelodeon",
    "tv": "TV Series",
    "netflix": "Netflix Original",
    "marvel": "Marvel",
    "dc": "DC Comics",
    "game": "Video Game",
    "nintendo": "Nintendo",
    "fantasy": "Fantasy Novel",
    "scifi": "Science Fiction",
    "horror": "Horror Fiction",
    "mystery": "Detective / Mystery",
    "literature": "Classic Literature",
    "mythology": "Mythology",
    "folklore": "Folklore",
    "fairytale": "Fairy Tale",
    "children": "Children's Story",
    "webseries": "Web Series",
    "webtoon": "Webtoon",
    "comics": "Graphic Novel",
    "indie": "Indie Animation / Game",
}

# Appearance controlled vocabulary (mirrors the seed dataset tags).
HAIR_COLORS: dict[str, tuple[int, int, int]] = {
    "black": (28, 26, 32),
    "darkbrown": (61, 41, 33),
    "brown": (105, 70, 45),
    "blonde": (224, 190, 112),
    "red": (179, 63, 42),
    "auburn": (139, 69, 40),
    "silver": (190, 194, 203),
    "white": (236, 235, 230),
    "purple": (128, 82, 190),
    "pink": (232, 125, 178),
    "blue": (70, 128, 205),
    "green": (82, 158, 116),
    "orange": (214, 132, 54),
    "bald": (0, 0, 0),
}

SKIN_COLORS: dict[str, tuple[int, int, int]] = {
    "fair": (247, 219, 198),
    "lightskin": (234, 194, 160),
    "tan": (205, 157, 112),
    "olive": (190, 156, 112),
    "brownskin": (150, 101, 70),
    "darkskin": (94, 60, 43),
}

HAIR_STYLES: frozenset[str] = frozenset(
    {
        "shorthair", "longhair", "messyhair", "spikyhair", "curlyhair",
        "wavyhair", "straighthair", "ponytail", "bun", "buzzcut", "bobcut",
        "mohawk", "slickedback", "braids", "bald",
    }
)

ACCESSORY_TAGS: frozenset[str] = frozenset(
    {
        "glasses", "sunglasses", "beard", "mustache", "facialhair", "hat",
        "cap", "crown", "hood", "helmet", "headphones", "mask", "scar",
        "freckles", "earrings", "necktie", "makeup",
    }
)

FLAVOR_TAGS: frozenset[str] = frozenset(
    {
        "hero", "villain", "antihero", "wizard", "witch", "knight",
        "princess", "prince", "king", "queen", "detective", "spy",
        "scientist", "artist", "musician", "athlete", "chef", "pirate",
        "ninja", "samurai", "robot", "alien", "monster", "vampire",
        "ghost", "demon", "angel", "god", "magician", "cowboy",
        "astronaut", "hacker", "student", "teacher", "doctor", "lawyer",
        "thief", "rebel", "mentor", "sidekick", "mascot", "animal",
        "dragon",
    }
)


@dataclass(frozen=True)
class Character:
    id: str
    name: str
    universe: str
    category: str
    franchise: str
    tags: FrozenSet[str]
    hair_color: str = "black"
    hair_style: str = "shorthair"
    skin: str = "lightskin"
    glasses: bool = False
    facial_hair: bool = False
    headwear: str = "none"
    child: bool = False
    elder: bool = False

    @property
    def category_label(self) -> str:
        return CATEGORY_LABELS.get(self.category, self.category.title())

    @property
    def primary_tag(self) -> str:
        for tag in ("wizard", "ninja", "villain", "hero", "detective", "robot", "princess", "knight", "pirate", "scientist", "vampire", "alien", "ghost", "dragon", "god"):
            if tag in self.tags:
                return tag
        return "legend"

    @property
    def display_tags(self) -> list[str]:
        return sorted(self.tags)


def first_tag(tags: FrozenSet[str], options: frozenset[str] | dict[str, object], default: str) -> str:
    for tag in tags:
        if tag in options:
            return tag
    return default


def slugify(value: str) -> str:
    import re
    import unicodedata

    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode("ascii")
    value = re.sub(r"[^a-zA-Z0-9]+", "-", value.lower()).strip("-")
    return value or "character"


def build_character(name: str, universe: str, category: str, franchise: str, tags_str: str) -> Character:
    """Build a Character from one PSV row, deriving display attributes from tags."""
    import hashlib

    tags = frozenset(t.strip().lower().replace(" ", "") for t in tags_str.split(",") if t.strip())
    hair_color = first_tag(tags, HAIR_COLORS, "darkbrown")
    hair_style = first_tag(tags, HAIR_STYLES, "shorthair")
    skin = first_tag(tags, SKIN_COLORS, "lightskin")

    digest = hashlib.sha256(f"{name}|{universe}".encode("utf-8")).hexdigest()
    if hair_color == "bald":
        hair_style = "bald"
    elif hair_style == "bald":
        hair_style = "shorthair"

    headwear = "none"
    for candidate in ("crown", "helmet", "hood", "cap", "hat", "headphones"):
        if candidate in tags:
            headwear = candidate
            break

    raw_id = f"{slugify(name)}-{slugify(universe)}-{digest[:6]}"
    return Character(
        id=raw_id,
        name=name.strip(),
        universe=universe.strip(),
        category=category.strip(),
        franchise=(franchise or universe).strip(),
        tags=tags,
        hair_color=hair_color,
        hair_style=hair_style,
        skin=skin,
        glasses=("glasses" in tags or "sunglasses" in tags),
        facial_hair=bool(tags & {"beard", "mustache", "facialhair"}),
        headwear=headwear,
        child=("child" in tags or "teen" in tags),
        elder=("elder" in tags),
    )
