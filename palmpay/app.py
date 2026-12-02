"""Streamlit UI for the Biometric Palm Payment Gateway.

Access model
------------
- **Public**: Enroll Palm, Make Payment (anyone at the kiosk can use these).
- **User** (login = enrolled name + PIN): My Transactions, Wallet Top-up.
- **Admin** (single fixed login): Admin (enrolled users + remove) and
  Transactions (all transactions). There is exactly one admin account.

The camera uses Streamlit's built-in `st.camera_input`, so no extra WebRTC
service is required. Enrollment and payment both feed captured frames through
the same detect -> ROI -> liveness -> embed pipeline described in the synopsis.
"""
from __future__ import annotations

import numpy as np
import streamlit as st
from PIL import Image

import config

st.set_page_config(
    page_title="Palm Payment Gateway",
    page_icon="\U0001F590",
    layout="wide",
)


# ---------------------------------------------------------------------------
# Cached heavy resources
# ---------------------------------------------------------------------------
@st.cache_resource(show_spinner="Loading palm detector...")
def get_detector():
    from palmpay.palm_detector import PalmDetector

    return PalmDetector()


@st.cache_resource(show_spinner="Loading palm embedder (hand geometry + texture)...")
def get_embedder():
    from palmpay.embedder import PalmEmbedder

    return PalmEmbedder.instance()


@st.cache_resource(show_spinner="Connecting to database...")
def get_db():
    from palmpay.database import Database

    db = Database()
    # Self-heal if the DB file was removed/swapped while a cached instance was
    # still alive (e.g. after resetting enrollments): recreate missing tables.
    db.ensure_schema()
    return db


def _pil_to_bgr(img: Image.Image) -> np.ndarray:
    rgb = np.array(img.convert("RGB"))
    return rgb[:, :, ::-1].copy()  # RGB -> BGR


def _bgr_to_rgb(img_bgr: np.ndarray) -> np.ndarray:
    return img_bgr[:, :, ::-1]


# ---------------------------------------------------------------------------
# Session / auth state
# ---------------------------------------------------------------------------
def _init_state() -> None:
    st.session_state.setdefault("role", None)        # None | "admin" | "user"
    st.session_state.setdefault("user_id", None)
    st.session_state.setdefault("user_name", None)


def _logout() -> None:
    st.session_state.role = None
    st.session_state.user_id = None
    st.session_state.user_name = None


def detect_palm(frame_bgr: np.ndarray):
    detector = get_detector()
    return detector.process(frame_bgr, draw=True)


# ---------------------------------------------------------------------------
# Sidebar / navigation
# ---------------------------------------------------------------------------
def sidebar() -> str:
    st.sidebar.title("\U0001F590 Palm Pay")
    st.sidebar.caption("Biometric contactless payment gateway")

    role = st.session_state.role

    if role == "admin":
        st.sidebar.success("Signed in as **Admin**")
        page = st.sidebar.radio("Admin menu", ["Admin", "Transactions"])
        if st.sidebar.button("Log out"):
            _logout()
            st.rerun()
    elif role == "user":
        st.sidebar.success(f"Signed in as **{st.session_state.user_name}**")
        page = st.sidebar.radio("My menu", ["My Transactions", "Wallet Top-up"])
        if st.sidebar.button("Log out"):
            _logout()
            st.rerun()
    else:
        page = st.sidebar.radio(
            "Menu",
            ["Enroll Palm", "Make Payment", "User Login", "Admin Login"],
        )

    st.sidebar.divider()
    st.sidebar.metric("Transaction cap", f"{config.CURRENCY_SYMBOL}{config.TRANSACTION_CAP:,.0f}")
    st.sidebar.metric("Match threshold", f"{config.MATCH_THRESHOLD * 100:.0f}%")
    st.sidebar.metric("Embedding dim", f"{config.EMBEDDING_DIM}-D")
    st.sidebar.divider()
    st.sidebar.caption(
        "Academic prototype. Payments are simulated; no real money is moved."
    )
    return page


