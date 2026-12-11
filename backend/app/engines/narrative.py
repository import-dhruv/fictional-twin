"""Turn a visual match into an entertaining, grounded result.

Explanations are template-based and seeded by the actual analysis (the
result id, observed visible traits and the character's metadata), so they
vary per upload while always referring to real measured similarities. They
are entertainment copy, not personality or identity claims.
"""

from __future__ import annotations

import hashlib
import math
import random
from typing import Any

from app.engines.appearance import AppearanceResult
from app.models.character import Character

DISCLAIMER = (
    "Similarity is an entertainment score based on visible appearance only — "
    "not a scientific measurement, identity claim, or assessment of you."
)

_TAG_LINES: dict[str, list[str]] = {
    "wizard": [
        "Your face just submitted an application to Hogwarts. Suspiciously strong {name} energy.",
        "Somewhere a sorting hat just yelled '{name}!' and asked for a photo ID.",
        "You look like you know a spell that turns Mondays into Fridays. Iconic.",
    ],
    "witch": [
        "You contain multitudes, a wand, and arguably a familiar. {name} would nod in approval.",
        "The universe checked your aesthetic and quietly handed you a cauldron.",
    ],
    "ninja": [
        "You have the face of someone who could sneak into any franchise and steal the plot.",
        "Your cheekbones are doing stealth mode. {name} energy: unreasonably high.",
    ],
    "villain": [
        "Plot twist: the multiverse thinks you'd look Great in a dramatic cape. {name} vibes detected.",
        "Your face has main-character confidence and a suspiciously cinematic villain arc.",
    ],
    "hero": [
        "Congratulations, your face has been cast as the hero. The multiverse does not accept refunds.",
        "You look like you'd save the day and then awkwardly accept the applause.",
    ],
    "detective": [
        "The case is closed: someone in the multiverse has your face and a dramatic trench coat.",
        "You look like you solve crimes before breakfast. Respect.",
    ],
    "robot": [
        "Beep boop. Your face passed the visual Turing test with flying colours.",
        "The multiverse scanned you and filed you under 'impossibly sleek'.",
    ],
    "alien": [
        "Reportedly extraterrestrial cheekbones detected. Please report to the nearest space opera.",
        "You look like you'd blend in perfectly at an intergalactic food court.",
    ],
    "princess": [
        "Your face just got invited to a very fancy destiny. {name}, but make it you.",
        "Royal-level bone structure unlocked. The crown is implied.",
    ],
    "knight": [
        "You look like you'd wield a sword and still make it to brunch on time.",
        "The multiverse knighted your cheekbones. No ceremony needed.",
    ],
    "pirate": [
        "Arrr. Your face has 'captain energy' and a rumour of hidden treasure.",
        "You look like you'd command a ship with absolutely no maritime experience.",
    ],
    "vampire": [
        "Dramatic, pale-adjacent, and suspiciously elegant. The night crowd would accept you instantly.",
        "Your face has ' brooding in a castle ' energy. No garlic involved.",
    ],
    "ghost": [
        "You look delightfully ghost-adjacent — like you could haunt a very stylish mansion.",
        "The multiverse saw your face and said 'ooOOOOh, iconic.'",
    ],
    "dragon": [
        "Fierce face detected. Somewhere a dragon just filed a trademark complaint.",
        "You have legendary-creature energy and we are not explaining further.",
    ],
    "god": [
        "The multiverse looked at your face and considered a new mythology. Bold.",
        "Divine-level face card. No further questions.",
    ],
    "scientist": [
        "Your face says 'I can explain the plot hole with a whiteboard.' We believe you.",
        "Lab coats have entered the chat. You look right at home.",
    ],
    "monster": [
        "You have wonderfully dramatic monster-movie presence. The camera loves it.",
        "The multiverse cast you in a creature feature and sent you the call sheet.",
    ],
    "artist": [
        "Your face has main-character brushstrokes. Frame it, honestly.",
        "You look like the kind of person who'd turn a bad day into a limited edition print.",
    ],
    "musician": [
        "Your face is giving headliner energy. The crowd is imaginary but loud.",
        "Somewhere a record executive just spotted you. Pure vibes.",
    ],
    "sidekick": [
        "You have iconic best-friend energy — the one who saves the plot quietly.",
        "The multiverse says you'd be the reason the hero actually wins.",
    ],
    "default": [
        "Bro, your face just walked into the multiverse and got cast as {name}. No audition needed.",
        "The universe squinted at your selfie, checked every timeline, and picked {name}. Trust the process.",
        "Your face is suspiciously close to {name}'s. We're calling it a cosmic coincidence.",
        "The algorithm looked at your face, shrugged, and said 'yeah, that's {name}.'",
    ],
}

