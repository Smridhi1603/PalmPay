"""Liveness / anti-spoofing module (single-frame).

A 2D presentation attack (a printed photo or an on-screen replay of a palm)
differs from a live hand in several measurable ways. Rather than relying on
cross-frame motion -- which is unreliable when the user takes discrete camera
snapshots -- we score a single captured palm ROI on three complementary
appearance signals and require a majority to pass:

1. **LBP texture entropy.** Real skin carries rich high-frequency micro-texture
   (ridges, creases, pores). Prints and screens lose this detail, lowering the
   entropy of the Local Binary Pattern histogram.

2. **Focus / sharpness (variance of Laplacian).** A real hand presented to the
   camera is reasonably sharp; many spoofs are out of focus or show screen
   moire that depresses genuine edge energy.

3. **Colour / saturation sanity.** Live skin sits in a plausible saturation
   band. Grayscale printouts have near-zero saturation; over-processed screen
   images can be unnaturally saturated.

Requiring a majority (2 of 3) keeps the check robust to normal lighting
variation while still rejecting obvious flat spoofs.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
from skimage.feature import local_binary_pattern

import config


@dataclass
class LivenessResult:
    is_live: bool
    texture_ok: bool
    sharpness_ok: bool
    colour_ok: bool
    texture_entropy: float
    sharpness: float
    saturation: float
    passed_signals: int
    reason: str


def _texture_entropy(roi_bgr: np.ndarray) -> float:
    """LBP histogram entropy. Higher => richer texture => more likely live."""
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    lbp = local_binary_pattern(
        gray, config.LBP_POINTS, config.LBP_RADIUS, method="uniform"
    )
    n_bins = config.LBP_POINTS + 2
    hist, _ = np.histogram(
        lbp.ravel(), bins=n_bins, range=(0, n_bins), density=True
    )
    hist = hist[hist > 0]
    if hist.size == 0:
        return 0.0
    return float(-np.sum(hist * np.log2(hist)))


def _sharpness(roi_bgr: np.ndarray) -> float:
    """Variance of the Laplacian: a standard focus/sharpness measure."""
    gray = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def _mean_saturation(roi_bgr: np.ndarray) -> float:
    """Mean saturation (HSV S channel) of the ROI."""
    hsv = cv2.cvtColor(roi_bgr, cv2.COLOR_BGR2HSV)
    return float(np.mean(hsv[:, :, 1]))


def evaluate_roi(roi_bgr: np.ndarray) -> LivenessResult:
    """Score a single palm ROI for liveness."""
    if roi_bgr is None or roi_bgr.size == 0:
        return LivenessResult(
            is_live=False,
            texture_ok=False,
            sharpness_ok=False,
            colour_ok=False,
            texture_entropy=0.0,
            sharpness=0.0,
            saturation=0.0,
            passed_signals=0,
            reason="No palm ROI to analyse.",
        )

    entropy = _texture_entropy(roi_bgr)
    sharp = _sharpness(roi_bgr)
    sat = _mean_saturation(roi_bgr)

    texture_ok = entropy >= config.LBP_ENTROPY_MIN
    sharpness_ok = sharp >= config.SHARPNESS_MIN
    colour_ok = config.SATURATION_MIN <= sat <= config.SATURATION_MAX

    passed = int(texture_ok) + int(sharpness_ok) + int(colour_ok)
    is_live = passed >= config.LIVENESS_SIGNALS_REQUIRED

    if is_live:
        reason = "Live palm confirmed."
    else:
        failed = []
        if not texture_ok:
            failed.append("texture too flat (print/screen?)")
        if not sharpness_ok:
            failed.append("image too blurry")
        if not colour_ok:
            failed.append("unnatural colour/saturation")
        reason = "Spoof suspected: " + ", ".join(failed) + "."

    return LivenessResult(
        is_live=is_live,
        texture_ok=texture_ok,
        sharpness_ok=sharpness_ok,
        colour_ok=colour_ok,
        texture_entropy=entropy,
        sharpness=sharp,
        saturation=sat,
        passed_signals=passed,
        reason=reason,
    )


def check_single_frame(roi_bgr: np.ndarray) -> bool:
    """Boolean liveness for one ROI (used during enrollment)."""
    return evaluate_roi(roi_bgr).is_live