# ---------------------------------------------------------------------------
# Page: Enroll (public)
# ---------------------------------------------------------------------------
def page_enroll() -> None:
    st.header("Enroll a Palm")
    st.write(
        "Register a new user by capturing a few palm images (averaged into one "
        "128-D template) and setting a login PIN."
    )

    db = get_db()
    col_a, col_b = st.columns(2)
    with col_a:
        name = st.text_input("Full name", placeholder="e.g. Smridhi")
    with col_b:
        pin = st.text_input(
            "Set a login PIN (4-6 digits)",
            type="password",
            max_chars=6,
            help="Used later to log in as this user and manage the wallet.",
        )

    st.subheader("Capture palm samples")
    st.caption(
        f"Capture {config.ENROLL_SAMPLES} shots. Hold your open palm toward the "
        "camera, filling the frame, with even lighting."
    )

    if "enroll_samples" not in st.session_state:
        st.session_state.enroll_samples = []  # list of (roi, landmarks) pairs

    shot = st.camera_input("Palm camera", key="enroll_cam")
    col1, col2 = st.columns(2)

    with col1:
        if st.button("Add sample", type="primary", disabled=shot is None):
            frame = _pil_to_bgr(Image.open(shot))
            result = detect_palm(frame)
            if not result.found or result.roi is None:
                st.error("No palm detected. Center your open hand and retry.")
            else:
                from palmpay.liveness import check_single_frame

                if not check_single_frame(result.roi):
                    st.warning(
                        "Texture looks too flat (possible print/screen). "
                        "Use a real hand in good lighting."
                    )
                else:
                    st.session_state.enroll_samples.append(
                        (result.roi, result.landmarks_px)
                    )
                    st.success(
                        f"Sample {len(st.session_state.enroll_samples)}/"
                        f"{config.ENROLL_SAMPLES} captured."
                    )
                    st.image(_bgr_to_rgb(result.annotated), caption="Detected palm", width=320)

    with col2:
        if st.button("Reset samples", disabled=not st.session_state.enroll_samples):
            st.session_state.enroll_samples = []
            st.info("Samples cleared.")

    n = len(st.session_state.enroll_samples)
    st.progress(min(n / config.ENROLL_SAMPLES, 1.0), text=f"{n}/{config.ENROLL_SAMPLES} samples")

    pin_ok = pin.isdigit() and 4 <= len(pin) <= 6
    enough = n >= config.ENROLL_SAMPLES
    can_enroll = enough and bool(name.strip()) and pin_ok

    if st.button("Enroll user", type="primary", disabled=not can_enroll):
        if db.name_exists(name):
            st.error(f"A user named '{name}' already exists.")
            return
        embedder = get_embedder()
        template = embedder.embed_batch_mean(st.session_state.enroll_samples)
        user_id = db.enroll_user(name.strip(), template, pin=pin)
        st.session_state.enroll_samples = []
        st.success(
            f"Enrolled '{name}' (ID {user_id}) with a "
            f"{config.CURRENCY_SYMBOL}{config.DEFAULT_WALLET_BALANCE:,.0f} wallet. "
            "You can now log in via **User Login**."
        )
        st.balloons()

    if not enough:
        st.info("Capture more samples to enable enrollment.")
    elif not name.strip():
        st.info("Enter a name to enable enrollment.")
    elif not pin_ok:
        st.info("Set a 4-6 digit numeric PIN to enable enrollment.")


# ---------------------------------------------------------------------------
# Page: Make Payment (public)
# ---------------------------------------------------------------------------
def page_payment() -> None:
    st.header("Make a Payment")

    db = get_db()
    enrolled = db.get_all_embeddings()
    if not enrolled:
        st.warning("No users enrolled yet. Go to **Enroll Palm** first.")
        return

    amount = st.number_input(
        f"Amount ({config.CURRENCY})",
        min_value=0.0,
        max_value=float(config.TRANSACTION_CAP * 2),  # allow over-cap to demo rejection
        value=500.0,
        step=50.0,
        help=f"Hard cap is {config.CURRENCY_SYMBOL}{config.TRANSACTION_CAP:,.0f} per scan.",
    )
    if amount > config.TRANSACTION_CAP:
        st.warning(
            f"Amount exceeds the {config.CURRENCY_SYMBOL}{config.TRANSACTION_CAP:,.0f} "
            "cap and will be rejected (useful to demo the limit)."
        )

    st.subheader("Scan your palm")
    st.caption(
        "Hold your open palm toward the camera, filling the frame, in even "
        "lighting, then capture."
    )

    shot = st.camera_input("Palm scan", key="pay_cam")

    if st.button("Authorize payment", type="primary", disabled=shot is None):
        _run_payment(db, enrolled, amount, shot)


