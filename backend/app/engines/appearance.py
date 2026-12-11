"""Face detection + visible-appearance feature extraction.

This is the default offline image embedding backend. It is a real image
analysis pipeline: a face is detected, then colour, proportion, hair, eye,
mouth and texture statistics are extracted from the aligned face crop and
combined into a normalized embedding vector.

No personality, identity, ethnicity, gender or other sensitive attribute is
inferred. Only directly visible appearance characteristics are measured.
"""

from __future__ import annotations

from dataclasses import dataclass
from io import BytesIO
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageOps

from app.engines.portrait import FACE_BOX, SIZE

FEATURE_DIM = 44
FACE_ASPECT = (FACE_BOX[2] - FACE_BOX[0]) / (FACE_BOX[3] - FACE_BOX[1])


class NoFaceError(ValueError):
    """Raised when no face can be detected in an uploaded photo."""


class InvalidImageError(ValueError):
    """Raised when the bytes are not a decodable image."""


@dataclass
class AppearanceResult:
    vector: np.ndarray
    traits: dict[str, Any]
    observed_traits: list[str]
    face_box: tuple[int, int, int, int]


def _cascade(filename: str) -> cv2.CascadeClassifier | None:
    import os

    path = os.path.join(cv2.data.haarcascades, filename)
    if not os.path.exists(path):
        return None
    cascade = cv2.CascadeClassifier(path)
    return cascade if not cascade.empty() else None


def decode_image(data: bytes) -> Image.Image:
    try:
        image = Image.open(BytesIO(data))
        image = ImageOps.exif_transpose(image)
        image = image.convert("RGB")
    except Exception as exc:  # noqa: BLE001 - Pillow raises several types
        raise InvalidImageError("That image could not be opened. Try a JPG, PNG or WEBP.") from exc
    if image.width < 80 or image.height < 80:
        raise InvalidImageError("That image is too small. Try a larger selfie.")
    return image


def detect_face(image: Image.Image) -> tuple[int, int, int, int] | None:
    """Return an aligned face-box (left, top, right, bottom) in image pixels."""
    scale = min(1.0, 1400.0 / max(image.size))
    work = image if scale == 1.0 else image.resize((int(image.width * scale), int(image.height * scale)), Image.Resampling.LANCZOS)
    gray = cv2.cvtColor(np.asarray(work), cv2.COLOR_RGB2GRAY)
    gray = cv2.equalizeHist(gray)

    candidates: list[tuple[int, int, int, int]] = []
    variants = [gray]
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    variants.append(clahe.apply(gray))

    for source in variants:
        for name, neighbors in (
            ("haarcascade_frontalface_default.xml", 5),
            ("haarcascade_frontalface_alt2.xml", 4),
            ("haarcascade_profileface.xml", 5),
        ):
            cascade = _cascade(name)
            if cascade is None:
                continue
            for factor in (1.08, 1.2):
                found = cascade.detectMultiScale(source, scaleFactor=factor, minNeighbors=neighbors, minSize=(48, 48))
                for x, y, w, h in found:
                    candidates.append((int(x), int(y), int(w), int(h)))
            if candidates:
                break
        if candidates:
            break

    if not candidates:
        return None

    x, y, w, h = max(candidates, key=lambda b: b[2] * b[3])
    cx, cy = x + w / 2, y + h / 2
    box_h = h * 1.28
    box_w = box_h * FACE_ASPECT
    left = max(0, int(cx - box_w / 2))
    top = max(0, int(cy - box_h / 2 + box_h * 0.06))
    right = min(image.width, int(left + box_w))
    bottom = min(image.height, int(top + box_h))
    if right - left < 40 or bottom - top < 40:
        left, top, right, bottom = x, y, x + w, y + h
    return left, top, right, bottom


def crop_face(image: Image.Image, box: tuple[int, int, int, int]) -> Image.Image:
    return image.crop(box).resize((128, 128), Image.Resampling.LANCZOS)


def _median_rgb(pixels: np.ndarray) -> np.ndarray:
    if pixels.size == 0:
        return np.array([128, 128, 128], dtype=np.float32)
    return np.median(pixels.reshape(-1, 3), axis=0).astype(np.float32)


def _nearest_label(rgb: np.ndarray, palette: dict[str, tuple[int, int, int]]) -> str:
    arr = np.array(list(palette.values()), dtype=np.float32)
    keys = list(palette.keys())
    distances = np.linalg.norm(arr - rgb, axis=1)
    return keys[int(np.argmin(distances))]


