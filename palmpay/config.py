"""Central configuration for the Palm Payment Gateway.

All tunable thresholds and paths live here so the pipeline behaves
consistently across the Streamlit UI and the backend modules.
"""
from __future__ import annotations

import os

# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data")
DB_PATH = os.path.join(DATA_DIR, "palmpay.db")

MODELS_DIR = os.path.join(BASE_DIR, "models")
# MediaPipe Tasks HandLandmarker model (downloaded during setup).
HAND_LANDMARKER_MODEL = os.path.join(MODELS_DIR, "hand_landmarker.task")

os.makedirs(DATA_DIR, exist_ok=True)
os.makedirs(MODELS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Biometric / embedding settings
# ---------------------------------------------------------------------------
EMBEDDING_DIM = 128          # 128-D biometric embedding vector (per synopsis)
ROI_SIZE = 224               # square palm ROI fed to the CNN

# Cosine-similarity match threshold.
# The embedding is a palmprint-specific Gabor + multi-scale LBP descriptor
# (see embedder.py), not a generic CNN. With that descriptor the same palm
# re-scores high (~0.85-0.99) while different palms fall well below, so a
# threshold in the 0.80-0.85 band separates genuine from impostor.
# Raised to 0.85 to reduce false matches to the wrong enrolled user. Note that
# the threshold alone cannot fix a *wrong top match*; it only rejects scans
# whose best score is below the bar. If the same palm still resolves to
# different people between scans, the enrolled templates are too close together
# and need re-enrollment with more distinct, well-framed captures.
MATCH_THRESHOLD = 0.85

# How many enrolment samples to average per palm during registration.
ENROLL_SAMPLES = 5

# ---------------------------------------------------------------------------
# MediaPipe Hands settings
# ---------------------------------------------------------------------------
MP_MAX_HANDS = 1
# Lower confidence => the hand is picked up more easily (front- or back-of-hand,
# varied lighting/angles). Raise it if you get false detections.
MP_DETECTION_CONFIDENCE = 0.3
MP_TRACKING_CONFIDENCE = 0.3

# ---------------------------------------------------------------------------
# Liveness / anti-spoofing settings
# ---------------------------------------------------------------------------
# The liveness check works on a SINGLE captured frame and combines three
# complementary texture/appearance signals. A 2D presentation attack (printed
# photo or on-screen replay) typically fails at least one of them.

# 1) LBP texture entropy: real skin has richer high-frequency micro-texture
#    than a flat print or a screen.
LBP_RADIUS = 2
LBP_POINTS = 8 * LBP_RADIUS
LBP_ENTROPY_MIN = 2.2        # minimum texture entropy to pass as "live"

# 2) Focus / sharpness (variance of Laplacian): a real hand held at the camera
#    is reasonably sharp; many spoofs are blurry or show screen moire.
SHARPNESS_MIN = 15.0

# 3) Colour sanity: real skin sits in a plausible saturation band. Grayscale
#    prints are near-zero saturation; garish screens can be over-saturated.
SATURATION_MIN = 8.0
SATURATION_MAX = 230.0

# How many of the three signals must pass for the frame to count as live.
LIVENESS_SIGNALS_REQUIRED = 2

# ---------------------------------------------------------------------------
# Payment engine settings
# ---------------------------------------------------------------------------
TRANSACTION_CAP = 2000.0     # hard ceiling (INR) per palm scan
DEFAULT_WALLET_BALANCE = 5000.0

# PIN assigned to legacy users enrolled before PIN login existed. They can log
# in with this and should treat it as temporary.
DEFAULT_USER_PIN = "0000"
CURRENCY = "INR"
CURRENCY_SYMBOL = "\u20b9"    # Rupee sign