def _run_payment(db, enrolled, amount, shot) -> None:
    from palmpay import liveness as liveness_mod
    from palmpay import matcher
    from palmpay.payment import PaymentEngine

    detector = get_detector()
    embedder = get_embedder()

    frame = _pil_to_bgr(Image.open(shot))
    result = detector.process(frame, draw=True)
    if not result.found or result.roi is None:
        st.error("No palm detected in the captured image. Try again.")
        return

    annotated_preview = result.annotated
    liveness = liveness_mod.evaluate_roi(result.roi)
    query = embedder.embed(result.roi, result.landmarks_px)
    match = matcher.match(query, enrolled)

    engine = PaymentEngine(db)
    payment = engine.process(
        amount=amount,
        match=match,
        is_live=liveness.is_live,
        liveness_reason=liveness.reason,
    )

    # ---- Display ----
    left, right = st.columns([1, 1])
    with left:
        if annotated_preview is not None:
            st.image(_bgr_to_rgb(annotated_preview), caption="Detected palm", width=320)
    with right:
        st.markdown("**Liveness** (" f"{liveness.passed_signals}/3 signals passed)")
        st.write(f"- Live: {'✅' if liveness.is_live else '❌'} — {liveness.reason}")
        st.write(
            f"- Texture entropy: `{liveness.texture_entropy:.2f}` "
            f"(min {config.LBP_ENTROPY_MIN}) {'✅' if liveness.texture_ok else '❌'}"
        )
        st.write(
            f"- Sharpness: `{liveness.sharpness:.1f}` "
            f"(min {config.SHARPNESS_MIN}) {'✅' if liveness.sharpness_ok else '❌'}"
        )
        st.write(
            f"- Saturation: `{liveness.saturation:.1f}` "
            f"({config.SATURATION_MIN}-{config.SATURATION_MAX}) "
            f"{'✅' if liveness.colour_ok else '❌'}"
        )
        st.markdown("**Match**")
        st.write(f"- Best confidence: `{match.confidence_pct:.2f}%` (need {config.MATCH_THRESHOLD*100:.0f}%)")
        if match.matched:
            st.write(f"- Identified as: **{match.name}**")

    if payment.approved:
        st.success(payment.message)
        st.metric(
            "New wallet balance",
            f"{config.CURRENCY_SYMBOL}{payment.new_balance:,.2f}",
        )
        _receipt(payment)
    else:
        st.error(f"[{payment.status.value}] {payment.message}")


def _receipt(result) -> None:
    with st.expander("Transaction receipt", expanded=True):
        st.write(f"**Receipt #** {result.transaction_id}")
        st.write(f"**Payer:** {result.name} (ID {result.user_id})")
        st.write(f"**Amount:** {config.CURRENCY_SYMBOL}{result.amount:,.2f}")
        st.write(f"**Confidence:** {result.confidence:.2f}%")
        st.write(f"**Status:** {result.status.value}")
        st.write(f"**Balance after:** {config.CURRENCY_SYMBOL}{result.new_balance:,.2f}")


