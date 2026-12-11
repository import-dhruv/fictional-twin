"""Real face detection + recognition using OpenCV Zoo YuNet and SFace.

YuNet is a fast CNN face detector; SFace produces a 128-dimensional identity
embedding. Both are ONNX models shipped with the app, so inference is local
and needs no external vision API. When the models are unavailable, the engine
reports itself as unavailable and callers fall back to the appearance pipeline.
"""

from __future__ import annotations

import logging
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

logger = logging.getLogger("fictional_twin.face")

MODEL_DIR = Path(__file__).resolve().parents[1] / "data" / "models"


class FaceEngine:
    def __init__(self, model_dir: Path = MODEL_DIR) -> None:
        self.available = False
        self.detector = None
        self.recognizer = None
        yunet = model_dir / "yunet.onnx"
        sface = model_dir / "sface_int8.onnx"
        if not (yunet.exists() and sface.exists()):
            logger.warning("Face models missing; using appearance-only matching")
            return
        try:
            self.detector = cv2.FaceDetectorYN.create(str(yunet), "", (320, 320), 0.6, 0.3, 5000)
            self.recognizer = cv2.FaceRecognizerSF.create(str(sface), "")
            self.available = True
        except Exception as exc:  # noqa: BLE001
            logger.warning("Could not load face models (%s); using appearance-only matching", exc)

    @staticmethod
    def _bgr(image: Image.Image) -> np.ndarray:
        return np.asarray(image.convert("RGB"), dtype=np.uint8)[:, :, ::-1]

    def detect(self, image: Image.Image) -> list[np.ndarray]:
        if not self.available or self.detector is None:
            return []
        frame = self._bgr(image)
        height, width = frame.shape[:2]
        self.detector.setInputSize((width, height))
        _, faces = self.detector.detect(frame)
        if faces is None:
            return []
        return [face for face in faces if float(face[2]) * float(face[3]) > 900]

    def embed(self, image: Image.Image) -> np.ndarray | None:
        """Detect the largest face and return its normalized SFace embedding."""
        if not self.available or self.recognizer is None:
            return None
        faces = self.detect(image)
        if not faces:
            return None
        face = max(faces, key=lambda item: float(item[2]) * float(item[3]))
        frame = self._bgr(image)
        aligned = self.recognizer.alignCrop(frame, face)
        feature = self.recognizer.feature(aligned).ravel().astype(np.float32)
        norm = float(np.linalg.norm(feature))
        return feature / norm if norm > 0 else None


face_engine = FaceEngine()
