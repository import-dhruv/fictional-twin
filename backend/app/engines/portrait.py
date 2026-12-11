"""Deterministic, original stylized character portraits.

These illustrations are generated from character metadata (hair, skin,
accessories, archetype) with Pillow. They are NOT copyrighted stills or
scraped photographs. Because we control the exact face bounding box, the
same appearance embedder used on a selfie can be applied to a reference
portrait, keeping the comparison meaningful.
"""

from __future__ import annotations

import hashlib
import random
from functools import lru_cache

from PIL import Image, ImageDraw, ImageFilter

from app.models.character import HAIR_COLORS, SKIN_COLORS, Character

SIZE = 512
SCALE = 1
CANVAS = SIZE * SCALE

# The exact face crop, in final-image coordinates. Used by the embedder.
FACE_BOX = (138, 116, 374, 404)

CATEGORY_TONES: dict[str, tuple[tuple[int, int, int], tuple[int, int, int]]] = {
    "anime": ((88, 44, 180), (255, 116, 196)),
    "manga": ((36, 28, 64), (154, 120, 255)),
    "marvel": ((160, 30, 52), (255, 176, 74)),
    "dc": ((18, 52, 128), (78, 196, 255)),
    "movie": ((28, 28, 58), (255, 138, 92)),
    "bollywood": ((120, 24, 96), (255, 196, 92)),
    "disney": ((36, 96, 190), (255, 196, 110)),
    "dreamworks": ((14, 110, 132), (166, 240, 196)),
    "cartoon": ((188, 92, 24), (255, 226, 104)),
    "nickelodeon": ((196, 88, 156), (255, 224, 122)),
    "tv": ((58, 40, 128), (148, 224, 255)),
    "netflix": ((118, 16, 32), (255, 92, 110)),
    "game": ((24, 92, 92), (158, 255, 186)),
    "nintendo": ((196, 42, 58), (255, 218, 110)),
    "fantasy": ((56, 32, 128), (182, 138, 255)),
    "scifi": ((12, 46, 84), (88, 214, 255)),
    "horror": ((28, 20, 36), (152, 68, 168)),
    "mystery": ((30, 54, 68), (140, 200, 210)),
    "literature": ((76, 52, 34), (222, 184, 126)),
    "mythology": ((108, 66, 12), (255, 204, 92)),
    "folklore": ((64, 92, 42), (200, 232, 128)),
    "fairytale": ((126, 52, 148), (255, 186, 222)),
    "children": ((44, 132, 152), (255, 228, 130)),
    "webseries": ((96, 30, 130), (255, 132, 220)),
    "webtoon": ((46, 122, 156), (190, 250, 230)),
    "comics": ((136, 36, 40), (255, 186, 120)),
    "indie": ((72, 76, 40), (212, 236, 140)),
}