# ---------------------------------------------------------------------------
# Transaction table helper (shared by admin + user views)
# ---------------------------------------------------------------------------
def _render_txn_table(txns) -> None:
    import pandas as pd

    rows = [
        {
            "ID": t.id,
            "Time": t.created_at,
            "User": t.name or "—",
            "Amount": f"{config.CURRENCY_SYMBOL}{t.amount:,.2f}",
            "Status": t.status,
            "Confidence": f"{t.confidence:.2f}%" if t.confidence is not None else "—",
            "Detail": t.reason or "",
        }
        for t in txns
    ]
    df = pd.DataFrame(rows)

    approved = sum(1 for t in txns if t.status == "APPROVED")
    total = sum(t.amount for t in txns if t.status == "APPROVED")
    c1, c2, c3 = st.columns(3)
    c1.metric("Total attempts", len(txns))
    c2.metric("Approved", approved)
    c3.metric("Approved volume", f"{config.CURRENCY_SYMBOL}{total:,.2f}")

    st.dataframe(df, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Login pages
# ---------------------------------------------------------------------------
def page_user_login() -> None:
    st.header("User Login")
    st.caption("Log in with the name and PIN you set during enrollment.")
    db = get_db()
    from palmpay import auth

    name = st.text_input("Name")
    pin = st.text_input("PIN", type="password", max_chars=6)
    if st.button("Log in", type="primary", disabled=not (name and pin)):
        user = auth.verify_user(db, name, pin)
        if user is None:
            st.error("Invalid name or PIN.")
        else:
            st.session_state.role = "user"
            st.session_state.user_id = user.id
            st.session_state.user_name = user.name
            st.rerun()


def page_admin_login() -> None:
    st.header("Admin Login")
    st.caption("Single admin account. Default: admin / admin123.")
    from palmpay import auth

    username = st.text_input("Username")
    password = st.text_input("Password", type="password")
    if st.button("Log in", type="primary", disabled=not (username and password)):
        if auth.verify_admin(username, password):
            st.session_state.role = "admin"
            st.rerun()
        else:
            st.error("Invalid admin credentials.")


# ---------------------------------------------------------------------------
# Admin area
# ---------------------------------------------------------------------------
def page_admin() -> None:
    st.header("Admin — Enrolled Users")
    db = get_db()
    users = db.list_users()
    if not users:
        st.info("No users enrolled.")
        return

    import pandas as pd

    df = pd.DataFrame(
        [
            {
                "ID": u.id,
                "Name": u.name,
                "Wallet": f"{config.CURRENCY_SYMBOL}{u.wallet_balance:,.2f}",
                "Enrolled": u.created_at,
            }
            for u in users
        ]
    )
    st.dataframe(df, use_container_width=True, hide_index=True)

    st.subheader("Remove user")
    options = {f"{u.name} (ID {u.id})": u.id for u in users}
    sel_del = st.selectbox("User to delete", list(options.keys()), key="del")
    if st.button("Delete user", type="secondary"):
        db.delete_user(options[sel_del])
        st.warning(f"Deleted {sel_del}.")
        st.rerun()


def page_admin_transactions() -> None:
    st.header("All Transactions")
    db = get_db()
    txns = db.list_transactions(limit=500)
    if not txns:
        st.info("No transactions yet.")
        return
    _render_txn_table(txns)


# ---------------------------------------------------------------------------
# User area
# ---------------------------------------------------------------------------
def page_user_transactions() -> None:
    db = get_db()
    uid = st.session_state.user_id
    user = db.get_user(uid)
    if user is None:
        st.error("Your account no longer exists. Please log in again.")
        _logout()
        st.rerun()
        return

    st.header(f"My Transactions — {user.name}")
    st.metric("Wallet balance", f"{config.CURRENCY_SYMBOL}{user.wallet_balance:,.2f}")

    txns = db.list_transactions_for_user(uid, limit=500)
    if not txns:
        st.info("You have no transactions yet.")
        return
    _render_txn_table(txns)


def page_user_wallet() -> None:
    db = get_db()
    uid = st.session_state.user_id
    user = db.get_user(uid)
    if user is None:
        st.error("Your account no longer exists. Please log in again.")
        _logout()
        st.rerun()
        return

    st.header("Wallet Top-up")
    st.metric("Current balance", f"{config.CURRENCY_SYMBOL}{user.wallet_balance:,.2f}")

    amount = st.number_input(
        "Amount to add", min_value=0.0, value=1000.0, step=100.0
    )
    if st.button("Add money", type="primary", disabled=amount <= 0):
        new_bal = db.top_up(uid, amount)
        db.log_transaction(
            amount=amount,
            status="TOPUP",
            user_id=uid,
            name=user.name,
            reason=f"Wallet top-up of {config.CURRENCY_SYMBOL}{amount:,.2f}",
        )
        st.success(
            f"Added {config.CURRENCY_SYMBOL}{amount:,.2f}. "
            f"New balance: {config.CURRENCY_SYMBOL}{new_bal:,.2f}."
        )
        st.rerun()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    _init_state()
    page = sidebar()

    role = st.session_state.role
    if role == "admin":
        if page == "Admin":
            page_admin()
        elif page == "Transactions":
            page_admin_transactions()
    elif role == "user":
        if page == "My Transactions":
            page_user_transactions()
        elif page == "Wallet Top-up":
            page_user_wallet()
    else:
        if page == "Enroll Palm":
            page_enroll()
        elif page == "Make Payment":
            page_payment()
        elif page == "User Login":
            page_user_login()
        elif page == "Admin Login":
            page_admin_login()


if __name__ == "__main__":
    main()