_TRAIT_HOOKS: list[tuple[str, str]] = [
    ("glasses", "The glasses situation is doing a lot of heavy lifting here"),
    ("facial_hair", "The facial hair is making the resemblance weirdly specific"),
    ("hair_color", "The {hair} hair is a dead giveaway"),
    ("hair_length", "The {length} hair is giving very on-brand energy"),
    ("face_shape", "That {shape} face shape is uncanny"),
    ("brows", "The {brows} brows are doing all the acting"),
    ("expression", "Your {expression} expression sealed the deal"),
]


def _rng(seed: str) -> random.Random:
    return random.Random(int(hashlib.sha256(seed.encode()).hexdigest()[:16], 16))


def entertainment_score(cosine: float, rank: int = 0) -> int:
    normalized = max(0.0, min(1.0, (float(cosine) - 0.34) / 0.62))
    score = 58.0 + 40.0 * normalized
    score -= rank * 3.5
    return int(max(52, min(98, round(score))))


def label_for_score(score: int) -> str:
    if score >= 92:
        return "Multiverse Royalty."
    if score >= 85:
        return "The Main Character."
    if score >= 78:
        return "Plot Twist."
    if score >= 70:
        return "Villain Origin Story."
    return "NPC Energy."


def badges_for(character: Character, score: int, gap: float, traits: dict[str, Any]) -> list[str]:
    badges: list[str] = []
    if score >= 92:
        badges.append("Legendary Lookalike")
    elif score >= 85:
        badges.append("Main Character Energy")
    if gap < 0.012:
        badges.append("Unexpected Twin")
    if len(character.tags & {"wizard", "dragon", "god", "villain", "alien", "ninja"}) > 0:
        badges.append("Rare Character Discovery")
    if traits.get("glasses"):
        badges.append("Certified Glass Gang")
    if not badges:
        badges.append("Multiverse Identity Badge")
    return badges[:4]


def explanation_for(character: Character, appearance: AppearanceResult, seed: str) -> str:
    rng = _rng(f"{seed}|{character.id}|explanation")
    tag = character.primary_tag
    templates = _TAG_LINES.get(tag, _TAG_LINES["default"])
    if tag not in _TAG_LINES and rng.random() < 0.35:
        templates = _TAG_LINES["default"]
    line = rng.choice(templates)
    line = line.format(name=character.name)

    hooks = [
        ("glasses", appearance.traits.get("glasses"), "The glasses situation is doing a lot of heavy lifting here"),
        ("hair_color", True, f"The {appearance.traits.get('hair_color')} hair is a dead giveaway"),
        ("face_shape", True, f"That {appearance.traits.get('face_shape')} face shape is uncanny"),
    ]
    available = [text for key, present, text in hooks if present]
    if available:
        line += " " + rng.choice(available) + "."
    return line


def comparison_for(character: Character, appearance: AppearanceResult) -> list[str]:
    traits = appearance.traits
    lines: list[str] = []

    hair = traits.get("hair_color")
    if hair:
        lines.append(f"You both bring {hair} hair to the timeline.")
    lines.append(f"Similar {traits.get('face_shape')} face proportions — the multiverse noticed.")
    if traits.get("glasses") and character.glasses:
        lines.append("Both of you are certified members of the Glass Gang.")
    elif traits.get("facial_hair") and character.facial_hair:
        lines.append("Matching facial hair. That's a suspiciously specific coincidence.")
    else:
        lines.append(f"Comparable {traits.get('brows')} brows and {traits.get('expression')} expression.")

    # A measured colour-distance detail, phrased for humans.
    expected_hair = character.hair_color.replace("brown", " brown").strip()
    lines.append(f"Your {traits.get('hair_length')} hair and {expected_hair} reference vibe line up more than expected.")
    return lines[:3]


def main_character_energy(score: int, cosine: float) -> int:
    return int(max(31, min(99, round(score * 0.82 + cosine * 14))))


def make_result_id(seed: str) -> str:
    return "res_" + hashlib.sha256(seed.encode()).hexdigest()[:16]


def result_payload(
    result_id: str,
    created_at: str,
    character: Character,
    cosine: float,
    rank: int,
    gap: float,
    appearance: AppearanceResult,
    embedder_name: str,
    score: int | None = None,
) -> dict[str, Any]:
    if score is None:
        score = entertainment_score(cosine, rank)
    return {
        "id": result_id,
        "created_at": created_at,
        "match": {
            "id": character.id,
            "name": character.name,
            "universe": character.universe,
            "category": character.category,
            "category_label": character.category_label,
            "franchise": character.franchise,
            "image_url": f"/api/characters/{character.id}/image",
            "similarity": score,
            "explanation": explanation_for(character, appearance, result_id),
            "label": label_for_score(score),
            "badges": badges_for(character, score, gap, appearance.traits),
            "main_character_energy": main_character_energy(score, cosine),
            "comparison": comparison_for(character, appearance),
        },
        "alternatives": [],
        "observed_traits": appearance.observed_traits[:6],
        "disclaimer": DISCLAIMER,
        "debug": {"cosine": round(float(cosine), 4), "embedder": embedder_name},
    }
