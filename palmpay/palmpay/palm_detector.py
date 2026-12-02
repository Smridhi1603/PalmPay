"""Palm detection and Region-of-Interest (ROI) extraction.

Uses the MediaPipe **Tasks** HandLandmarker to locate 21 hand keypoints in a
standard RGB frame, then crops and normalizes the central palm region before it
is handed to the embedding network.

Why the Tasks API (not `mp.solutions.hands`)?
---------------------------------------------
On Apple Silicon macOS, the MediaPipe wheels ship the modern Tasks API only;
the legacy `mp.solutions` package is not included. The Tasks `HandLandmarker`
produces the same 21-landmark topology, so the rest of the pipeline is
unchanged.

The design goal (per the synopsis) is a sub-second pipeline on CPU using a
standard webcam, so we keep the detector to a single hand and apply adaptive
histogram equalization to reduce lighting variance.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from typing import List, Optional, Tuple

import cv2
import numpy as np

try:
    import mediapipe as mp
    from mediapipe.tasks import python as mp_python
    from mediapipe.tasks.python import vision
except ImportError:  # pragma: no cover - handled at runtime in the UI
    mp = None

import config

# Landmark indices (MediaPipe Hands topology) that bound the palm.
# 0 = wrist, 1 = thumb CMC, 5/9/13/17 = finger MCP joints.
_PALM_LANDMARKS = (0, 1, 5, 9, 13, 17)

# Hand skeleton connections for drawing (subset of the 21-landmark topology).
_HAND_CONNECTIONS: Tuple[Tuple[int, int], ...] = (
    (0, 1), (1, 2), (2, 3), (3, 4),          # thumb
    (0, 5), (5, 6), (6, 7), (7, 8),          # index
    (5, 9), (9, 10), (10, 11), (11, 12),     # middle
    (9, 13), (13, 14), (14, 15), (15, 16),   # ring
    (13, 17), (17, 18), (18, 19), (19, 20),  # pinky
    (0, 17),                                  # palm base
)


@dataclass
class PalmResult:
    """Output of a single detection pass."""

    found: bool
    roi: Optional[np.ndarray] = None          # normalized ROI (ROI_SIZE x ROI_SIZE, BGR)
    landmarks_px: Optional[np.ndarray] = None  # (21, 2) pixel coords in the source frame
    bbox: Optional[tuple] = None               # (x1, y1, x2, y2) palm bbox in source frame
    annotated: Optional[np.ndarray] = None      # frame with landmarks drawn (for display)


class PalmDetector:
    """MediaPipe Tasks HandLandmarker wrapper with ROI cropping + normalization."""

    def __init__(self, model_path: str = config.HAND_LANDMARKER_MODEL) -> None:
        if mp is None:
            raise ImportError(
                "mediapipe is not installed. Run `pip install -r requirements.txt`."
            )
        if not os.path.exists(model_path):
            raise FileNotFoundError(
                f"Hand landmarker model not found at '{model_path}'. "
                "Run the setup step that downloads models/hand_landmarker.task."
            )

        base_options = mp_python.BaseOptions(model_asset_path=model_path)
        options = vision.HandLandmarkerOptions(
            base_options=base_options,
            running_mode=vision.RunningMode.IMAGE,
            num_hands=config.MP_MAX_HANDS,
            min_hand_detection_confidence=config.MP_DETECTION_CONFIDENCE,
            min_hand_presence_confidence=config.MP_DETECTION_CONFIDENCE,
            min_tracking_confidence=config.MP_TRACKING_CONFIDENCE,
        )
        self._landmarker = vision.HandLandmarker.create_from_options(options)

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------
    def process(self, frame_bgr: np.ndarray, draw: bool = True) -> PalmResult:
        """Detect a hand in a BGR frame and return the normalized palm ROI."""
        if frame_bgr is None or frame_bgr.size == 0:
            return PalmResult(found=False)

        h, w = frame_bgr.shape[:2]
        frame_rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
        result = self._landmarker.detect(mp_image)

        if not result.hand_landmarks:
            return PalmResult(found=False, annotated=frame_bgr.copy() if draw else None)

        hand = result.hand_landmarks[0]
        landmarks_px = np.array(
            [[lm.x * w, lm.y * h] for lm in hand], dtype=np.float32
        )

        bbox = self._palm_bbox(landmarks_px, w, h)
        roi = self._extract_roi(frame_bgr, bbox)

        annotated = None
        if draw:
            annotated = frame_bgr.copy()
            self._draw_landmarks(annotated, landmarks_px)
            x1, y1, x2, y2 = bbox
            cv2.rectangle(annotated, (x1, y1), (x2, y2), (0, 200, 0), 2)

        return PalmResult(
            found=roi is not None,
            roi=roi,
            landmarks_px=landmarks_px,
            bbox=bbox,
            annotated=annotated,
        )

    def close(self) -> None:
        self._landmarker.close()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------
    @staticmethod
    def _draw_landmarks(frame_bgr: np.ndarray, landmarks_px: np.ndarray) -> None:
        for a, b in _HAND_CONNECTIONS:
            pa = tuple(np.round(landmarks_px[a]).astype(int))
            pb = tuple(np.round(landmarks_px[b]).astype(int))
            cv2.line(frame_bgr, pa, pb, (0, 180, 0), 2)
        for pt in landmarks_px:
            p = tuple(np.round(pt).astype(int))
            cv2.circle(frame_bgr, p, 3, (0, 0, 220), -1)

    @staticmethod
    def _palm_bbox(landmarks_px: np.ndarray, w: int, h: int) -> tuple:
        """Compute a padded square bounding box around the palm landmarks."""
        pts = landmarks_px[list(_PALM_LANDMARKS)]
        cx, cy = pts.mean(axis=0)

        # Size the box from the spread of the palm landmarks, with padding.
        span = np.max(pts, axis=0) - np.min(pts, axis=0)
        side = float(np.max(span)) * 1.6
        side = max(side, 40.0)  # guard against degenerate tiny boxes

        half = side / 2.0
        x1 = int(round(cx - half))
        y1 = int(round(cy - half))
        x2 = int(round(cx + half))
        y2 = int(round(cy + half))

        # Clamp to frame bounds.
        x1 = max(0, min(x1, w - 1))
        y1 = max(0, min(y1, h - 1))
        x2 = max(x1 + 1, min(x2, w))
        y2 = max(y1 + 1, min(y2, h))
        return (x1, y1, x2, y2)

    @staticmethod
    def _extract_roi(frame_bgr: np.ndarray, bbox: tuple) -> Optional[np.ndarray]:
        """Crop, resize, and lighting-normalize the palm ROI."""
        x1, y1, x2, y2 = bbox
        crop = frame_bgr[y1:y2, x1:x2]
        if crop.size == 0 or min(crop.shape[:2]) < 10:
            return None

        roi = cv2.resize(
            crop, (config.ROI_SIZE, config.ROI_SIZE), interpolation=cv2.INTER_AREA
        )
        return _normalize_lighting(roi)


def _normalize_lighting(roi_bgr: np.ndarray) -> np.ndarray:
    """Reduce lighting variance via CLAHE on the luminance channel.

    Adaptive histogram equalization keeps palmprint texture stable across
    different ambient lighting, which the synopsis calls out explicitly.
    """
    lab = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2LAB)
    l, a, b = cv2.split(lab)
    clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
    l = clahe.apply(l)
    lab = cv2.merge((l, a, b))
    return cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