def extract_appearance(face_rgb: Image.Image) -> AppearanceResult:
    """Extract a normalized appearance embedding and human-readable traits."""
    arr = np.asarray(face_rgb.convert("RGB"), dtype=np.uint8)
    h, w = arr.shape[:2]
    hsv = cv2.cvtColor(arr, cv2.COLOR_RGB2HSV).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w] / max(h, w)

    # --- Skin: robust central cheek patches -------------------------------
    cheek = np.zeros((h, w), dtype=bool)
    cheek[int(0.58 * h):int(0.72 * h), int(0.26 * w):int(0.42 * w)] = True
    cheek[int(0.58 * h):int(0.72 * h), int(0.58 * w):int(0.74 * w)] = True
    skin_rgb = _median_rgb(arr[cheek])

    skin_like = (
        (hsv[:, :, 0] < 32)
        & (hsv[:, :, 1] > 18)
        & (hsv[:, :, 1] < 180)
        & (hsv[:, :, 2] > 45)
    )

    # --- Hair: top band + side strips, excluding skin-like pixels ---------
    top_band = yy < 0.30
    side_strip = ((xx < 0.17) | (xx > 0.83)) & (yy < 0.78)
    hair_mask = (top_band | side_strip) & ~skin_like
    hair_rgb = _median_rgb(arr[hair_mask])
    hair_coverage = float(hair_mask[top_band].mean()) if top_band.any() else 0.0
    side_hair = float(hair_mask[side_strip & (yy > 0.42)].mean()) if (side_strip & (yy > 0.42)).any() else 0.0

    # --- Brows / eyes / glasses / mouth -----------------------------------
    brow_band = (yy > 0.36) & (yy < 0.46) & (xx > 0.18) & (xx < 0.82)
    eye_band = (yy > 0.46) & (yy < 0.58) & (xx > 0.18) & (xx < 0.82)
    mouth_band = (yy > 0.74) & (yy < 0.87) & (xx > 0.28) & (xx < 0.72)
    jaw_band = (yy > 0.88) & (yy < 0.99) & (xx > 0.24) & (xx < 0.76)

    dark = hsv[:, :, 2] < 105
    brow_dark = float(dark[brow_band].mean()) if brow_band.any() else 0.0
    eye_dark = float(dark[eye_band].mean()) if eye_band.any() else 0.0
    jaw_dark = float(dark[jaw_band].mean()) if jaw_band.any() else 0.0
    teeth_bright = float((hsv[:, :, 2] > 205)[mouth_band].mean()) if mouth_band.any() else 0.0

    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    edge_x = np.abs(cv2.Sobel(gray, cv2.CV_32F, 1, 0, ksize=3))
    glasses_edge = float(np.mean(edge_x[eye_band])) if eye_band.any() else 0.0

    # --- Face geometry ----------------------------------------------------
    def row_width(y0: float, y1: float) -> float:
        band = skin_like & (yy > y0) & (yy < y1)
        return float(band.mean()) if band.any() else 0.0

    forehead = row_width(0.18, 0.32)
    cheeks = row_width(0.58, 0.72)
    jaw = row_width(0.84, 0.96)
    aspect = w / h
    jaw_ratio = jaw / max(cheeks, 1e-4)
    forehead_ratio = forehead / max(cheeks, 1e-4)

    # --- Colour distribution ----------------------------------------------
    hue_hist = cv2.calcHist([hsv.astype(np.uint8)], [0], None, [12], [0, 180]).ravel()
    sat_hist = cv2.calcHist([hsv.astype(np.uint8)], [1], None, [8], [0, 256]).ravel()
    val_hist = cv2.calcHist([hsv.astype(np.uint8)], [2], None, [8], [0, 256]).ravel()
    hist = np.concatenate([hue_hist, sat_hist, val_hist])
    hist = hist / max(hist.sum(), 1e-6)

    skin_lab = cv2.cvtColor(skin_rgb.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).ravel().astype(np.float32)
    hair_lab = cv2.cvtColor(hair_rgb.reshape(1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2LAB).ravel().astype(np.float32)

    scalar = np.array(
        [
            hair_coverage, side_hair, brow_dark, eye_dark, jaw_dark,
            teeth_bright, min(glasses_edge / 120.0, 2.0), aspect,
            min(jaw_ratio, 2.5), min(forehead_ratio, 2.5),
        ],
        dtype=np.float32,
    )
    vector = np.concatenate(
        [
            skin_lab / 60.0,
            hair_lab / 60.0,
            scalar,
            hist * 3.0,
        ]
    ).astype(np.float32)

    norm = float(np.linalg.norm(vector))
    vector = vector / norm if norm > 0 else vector

    # --- Readable traits (descriptive only) --------------------------------
    from app.models.character import HAIR_COLORS, SKIN_COLORS

    hair_label = _nearest_label(hair_rgb, HAIR_COLORS)
    hair_label = {"darkbrown": "dark brown", "lightskin": "light"}.get(hair_label, hair_label)
    skin_label = _nearest_label(skin_rgb, SKIN_COLORS).replace("skin", "").strip()
    skin_label = {"fair": "fair", "tan": "tan", "olive": "olive", "brown": "warm", "light": "light"}.get(skin_label, skin_label)

    if jaw_ratio > 1.0 and forehead_ratio > 1.0:
        face_shape = "round"
    elif aspect > 0.88:
        face_shape = "long"
    elif jaw_ratio < 0.72:
        face_shape = "heart-shaped"
    else:
        face_shape = "oval"

    traits: dict[str, Any] = {
        "skin_rgb": skin_rgb.tolist(),
        "hair_rgb": hair_rgb.tolist(),
        "hair_color": hair_label,
        "skin_tone": skin_label,
        "hair_length": "long" if side_hair > 0.20 else "short",
        "hair_volume": "full" if hair_coverage > 0.35 else "neat",
        "brows": "bold" if brow_dark > 0.30 else "soft",
        "glasses": glasses_edge > 95.0,
        "facial_hair": jaw_dark > 0.38,
        "expression": "smiling" if teeth_bright > 0.05 else "neutral",
        "face_shape": face_shape,
        "jaw_ratio": float(jaw_ratio),
        "forehead_ratio": float(forehead_ratio),
    }
    observed = [
        f"{traits['hair_color']} {traits['hair_length']} hair",
        f"{skin_label} skin tone",
        f"{face_shape} face shape",
        f"{traits['brows']} brows",
    ]
    if traits["glasses"]:
        observed.append("glasses")
    if traits["facial_hair"]:
        observed.append("facial hair")
    observed.append(f"{traits['expression']} expression")

    return AppearanceResult(vector=vector, traits=traits, observed_traits=observed, face_box=(0, 0, w, h))


def embed_from_bytes(data: bytes) -> AppearanceResult:
    image = decode_image(data)
    box = detect_face(image)
    if box is None:
        raise NoFaceError("No face detected. Try a clearer, well-lit selfie with your face looking at the camera.")
    return extract_appearance(crop_face(image, box))
