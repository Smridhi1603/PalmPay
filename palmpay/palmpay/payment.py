"""Simulated payment engine with biometric + risk-control gating.

Decision order (mirrors the synopsis flowchart):

    1. Liveness must pass            -> else SPOOF_DETECTED
    2. Palm must match >= 98%        -> else USER_UNRECOGNIZED
    3. Amount must be > 0            -> else INVALID_AMOUNT
    4. Amount must be <= ₹2,000      -> else LIMIT_EXCEEDED
    5. Wallet must cover the amount  -> else INSUFFICIENT_FUNDS
    6. Otherwise                     -> APPROVED (deduct + log receipt)

Every attempt is written to the transaction ledger, successful or not, so the
history view doubles as an audit log.
"""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Optional

import config
from .database import Database
from .matcher import MatchResult


class PaymentStatus(str, Enum):
    APPROVED = "APPROVED"
    SPOOF_DETECTED = "SPOOF_DETECTED"
    USER_UNRECOGNIZED = "USER_UNRECOGNIZED"
    LIMIT_EXCEEDED = "LIMIT_EXCEEDED"
    INSUFFICIENT_FUNDS = "INSUFFICIENT_FUNDS"
    INVALID_AMOUNT = "INVALID_AMOUNT"


@dataclass
class PaymentResult:
    status: PaymentStatus
    approved: bool
    amount: float
    message: str
    user_id: Optional[int] = None
    name: Optional[str] = None
    confidence: Optional[float] = None
    new_balance: Optional[float] = None
    transaction_id: Optional[int] = None


class PaymentEngine:
    def __init__(self, db: Database) -> None:
        self.db = db

    def process(
        self,
        amount: float,
        match: MatchResult,
        is_live: bool,
        liveness_reason: str = "",
    ) -> PaymentResult:
        """Run the full gated payment decision and log the outcome."""
        confidence = match.confidence_pct if match else None

        # 1) Liveness gate -------------------------------------------------
        if not is_live:
            return self._reject(
                PaymentStatus.SPOOF_DETECTED,
                amount,
                f"Liveness check failed. {liveness_reason}".strip(),
                confidence=confidence,
            )

        # 2) Identity gate -------------------------------------------------
        if not match or not match.matched:
            best = match.confidence_pct if match else 0.0
            return self._reject(
                PaymentStatus.USER_UNRECOGNIZED,
                amount,
                f"No enrolled palm matched (best {best:.2f}%, "
                f"need {config.MATCH_THRESHOLD * 100:.0f}%).",
                confidence=confidence,
            )

        # 3) Amount sanity -------------------------------------------------
        if amount is None or amount <= 0:
            return self._reject(
                PaymentStatus.INVALID_AMOUNT,
                amount or 0.0,
                "Amount must be greater than zero.",
                user_id=match.user_id,
                name=match.name,
                confidence=confidence,
            )

        # 4) Hard transaction cap -----------------------------------------
        if amount > config.TRANSACTION_CAP:
            return self._reject(
                PaymentStatus.LIMIT_EXCEEDED,
                amount,
                f"Amount {config.CURRENCY_SYMBOL}{amount:,.2f} exceeds the "
                f"{config.CURRENCY_SYMBOL}{config.TRANSACTION_CAP:,.0f} per-scan limit.",
                user_id=match.user_id,
                name=match.name,
                confidence=confidence,
            )

        # 5) Funds check ---------------------------------------------------
        balance = self.db.get_balance(match.user_id)
        if balance is None:
            return self._reject(
                PaymentStatus.USER_UNRECOGNIZED,
                amount,
                "Matched user not found in database.",
                confidence=confidence,
            )
        if amount > balance:
            return self._reject(
                PaymentStatus.INSUFFICIENT_FUNDS,
                amount,
                f"Insufficient wallet balance "
                f"({config.CURRENCY_SYMBOL}{balance:,.2f} available).",
                user_id=match.user_id,
                name=match.name,
                confidence=confidence,
            )

        # 6) Approve: deduct + log ----------------------------------------
        new_balance = self.db.adjust_balance(match.user_id, -amount)
        message = (
            f"Payment of {config.CURRENCY_SYMBOL}{amount:,.2f} approved for "
            f"{match.name}. New balance: {config.CURRENCY_SYMBOL}{new_balance:,.2f}."
        )
        txn_id = self.db.log_transaction(
            amount=amount,
            status=PaymentStatus.APPROVED.value,
            user_id=match.user_id,
            name=match.name,
            confidence=confidence,
            reason=message,
        )
        return PaymentResult(
            status=PaymentStatus.APPROVED,
            approved=True,
            amount=amount,
            message=message,
            user_id=match.user_id,
            name=match.name,
            confidence=confidence,
            new_balance=new_balance,
            transaction_id=txn_id,
        )

    # ------------------------------------------------------------------
    def _reject(
        self,
        status: PaymentStatus,
        amount: float,
        message: str,
        user_id: Optional[int] = None,
        name: Optional[str] = None,
        confidence: Optional[float] = None,
    ) -> PaymentResult:
        txn_id = self.db.log_transaction(
            amount=amount or 0.0,
            status=status.value,
            user_id=user_id,
            name=name,
            confidence=confidence,
            reason=message,
        )
        return PaymentResult(
            status=status,
            approved=False,
            amount=amount or 0.0,
            message=message,
            user_id=user_id,
            name=name,
            confidence=confidence,
            transaction_id=txn_id,
        )
