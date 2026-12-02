# Biometric-Driven Contactless Palm Payment Gateway

A contactless biometric payment gateway that authenticates users by their **palm**
instead of cards, phones, or QR codes. It uses deep-learning palmprint embeddings,
real-time liveness detection, and a simulated payment engine with a hard
transaction ceiling of **₹2,000 per scan**.

> Co-Op Project (Module-1) — B.E. CSE (Artificial Intelligence), Chitkara University.

---

## Pipeline

```
Live RGB camera
      │
      ▼
MediaPipe Hands  ──►  21 hand keypoints
      │
      ▼
Crop + normalize palm ROI  (adaptive histogram equalization)
      │
      ▼
Liveness / anti-spoofing  ──►  LBP texture entropy + micro-motion
      │ (live?)
      ▼
MobileNetV3 CNN  ──►  128-D L2-normalized embedding
      │
      ▼
Cosine similarity vs. enrolled vectors (SQLite)
      │ (match ≥ 98%?)
      ▼
Payment engine  ──►  amount ≤ ₹2,000?  ──►  deduct wallet + log receipt
```

## Project structure

```
palmpay/
├── app.py                  # Streamlit UI (enroll / pay / history / admin)
├── config.py               # thresholds, paths, limits
├── requirements.txt
├── palmpay/
│   ├── palm_detector.py    # MediaPipe hands + ROI crop & normalization
│   ├── liveness.py         # LBP texture + micro-motion anti-spoofing
│   ├── embedder.py         # MobileNetV3 -> 128-D embedding
│   ├── matcher.py          # cosine similarity matching
│   ├── database.py         # SQLite: users, embeddings, wallet, transactions
│   └── payment.py          # payment engine (98% threshold + ₹2,000 cap)
└── data/                   # SQLite DB (created at runtime)
```

## Setup

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

### Model files

Two model assets are fetched over the network on first use:

- **Hand landmarker** (`models/hand_landmarker.task`, ~8 MB) — download it once:
  ```bash
  python -c "import ssl,certifi,urllib.request; ssl._create_default_https_context=lambda *a,**k: ssl.create_default_context(cafile=certifi.where()); urllib.request.urlretrieve('https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task','models/hand_landmarker.task')"
  ```
- **MobileNetV3 weights** — torchvision downloads these automatically on first
  run and caches them. If weights can't be downloaded (offline), the embedder
  falls back to a random-init backbone, which still works for the demo.

> On macOS the embedder points torch at the `certifi` CA bundle automatically to
> avoid the common `CERTIFICATE_VERIFY_FAILED` error.

## Run

```bash
streamlit run app.py
```

> **MediaPipe note:** this project uses the MediaPipe **Tasks** `HandLandmarker`
> API (not the legacy `mp.solutions.hands`), because MediaPipe wheels on Apple
> Silicon ship the Tasks API only. Pinned to `mediapipe>=0.10.31,<0.11`.

Then open the local URL Streamlit prints (usually http://localhost:8501).

## Usage

1. **Enroll** — enter a name, grant camera access, and capture a few palm samples.
   A seed wallet balance (₹5,000) is created automatically.
2. **Pay** — enter an amount (≤ ₹2,000), scan your palm. The system checks
   liveness, matches your embedding, and deducts the amount on success.
3. **History** — view every transaction with status and confidence score.
4. **Admin** — inspect enrolled users and top up wallets.

## Notes on the models

- **Embedding model:** a pretrained MobileNetV3-Large backbone (ImageNet) is used
  as a frozen feature extractor, projected to a 128-D L2-normalized vector. This
  needs no training and runs on CPU, which is ideal for a demo. For production you
  would fine-tune this backbone with a metric-learning loss (e.g. ArcFace) on a
  palmprint dataset.
- **Liveness:** combines Local Binary Pattern texture entropy (prints/screens are
  texture-poor) with micro-motion analysis across frames (a static photo doesn't
  move naturally). This is a lightweight, real check — not a stub.

## Disclaimer

This is an academic prototype. The payment engine is fully simulated and no real
money is involved. Palmprint biometrics in production require liveness hardware
(e.g. near-infrared / vein imaging) and formal security review.
