"""Palm identity embedding by fusing hand geometry with palm texture.

Why this design
---------------
Recognizing a palm from a plain RGB webcam using texture alone is unreliable:
different people captured on the same camera, in the same lighting, produce very
similar texture descriptors, so a texture-only embedding confuses enrolled
users. The decisive, stable signal available from the existing pipeline is the
set of 21 hand landmarks that MediaPipe already returns. The geometry of a hand
-- the relative lengths of the fingers, the spans between them, and the width of
the palm -- is distinctive per person and, when expressed as ratios normalized
by the hand's own scale, is robust to how far the hand is from the camera, where
it sits in the frame, and how it is rotated.

The embedding therefore fuses two blocks:

1. **Hand-geometry block (primary).** Scale/translation/rotation-invariant
   features derived from the landmarks: per-finger lengths, inter-fingertip
   spans, palm width, knuckle spans, and their ratios. This block carries most
   of the identity signal and is weighted heavily.

2. **Palm-texture block (secondary).** The Gabor + multi-scale LBP descriptor
   from the normalized palm ROI, which adds some discriminative texture on top
   of the geometry.

Both blocks are standardized, weighted, concatenated, deterministically
projected to EMBEDDING_DIM, and L2-normalized so cosine similarity is a dot
product. The whole path is deterministic, so an enrolled template reproduces
for the same hand later.

Public API: ``PalmEmbedder.instance()``, ``embed(roi, landmarks)``,
``embed_batch_mean(samples)`` where each sample is a ``(roi, landmarks)`` pair.
Landmarks may be ``None`` (texture-only fallback) but passing them is strongly
recommended and is what makes recognition reliable.
"""
from __future__ import annotations

import threading
from typing import Optional, Sequence, Tuple

import cv2
import numpy as np
from skimage.feature import local_binary_pattern

import config

# Gabor bank geometry (secondary texture block).
_GABOR_ORIENTATIONS = 8
_GABOR_WAVELENGTHS = (5.0, 8.0, 12.0, 18.0)
_GABOR_KSIZE = (21, 21)
_GABOR_SIGMA = 4.0
_GABOR_GAMMA = 0.5
_GABOR_GRID = 4
_LBP_RADII = (1, 2, 3)
_INTERIOR_CROP = 0.80

# Relative weight of the geometry block vs the texture block in the fused raw
# descriptor. Geometry is the reliable identity signal, so it dominates.
_GEOMETRY_WEIGHT = 4.0
_TEXTURE_WEIGHT = 1.0

# MediaPipe hand landmark indices.
_WRIST = 0
_FINGERS = {
    "thumb":  [1, 2, 3, 4],
    "index":  [5, 6, 7, 8],
    "middle": [9, 10, 11, 12],
    "ring":   [13, 14, 15, 16],
    "pinky":  [17, 18, 19, 20],
}
_TIPS = [4, 8, 12, 16, 20]
_MCPS = [5, 9, 13, 17]   # index/middle/ring/pinky knuckles