def _mix(a: tuple[int, int, int], b: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _shade(color: tuple[int, int, int], amount: float) -> tuple[int, int, int]:
    target = (0, 0, 0) if amount < 0 else (255, 255, 255)
    return _mix(color, target, abs(amount))


def _scaled(box: tuple[int, ...]) -> tuple[int, ...]:
    return tuple(int(v * SCALE) for v in box)


def _seed(character: Character) -> int:
    return int(hashlib.sha256(character.id.encode()).hexdigest()[:12], 16)


@lru_cache(maxsize=64)
def _background(category: str) -> Image.Image:
    """Gradient + glow cached per category (rendering thousands is cheap)."""
    top, bottom = CATEGORY_TONES.get(category, ((28, 20, 64), (188, 120, 255)))
    strip = Image.new("RGB", (1, CANVAS))
    pixels = strip.load()
    for y in range(CANVAS):
        pixels[0, y] = _mix(_shade(top, -0.28), _shade(bottom, -0.42), y / CANVAS)
    base = strip.resize((CANVAS, CANVAS), Image.Resampling.BICUBIC).convert("RGBA")

    glow = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    gd.ellipse(_scaled((96, 70, 416, 470)), fill=(*bottom, 110))
    glow = glow.filter(ImageFilter.GaussianBlur(60 * SCALE // 2))
    base.alpha_composite(glow)
    return base


def _draw_background(draw: ImageDraw.ImageDraw, character: Character, rng: random.Random) -> None:
    top, bottom = CATEGORY_TONES.get(character.category, ((28, 20, 64), (188, 120, 255)))

    # Floating sparkles / confetti.
    for _ in range(26):
        x = rng.randint(20, 490) * SCALE
        y = rng.randint(20, 500) * SCALE
        r = rng.randint(2, 6) * SCALE
        alpha = rng.randint(60, 180)
        dot = (*_shade(bottom, 0.35), alpha)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=dot)


def _draw_hair_back(draw: ImageDraw.ImageDraw, character: Character, hair: tuple[int, int, int]) -> None:
    style = character.hair_style
    dark = _shade(hair, -0.22)
    if style == "bald":
        return
    if style in {"longhair", "wavyhair", "curlyhair", "braids"}:
        draw.ellipse(_scaled((104, 92, 408, 470)), fill=dark)
        if style == "curlyhair":
            for cx, cy in [(118, 190), (140, 300), (380, 240), (396, 350), (150, 420), (370, 430)]:
                r = 34
                draw.ellipse(_scaled((cx - r, cy - r, cx + r, cy + r)), fill=hair)
        if style == "braids":
            for offset in (116, 392):
                draw.rounded_rectangle(_scaled((offset - 14, 250, offset + 14, 470)), radius=14 * SCALE, fill=dark)
    elif style == "ponytail":
        draw.ellipse(_scaled((130, 96, 380, 300)), fill=dark)
        draw.ellipse(_scaled((380, 230, 450, 380)), fill=hair)
    elif style == "bun":
        draw.ellipse(_scaled((132, 96, 378, 300)), fill=dark)
        draw.ellipse(_scaled((214, 44, 300, 128)), fill=hair)
    elif style == "bobcut":
        draw.ellipse(_scaled((120, 94, 392, 356)), fill=dark)
    elif style in {"mohawk"}:
        draw.rectangle(_scaled((236, 52, 276, 130)), fill=hair)


def _draw_face(draw: ImageDraw.ImageDraw, character: Character, skin: tuple[int, int, int], rng: random.Random) -> None:
    shadow = _shade(skin, -0.12)
    # Ears.
    for x in (140, 358):
        draw.ellipse(_scaled((x - 11, 250, x + 11, 298)), fill=shadow)
        draw.ellipse(_scaled((x - 5, 258, x + 5, 290)), fill=_shade(skin, -0.05))
    # Neck.
    draw.rounded_rectangle(_scaled((218, 360, 294, 446)), radius=18 * SCALE, fill=shadow)
    # Face with a slightly tapered jaw.
    draw.ellipse(_scaled(FACE_BOX), fill=skin)
    draw.polygon(
        [_scaled((148, 300)), _scaled((364, 300)), _scaled((330, 396)), _scaled((256, 414)), _scaled((182, 396))],
        fill=skin,
    )

    # Eyes.
    eye_y = 258
    for cx in (206, 306):
        draw.ellipse(_scaled((cx - 22, eye_y - 12, cx + 22, eye_y + 12)), fill=(250, 250, 252))
        iris = (74, 116, 196) if "blue" in character.tags else (108, 156, 96) if "green" in character.tags else (86, 64, 48)
        draw.ellipse(_scaled((cx - 10, eye_y - 10, cx + 10, eye_y + 10)), fill=iris)
        draw.ellipse(_scaled((cx - 5, eye_y - 6, cx + 5, eye_y + 6)), fill=(24, 20, 28))
        draw.ellipse(_scaled((cx - 6, eye_y - 8, cx - 2, eye_y - 4)), fill=(255, 255, 255))
        draw.arc(_scaled((cx - 23, eye_y - 15, cx + 23, eye_y + 11)), 195, 345, fill=_shade(skin, -0.4), width=3 * SCALE)
        # Brow.
        brow_color = (58, 42, 36)
        draw.arc(_scaled((cx - 24, eye_y - 40, cx + 24, eye_y - 18)), 200, 340, fill=brow_color, width=7 * SCALE)

    # Nose.
    draw.line([_scaled((256, 272)), _scaled((250, 314)), _scaled((264, 316))], fill=_shade(skin, -0.2), width=3 * SCALE, joint="curve")

    # Mouth.
    smile = rng.random() > 0.35
    if smile:
        draw.arc(_scaled((226, 330, 286, 366)), 20, 160, fill=(112, 48, 56), width=5 * SCALE)
    else:
        draw.line([_scaled((234, 352)), _scaled((278, 352))], fill=(112, 48, 56), width=5 * SCALE)

    if "freckles" in character.tags:
        for cx, cy in [(190, 300), (204, 308), (318, 298), (330, 306), (212, 296)]:
            draw.ellipse(_scaled((cx - 2, cy - 2, cx + 2, cy + 2)), fill=_shade(skin, -0.28))
    if "scar" in character.tags:
        draw.line([_scaled((312, 282)), _scaled((324, 236))], fill=_shade(skin, -0.35), width=4 * SCALE)


def _draw_hair_front(draw: ImageDraw.ImageDraw, character: Character, hair: tuple[int, int, int]) -> None:
    style = character.hair_style
    if style == "bald":
        return
    light = _shade(hair, 0.12)
    if style in {"shorthair", "messyhair", "spikyhair", "buzzcut", "slickedback", "mohawk"}:
        draw.pieslice(_scaled((132, 96, 380, 268)), 180, 360, fill=hair)
        if style == "messyhair":
            for x in (168, 208, 250, 292, 332):
                h = 30 + (x % 17)
                draw.polygon([_scaled((x - 18, 150)), _scaled((x, 150 - h)), _scaled((x + 18, 150))], fill=light)
        if style == "spikyhair":
            for x in (158, 200, 244, 288, 332, 366):
                draw.polygon([_scaled((x - 20, 142)), _scaled((x, 88)), _scaled((x + 20, 142))], fill=hair)
        if style == "buzzcut":
            draw.pieslice(_scaled((146, 116, 366, 224)), 180, 360, fill=light)
        if style == "mohawk":
            draw.polygon([_scaled((224, 60)), _scaled((256, 40)), _scaled((288, 60)), _scaled((276, 176)), _scaled((236, 176))], fill=hair)
        if style == "slickedback":
            draw.pieslice(_scaled((138, 104, 374, 240)), 180, 350, fill=light)
    elif style in {"longhair", "wavyhair", "curlyhair", "bobcut", "braids"}:
        draw.pieslice(_scaled((126, 92, 386, 300)), 180, 360, fill=hair)
        draw.polygon([_scaled((132, 150)), _scaled((176, 140)), _scaled((164, 236)), _scaled((138, 210))], fill=hair)
        draw.polygon([_scaled((380, 150)), _scaled((336, 140)), _scaled((348, 236)), _scaled((374, 210))], fill=hair)
    elif style == "ponytail":
        draw.pieslice(_scaled((134, 100, 378, 262)), 180, 360, fill=hair)
        draw.polygon([_scaled((136, 150)), _scaled((184, 136)), _scaled((164, 214)), _scaled((138, 196))], fill=hair)
    elif style == "bun":
        draw.pieslice(_scaled((134, 100, 376, 258)), 180, 360, fill=hair)


def _draw_accessories(draw: ImageDraw.ImageDraw, character: Character, hair: tuple[int, int, int]) -> None:
    tags = character.tags
    if "glasses" in tags:
        lens = (232, 240, 248, 70)
        frame = (28, 28, 36)
        for cx in (206, 306):
            draw.rounded_rectangle(_scaled((cx - 30, 236, cx + 30, 282)), radius=10 * SCALE, fill=lens, outline=frame, width=5 * SCALE)
        draw.line([_scaled((236, 254)), _scaled((276, 254))], fill=frame, width=5 * SCALE)
        draw.line([_scaled((176, 252)), _scaled((140, 244))], fill=frame, width=4 * SCALE)
        draw.line([_scaled((336, 252)), _scaled((372, 244))], fill=frame, width=4 * SCALE)
    if "sunglasses" in tags:
        for cx in (206, 306):
            draw.rounded_rectangle(_scaled((cx - 32, 238, cx + 32, 280)), radius=10 * SCALE, fill=(22, 24, 34))
    if "mustache" in tags or "facialhair" in tags:
        draw.ellipse(_scaled((230, 318, 282, 338)), fill=hair)
    if "beard" in tags or "facialhair" in tags:
        draw.pieslice(_scaled((164, 296, 348, 432)), 20, 160, fill=_shade(hair, -0.1))
        draw.polygon([_scaled((170, 330)), _scaled((342, 330)), _scaled((326, 404)), _scaled((256, 424)), _scaled((186, 404))], fill=_shade(hair, -0.08))
        draw.ellipse(_scaled((226, 326, 286, 350)), fill=hair)
    if "earrings" in tags:
        for x in (134, 378):
            draw.ellipse(_scaled((x - 7, 300, x + 7, 314)), outline=(255, 214, 96), width=4 * SCALE)
    if "mask" in tags:
        draw.polygon([_scaled((182, 296)), _scaled((330, 296)), _scaled((316, 372)), _scaled((256, 392)), _scaled((196, 372))], fill=(40, 48, 68))

    headwear = character.headwear
    if headwear == "cap":
        draw.pieslice(_scaled((136, 88, 376, 230)), 180, 360, fill=(196, 52, 64))
        draw.ellipse(_scaled((120, 186, 400, 226)), fill=(150, 32, 48))
    elif headwear == "hat":
        draw.rectangle(_scaled((166, 96, 346, 178)), fill=(42, 44, 58))
        draw.ellipse(_scaled((110, 164, 402, 204)), fill=(36, 38, 52))
    elif headwear == "crown":
        draw.polygon([_scaled((168, 138)), _scaled((186, 62)), _scaled((222, 108)), _scaled((256, 48)), _scaled((290, 108)), _scaled((326, 62)), _scaled((344, 138))], fill=(255, 202, 76), outline=(180, 132, 20))
    elif headwear == "hood":
        draw.pieslice(_scaled((104, 72, 408, 350)), 180, 360, fill=(62, 52, 92))
        draw.pieslice(_scaled((132, 116, 380, 300)), 180, 360, fill=skin_color(character))
    elif headwear == "helmet":
        draw.pieslice(_scaled((132, 92, 380, 274)), 180, 360, fill=(168, 176, 190))
        draw.rectangle(_scaled((150, 180, 362, 214)), fill=(52, 62, 82))
    elif headwear == "headphones":
        draw.arc(_scaled((128, 92, 384, 300)), 185, 355, fill=(40, 42, 56), width=16 * SCALE)
        for x in (126, 358):
            draw.rounded_rectangle(_scaled((x - 16, 232, x + 16, 296)), radius=12 * SCALE, fill=(40, 42, 56))

    if "necktie" in tags:
        draw.polygon([_scaled((246, 400)), _scaled((266, 400)), _scaled((274, 470)), _scaled((256, 486)), _scaled((238, 470))], fill=(150, 36, 54))
    if "makeup" in tags:
        for cx in (206, 306):
            draw.line([_scaled((cx - 22, 244)), _scaled((cx + 22, 244))], fill=(190, 70, 130), width=4 * SCALE)


def skin_color(character: Character) -> tuple[int, int, int]:
    return SKIN_COLORS.get(character.skin, (234, 194, 160))


@lru_cache(maxsize=2048)
def render_portrait(character: Character) -> Image.Image:
    rng = random.Random(_seed(character))
    canvas = Image.new("RGBA", (CANVAS, CANVAS), (0, 0, 0, 255))
    canvas.alpha_composite(_background(character.category))
    draw = ImageDraw.Draw(canvas, "RGBA")
    _draw_background(draw, character, rng)

    hair = HAIR_COLORS.get(character.hair_color, (61, 41, 33))
    skin = skin_color(character)

    # Shoulders / outfit.
    top, bottom = CATEGORY_TONES.get(character.category, ((28, 20, 64), (188, 120, 255)))
    outfit = _shade(_mix(top, bottom, 0.42), -0.05)
    draw.ellipse(_scaled((36, 430, 476, 640)), fill=outfit)
    draw.polygon([_scaled((208, 400)), _scaled((304, 400)), _scaled((330, 470)), _scaled((256, 496)), _scaled((182, 470))], fill=_shade(outfit, -0.12))

    _draw_hair_back(draw, character, hair)
    _draw_face(draw, character, skin, rng)
    _draw_hair_front(draw, character, hair)
    _draw_accessories(draw, character, hair)

    return canvas.resize((SIZE, SIZE), Image.Resampling.LANCZOS).convert("RGB")
