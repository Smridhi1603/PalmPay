"""SQLite persistence layer.

Tables
------
users        : enrolled identities + wallet balance
embeddings   : one 128-D palm template per user (stored as float32 blob)
transactions : append-only ledger of every payment attempt

Embeddings are kept as raw float32 bytes; for this prototype a linear scan +
cosine similarity in Python is more than fast enough. Swapping to Qdrant later
only requires changing `get_all_embeddings` / enrollment write paths.
"""
from __future__ import annotations

import hashlib
import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime
from typing import List, Optional, Tuple

import numpy as np

import config


def _hash_pin(pin: str, salt: bytes) -> str:
    """Salted SHA-256 of a PIN, returned as hex. Stored as 'salt_hex:hash_hex'."""
    digest = hashlib.sha256(salt + pin.encode("utf-8")).hexdigest()
    return f"{salt.hex()}:{digest}"


def make_pin_hash(pin: str) -> str:
    return _hash_pin(pin, os.urandom(16))


def verify_pin_hash(pin: str, stored: Optional[str]) -> bool:
    if not stored or ":" not in stored:
        return False
    salt_hex, _ = stored.split(":", 1)
    try:
        salt = bytes.fromhex(salt_hex)
    except ValueError:
        return False
    return _hash_pin(pin, salt) == stored


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------
_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    name            TEXT NOT NULL,
    wallet_balance  REAL NOT NULL DEFAULT 0,
    pin_hash        TEXT,
    created_at      TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS embeddings (
    user_id    INTEGER NOT NULL,
    dim        INTEGER NOT NULL,
    vector     BLOB NOT NULL,
    created_at TEXT NOT NULL,
    PRIMARY KEY (user_id),
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
);