class PalmEmbedder:
    """Fused hand-geometry + texture embedder."""

    _instance = None
    _lock = threading.Lock()

    def __init__(self) -> None:
        self._gabor_kernels = self._build_gabor_kernels()
        self._geom_dim = self._geometry_length()
        self._tex_dim = self._texture_length()
        self._raw_dim = self._geom_dim + self._tex_dim

        rng = np.random.default_rng(seed=42)
        proj = rng.standard_normal(
            (self._raw_dim, config.EMBEDDING_DIM)
        ).astype(np.float32)
        proj /= np.linalg.norm(proj, axis=0, keepdims=True)
        self._projection = proj

        self.pretrained = True  # retained for UI/back-compat

    # ------------------------------------------------------------------
    @classmethod
    def instance(cls) -> "PalmEmbedder":
        with cls._lock:
            if cls._instance is None:
                cls._instance = cls()
        return cls._instance

    # ==================================================================
    # Hand-geometry features (primary identity signal)
    # ==================================================================
    @staticmethod
    def _geometry_length() -> int:
        # 5 finger lengths + 4 fingertip spans (3 adjacent + thumb-index)
        # + 1 palm width + 4 thumb-to-tip spans + 5 finger length ratios
        # + 3 knuckle spans (adjacent MCP pairs) = 22 features.
        return 5 + 4 + 1 + 4 + 5 + 3

    @staticmethod
    def _polyline_length(pts: np.ndarray) -> float:
        return float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))

    def _geometry_features(self, lm: np.ndarray) -> np.ndarray:
        """Scale/translation/rotation-invariant hand-geometry descriptor.

        `lm` is a (21, 2) array of landmark pixel coordinates. All features are
        distances (so translation- and rotation-invariant) divided by a scale
        reference (so distance-from-camera invariant).
        """
        lm = np.asarray(lm, dtype=np.float32).reshape(-1, 2)

        # Scale reference: wrist -> middle-finger MCP (stable palm length).
        scale = np.linalg.norm(lm[9] - lm[_WRIST])
        if scale < 1e-6:
            scale = 1.0

        feats = []

        # 1) Per-finger lengths (sum of segment lengths along each finger).
        finger_lengths = {}
        for name, idx in _FINGERS.items():
            chain = np.vstack([lm[_WRIST], lm[idx]]) if name == "thumb" else lm[idx]
            length = self._polyline_length(chain) / scale
            finger_lengths[name] = length
            feats.append(length)

        # 2) Adjacent fingertip spans (index-middle, middle-ring, ring-pinky,
        #    thumb-index).
        feats.append(np.linalg.norm(lm[8] - lm[12]) / scale)
        feats.append(np.linalg.norm(lm[12] - lm[16]) / scale)
        feats.append(np.linalg.norm(lm[16] - lm[20]) / scale)
        feats.append(np.linalg.norm(lm[4] - lm[8]) / scale)

        # 3) Palm width (index MCP -> pinky MCP).
        feats.append(np.linalg.norm(lm[5] - lm[17]) / scale)

        # 4) Thumb tip to each other fingertip (hand span signature).
        for tip in [8, 12, 16, 20]:
            feats.append(np.linalg.norm(lm[4] - lm[tip]) / scale)

        # 5) Finger length ratios relative to the middle finger.
        mid = finger_lengths["middle"] if finger_lengths["middle"] > 1e-6 else 1.0
        for name in ["thumb", "index", "middle", "ring", "pinky"]:
            feats.append(finger_lengths[name] / mid)

        # 6) Knuckle spans (adjacent MCP distances).
        for a, b in zip(_MCPS[:-1], _MCPS[1:]):
            feats.append(np.linalg.norm(lm[a] - lm[b]) / scale)

        return np.asarray(feats, dtype=np.float32)

    # ==================================================================
    # Palm-texture features (secondary signal)
    # ==================================================================
    @staticmethod
    def _build_gabor_kernels():
        kernels = []
        for i in range(_GABOR_ORIENTATIONS):
            theta = np.pi * i / _GABOR_ORIENTATIONS
            for lam in _GABOR_WAVELENGTHS:
                k = cv2.getGaborKernel(
                    _GABOR_KSIZE, _GABOR_SIGMA, theta, lam, _GABOR_GAMMA, 0.0,
                    ktype=cv2.CV_32F,
                )
                k -= k.mean()
                kernels.append(k)
        return kernels

    def _texture_length(self) -> int:
        gabor_len = len(self._gabor_kernels) * _GABOR_GRID * _GABOR_GRID
        lbp_len = sum(8 * r + 2 for r in _LBP_RADII)
        return gabor_len + lbp_len

    @staticmethod
    def _prepare_gray(roi_bgr: np.ndarray) -> np.ndarray:
        gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
        h, w = gray.shape
        ch, cw = int(h * _INTERIOR_CROP), int(w * _INTERIOR_CROP)
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        gray = gray[y0:y0 + ch, x0:x0 + cw]
        gray = cv2.resize(
            gray, (config.ROI_SIZE, config.ROI_SIZE), interpolation=cv2.INTER_AREA
        )
        blur = cv2.GaussianBlur(gray, (0, 0), sigmaX=12.0)
        hp = cv2.subtract(gray, blur)
        hp = cv2.normalize(hp, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        return clahe.apply(hp)

    def _gabor_features(self, gray: np.ndarray) -> np.ndarray:
        g = gray.astype(np.float32) / 255.0
        h, w = g.shape
        gh, gw = h // _GABOR_GRID, w // _GABOR_GRID
        feats = []
        for k in self._gabor_kernels:
            resp = np.abs(cv2.filter2D(g, cv2.CV_32F, k))
            cells = resp[: gh * _GABOR_GRID, : gw * _GABOR_GRID]
            cells = cells.reshape(_GABOR_GRID, gh, _GABOR_GRID, gw)
            feats.append(cells.mean(axis=(1, 3)).ravel())
        return np.concatenate(feats).astype(np.float32)

    @staticmethod
    def _lbp_features(gray: np.ndarray) -> np.ndarray:
        feats = []
        for radius in _LBP_RADII:
            points = 8 * radius
            lbp = local_binary_pattern(gray, points, radius, method="uniform")
            n_bins = points + 2
            hist, _ = np.histogram(
                lbp.ravel(), bins=n_bins, range=(0, n_bins), density=True
            )
            feats.append(np.sqrt(hist.astype(np.float32)))
        return np.concatenate(feats).astype(np.float32)

    def _texture_features(self, roi_bgr: np.ndarray) -> np.ndarray:
        gray = self._prepare_gray(roi_bgr)
        gabor = _zscore(self._gabor_features(gray))
        lbp = _zscore(self._lbp_features(gray))
        return np.concatenate([gabor, lbp]).astype(np.float32)

    # ==================================================================
    # Fusion + public API
    # ==================================================================
    def _raw_descriptor(
        self, roi_bgr: Optional[np.ndarray], landmarks: Optional[np.ndarray]
    ) -> np.ndarray:
        # Geometry block (primary). Zero-filled if landmarks are unavailable.
        if landmarks is not None:
            geom = _zscore_safe(self._geometry_features(landmarks)) * _GEOMETRY_WEIGHT
        else:
            geom = np.zeros(self._geom_dim, dtype=np.float32)

        # Texture block (secondary). Zero-filled if no ROI.
        if roi_bgr is not None and roi_bgr.size > 0:
            tex = self._texture_features(roi_bgr) * _TEXTURE_WEIGHT
        else:
            tex = np.zeros(self._tex_dim, dtype=np.float32)

        return np.concatenate([geom, tex]).astype(np.float32)

    def embed(
        self,
        roi_bgr: Optional[np.ndarray],
        landmarks: Optional[np.ndarray] = None,
    ) -> np.ndarray:
        """Return an EMBEDDING_DIM, L2-normalized template.

        Pass the 21x2 MediaPipe landmarks for reliable recognition; the ROI adds
        secondary texture. At least one of the two must be provided.
        """
        if (roi_bgr is None or roi_bgr.size == 0) and landmarks is None:
            raise ValueError("embed() needs a palm ROI and/or landmarks.")

        raw = self._raw_descriptor(roi_bgr, landmarks)
        emb = raw @ self._projection
        norm = np.linalg.norm(emb)
        if norm > 0:
            emb = emb / norm
        return emb.astype(np.float32)

    def embed_batch_mean(
        self,
        samples: Sequence,
    ) -> np.ndarray:
        """Average templates over several enrollment samples, then re-normalize.

        Each sample may be either a ``(roi, landmarks)`` pair (recommended) or a
        bare ``roi`` ndarray (texture-only fallback).
        """
        embs = []
        for s in samples:
            roi, landmarks = _unpack_sample(s)
            if (roi is None or getattr(roi, "size", 0) == 0) and landmarks is None:
                continue
            embs.append(self.embed(roi, landmarks))
        if not embs:
            raise ValueError("No valid samples to enroll.")
        mean = np.mean(np.stack(embs, axis=0), axis=0)
        norm = np.linalg.norm(mean)
        if norm > 0:
            mean = mean / norm
        return mean.astype(np.float32)


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def _unpack_sample(s) -> Tuple[Optional[np.ndarray], Optional[np.ndarray]]:
    """Accept either (roi, landmarks) or a bare roi ndarray."""
    if isinstance(s, tuple) and len(s) == 2:
        return s[0], s[1]
    return s, None


def _zscore(v: np.ndarray) -> np.ndarray:
    mu = v.mean()
    sd = v.std()
    if sd < 1e-8:
        return v - mu
    return (v - mu) / sd


def _zscore_safe(v: np.ndarray) -> np.ndarray:
    """Per-feature-vector standardization that tolerates tiny vectors."""
    v = np.asarray(v, dtype=np.float32)
    mu = v.mean()
    sd = v.std()
    if sd < 1e-8:
        return v - mu
    return (v - mu) / sd
