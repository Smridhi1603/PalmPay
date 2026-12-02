"""End-to-end smoke test for the palm payment pipeline (no camera/UI).

Verifies: imports, embedder determinism, DB enroll, matcher self-match,
payment gating (cap + liveness), and that re-embedding the same ROI
reproduces the enrolled template (critical for recognition to work).
"""
import numpy as np

import config
from palmpay.database import Database
from palmpay.embedder import PalmEmbedder
from palmpay import matcher
from palmpay.payment import PaymentEngine, PaymentStatus


def make_roi(seed: int) -> np.ndarray:
    """A deterministic, texture-rich fake palm ROI (BGR uint8)."""
    rng = np.random.default_rng(seed)
    base = rng.integers(60, 200, (config.ROI_SIZE, config.ROI_SIZE, 3), dtype=np.uint8)
    return base


def make_landmarks(seed: int, jitter: float = 0.0) -> np.ndarray:
    """A deterministic, hand-like set of 21 (x, y) landmarks for one identity.

    Each identity (seed) has distinct finger lengths and spreads; `jitter`
    simulates a different capture of the same hand.
    """
    rng = np.random.default_rng(seed)
    jr = np.random.default_rng(seed * 100 + int(jitter * 1000))
    wrist = np.array([112.0, 210.0], dtype=np.float32)
    # Per-identity finger length multipliers and spread.
    lengths = 60.0 + rng.uniform(-15, 25, size=5)      # thumb..pinky
    spread = 24.0 + rng.uniform(-6, 10)
    base_x = np.array([70, 90, 112, 134, 156], dtype=np.float32)
    base_x = wrist[0] + (base_x - 112.0) * (spread / 24.0)
    lm = [wrist]
    for f in range(5):
        n = 4
        for s in range(1, n + 1):
            x = base_x[f] + rng.uniform(-3, 3)
            y = wrist[1] - lengths[f] * (s / n)
            x += jr.uniform(-jitter, jitter) * 20
            y += jr.uniform(-jitter, jitter) * 20
            lm.append([x, y])
    return np.asarray(lm[:21], dtype=np.float32)


def main() -> None:
    print("1) Loading embedder (hand geometry + texture)...")
    emb = PalmEmbedder.instance()

    # Identity A, captured twice (slightly different); identity B is a different hand.
    roi_a1, lm_a1 = make_roi(1), make_landmarks(1, jitter=0.0)
    roi_a2, lm_a2 = make_roi(1), make_landmarks(1, jitter=0.05)
    roi_b, lm_b = make_roi(999), make_landmarks(42, jitter=0.0)

    v_a1 = emb.embed(roi_a1, lm_a1)
    v_a2 = emb.embed(roi_a1, lm_a1)   # identical input
    v_b = emb.embed(roi_b, lm_b)

    assert v_a1.shape == (config.EMBEDDING_DIM,), v_a1.shape
    assert abs(np.linalg.norm(v_a1) - 1.0) < 1e-4, "embedding not L2-normalized"
    assert matcher.cosine_similarity(v_a1, v_a2) > 0.999, "embedder not deterministic"

    # Different hands (different geometry) must be well separated.
    diff_sim = matcher.cosine_similarity(v_a1, v_b)
    print(f"   different-hand similarity: {diff_sim*100:.1f}% (want well below threshold)")
    assert diff_sim < config.MATCH_THRESHOLD, "different hands not separated"
    print("   embedding dim/normalization/determinism/separation OK")

    print("2) DB enroll + match...")
    import os
    import tempfile

    tmp_db = os.path.join(tempfile.mkdtemp(), "smoke.db")
    db = Database(path=tmp_db)
    template = emb.embed_batch_mean([(roi_a1, lm_a1), (roi_a2, lm_a2)])
    uid = db.enroll_user("Test User", template, pin="1234", initial_balance=5000.0)
    enrolled = db.get_all_embeddings()

    # Same hand (new capture with small jitter) should match above threshold.
    m_self = matcher.match(emb.embed(make_roi(1), make_landmarks(1, jitter=0.08)), enrolled)
    print(f"   self-match confidence: {m_self.confidence_pct:.2f}% matched={m_self.matched}")
    assert m_self.matched, "same hand failed to match"

    # A different hand (identity B) must NOT reach the threshold. With the
    # geometry-based embedding, a genuinely different hand separates on its own,
    # so no artificial impostor vector is needed.
    m_other = matcher.match(emb.embed(roi_b, lm_b), enrolled)
    print(f"   impostor confidence: {m_other.confidence_pct:.2f}% matched={m_other.matched}")
    assert not m_other.matched, "impostor incorrectly matched"

    print("3) Payment engine gating...")
    engine = PaymentEngine(db)

    # Approved: live + matched + within cap.
    r1 = engine.process(amount=500.0, match=m_self, is_live=True, liveness_reason="ok")
    print(f"   approve: {r1.status.value} balance={r1.new_balance}")
    assert r1.status == PaymentStatus.APPROVED
    assert abs(r1.new_balance - 4500.0) < 1e-6

    # Over the cap -> rejected.
    r2 = engine.process(amount=2500.0, match=m_self, is_live=True, liveness_reason="ok")
    print(f"   over-cap: {r2.status.value}")
    assert r2.status == PaymentStatus.LIMIT_EXCEEDED

    # Spoof -> rejected before anything else.
    r3 = engine.process(amount=100.0, match=m_self, is_live=False, liveness_reason="flat texture")
    print(f"   spoof: {r3.status.value}")
    assert r3.status == PaymentStatus.SPOOF_DETECTED

    # Unrecognized -> rejected.
    r4 = engine.process(amount=100.0, match=m_other, is_live=True, liveness_reason="ok")
    print(f"   impostor-pay: {r4.status.value}")
    assert r4.status == PaymentStatus.USER_UNRECOGNIZED

    # Balance unchanged after the three rejections.
    assert abs(db.get_balance(uid) - 4500.0) < 1e-6, "balance changed on rejected txn"

    txns = db.list_transactions()
    print(f"   transactions logged: {len(txns)} (expect 4)")
    assert len(txns) == 4

    print("4) Auth checks...")
    from palmpay import auth

    # Admin: only the single fixed credential pair works.
    assert auth.verify_admin("admin", "admin123") is True
    assert auth.verify_admin("admin", "wrong") is False
    assert auth.verify_admin("someoneelse", "admin123") is False
    print("   admin credential check OK")

    # User: correct PIN logs in, wrong PIN rejected.
    assert auth.verify_user(db, "Test User", "1234") is not None
    assert auth.verify_user(db, "Test User", "0000") is None
    assert auth.verify_user(db, "No Such User", "1234") is None
    print("   user PIN login OK")

    # Per-user transaction scoping. Only the APPROVED and LIMIT_EXCEEDED
    # attempts are tied to this user; SPOOF/UNRECOGNIZED have no user_id
    # because no identity was accepted. So the user sees exactly 2.
    mine = db.list_transactions_for_user(uid)
    assert all(t.user_id == uid for t in mine), "per-user query leaked other users"
    assert len(mine) == 2, f"expected 2 user-scoped txns, got {len(mine)}"
    print(f"   per-user transactions: {len(mine)} scoped correctly")

    print("\nALL CHECKS PASSED")


if __name__ == "__main__":
    main()