CREATE TABLE IF NOT EXISTS transactions (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    name        TEXT,
    amount      REAL NOT NULL,
    status      TEXT NOT NULL,
    confidence  REAL,
    reason      TEXT,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL
);
"""


@dataclass
class User:
    id: int
    name: str
    wallet_balance: float
    created_at: str
    has_pin: bool = False


@dataclass
class Transaction:
    id: int
    user_id: Optional[int]
    name: Optional[str]
    amount: float
    status: str
    confidence: Optional[float]
    reason: Optional[str]
    created_at: str


def _now() -> str:
    return datetime.now().strftime("%Y-%m-%d %H:%M:%S")


class Database:
    def __init__(self, path: str = config.DB_PATH) -> None:
        self.path = path
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _init_schema(self) -> None:
        # executescript() implicitly commits, so the CREATE TABLE statements are
        # durable before _migrate() runs its ALTER/UPDATE. We then commit again
        # explicitly so a brand-new database always ends up with its tables,
        # even if something downstream short-circuits.
        conn = self._connect()
        try:
            conn.executescript(_SCHEMA)
            self._migrate(conn)
            conn.commit()
        finally:
            conn.close()

    def ensure_schema(self) -> bool:
        """(Re)create tables if the 'users' table is missing. Returns True if a
        rebuild was needed. Safe to call anytime; used to recover from a DB file
        that was swapped out from under a cached connection."""
        conn = self._connect()
        try:
            row = conn.execute(
                "SELECT name FROM sqlite_master WHERE type='table' AND name='users'"
            ).fetchone()
        finally:
            conn.close()
        if row is None:
            self._init_schema()
            return True
        return False

    @staticmethod
    def _migrate(conn: sqlite3.Connection) -> None:
        """Add columns introduced after the first release (idempotent)."""
        cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
        if "pin_hash" not in cols:
            conn.execute("ALTER TABLE users ADD COLUMN pin_hash TEXT")

        # Users enrolled before PINs existed get a default PIN so they can log
        # in. Default is config.DEFAULT_USER_PIN (announce this to such users).
        rows = conn.execute(
            "SELECT id FROM users WHERE pin_hash IS NULL OR pin_hash = ''"
        ).fetchall()
        if rows:
            default_hash = make_pin_hash(config.DEFAULT_USER_PIN)
            for r in rows:
                # A fresh salt per user even for the same default PIN.
                conn.execute(
                    "UPDATE users SET pin_hash = ? WHERE id = ?",
                    (make_pin_hash(config.DEFAULT_USER_PIN), r["id"]),
                )
            _ = default_hash  # (kept for clarity; per-user hash used above)

    # ------------------------------------------------------------------
    # Users + enrollment
    # ------------------------------------------------------------------
    def enroll_user(
        self,
        name: str,
        embedding: np.ndarray,
        pin: str,
        initial_balance: float = config.DEFAULT_WALLET_BALANCE,
    ) -> int:
        """Create a user with a login PIN and palm template. Returns user id."""
        vec = np.asarray(embedding, dtype=np.float32)
        blob = vec.tobytes()
        now = _now()
        pin_hash = make_pin_hash(pin)
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO users (name, wallet_balance, pin_hash, created_at) "
                "VALUES (?, ?, ?, ?)",
                (name.strip(), float(initial_balance), pin_hash, now),
            )
            user_id = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO embeddings (user_id, dim, vector, created_at) "
                "VALUES (?, ?, ?, ?)",
                (user_id, int(vec.shape[0]), blob, now),
            )
        return user_id

    def get_user_by_name(self, name: str) -> Optional[User]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(name) = lower(?) LIMIT 1",
                (name.strip(),),
            ).fetchone()
        return _row_to_user(row) if row else None

    def verify_user_login(self, name: str, pin: str) -> Optional[User]:
        """Return the User if name + PIN match, else None."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE lower(name) = lower(?) LIMIT 1",
                (name.strip(),),
            ).fetchone()
        if row is None:
            return None
        if not verify_pin_hash(pin, row["pin_hash"]):
            return None
        return _row_to_user(row)

    def get_user(self, user_id: int) -> Optional[User]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()
        return _row_to_user(row) if row else None

    def list_users(self) -> List[User]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM users ORDER BY id"
            ).fetchall()
        return [_row_to_user(r) for r in rows]

    def name_exists(self, name: str) -> bool:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT 1 FROM users WHERE lower(name) = lower(?) LIMIT 1",
                (name.strip(),),
            ).fetchone()
        return row is not None

    def get_all_embeddings(self) -> List[Tuple[int, str, np.ndarray]]:
        """Return [(user_id, name, embedding)] for every enrolled user."""
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT e.user_id, u.name, e.vector, e.dim "
                "FROM embeddings e JOIN users u ON u.id = e.user_id"
            ).fetchall()
        out: List[Tuple[int, str, np.ndarray]] = []
        for r in rows:
            vec = np.frombuffer(r["vector"], dtype=np.float32, count=r["dim"])
            out.append((int(r["user_id"]), r["name"], vec.copy()))
        return out

    def delete_user(self, user_id: int) -> None:
        with self._connect() as conn:
            conn.execute("DELETE FROM embeddings WHERE user_id = ?", (user_id,))
            conn.execute("DELETE FROM users WHERE id = ?", (user_id,))

    # ------------------------------------------------------------------
    # Wallet
    # ------------------------------------------------------------------
    def get_balance(self, user_id: int) -> Optional[float]:
        user = self.get_user(user_id)
        return user.wallet_balance if user else None

    def adjust_balance(self, user_id: int, delta: float) -> float:
        """Apply a signed delta to the wallet. Returns the new balance."""
        with self._connect() as conn:
            row = conn.execute(
                "SELECT wallet_balance FROM users WHERE id = ?", (user_id,)
            ).fetchone()
            if row is None:
                raise ValueError(f"No user with id {user_id}")
            new_balance = float(row["wallet_balance"]) + float(delta)
            conn.execute(
                "UPDATE users SET wallet_balance = ? WHERE id = ?",
                (new_balance, user_id),
            )
        return new_balance

    def top_up(self, user_id: int, amount: float) -> float:
        return self.adjust_balance(user_id, abs(amount))

    # ------------------------------------------------------------------
    # Transactions
    # ------------------------------------------------------------------
    def log_transaction(
        self,
        amount: float,
        status: str,
        user_id: Optional[int] = None,
        name: Optional[str] = None,
        confidence: Optional[float] = None,
        reason: Optional[str] = None,
    ) -> int:
        with self._connect() as conn:
            cur = conn.execute(
                "INSERT INTO transactions "
                "(user_id, name, amount, status, confidence, reason, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?)",
                (user_id, name, float(amount), status, confidence, reason, _now()),
            )
            return int(cur.lastrowid)

    def list_transactions(self, limit: int = 100) -> List[Transaction]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transactions ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [_row_to_txn(r) for r in rows]

    def list_transactions_for_user(
        self, user_id: int, limit: int = 100
    ) -> List[Transaction]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM transactions WHERE user_id = ? "
                "ORDER BY id DESC LIMIT ?",
                (user_id, limit),
            ).fetchall()
        return [_row_to_txn(r) for r in rows]


def _row_to_user(row: sqlite3.Row) -> User:
    keys = row.keys()
    pin_hash = row["pin_hash"] if "pin_hash" in keys else None
    return User(
        id=int(row["id"]),
        name=row["name"],
        wallet_balance=float(row["wallet_balance"]),
        created_at=row["created_at"],
        has_pin=bool(pin_hash),
    )


def _row_to_txn(row: sqlite3.Row) -> Transaction:
    return Transaction(
        id=int(row["id"]),
        user_id=row["user_id"],
        name=row["name"],
        amount=float(row["amount"]),
        status=row["status"],
        confidence=row["confidence"],
        reason=row["reason"],
        created_at=row["created_at"],
    )
