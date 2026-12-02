"""Cosine-similarity matching against enrolled palm embeddings."""
from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Tuple

import numpy as np

import config


@dataclass
class MatchResult:
    matched: bool
    user_id: Optional[int]
    name: Optional[str]
    score: float            # best cosine similarity in [0, 1]
    threshold: float

    @property
    def confidence_pct(self) -> float:
        return round(self.score * 100.0, 2)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    """Cosine similarity for (ideally) L2-normalized vectors."""
    na = np.linalg.norm(a)
    nb = np.linalg.norm(b)
    if na == 0 or nb == 0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def match(
    query: np.ndarray,
    enrolled: List[Tuple[int, str, np.ndarray]],
    threshold: float = config.MATCH_THRESHOLD,
) -> MatchResult:
    """Find the best-matching enrolled palm for a query embedding.

    `enrolled` is a list of (user_id, name, embedding) tuples.
    """
    best_score = -1.0
    best_id: Optional[int] = None
    best_name: Optional[str] = None

    for user_id, name, emb in enrolled:
        score = cosine_similarity(query, emb)
        if score > best_score:
            best_score = score
            best_id = user_id
            best_name = name

    # Clamp into [0, 1] for a clean confidence reading.
    best_score = max(0.0, min(1.0, best_score))
    matched = best_id is not None and best_score >= threshold

    return MatchResult(
        matched=matched,
        user_id=best_id if matched else None,
        name=best_name if matched else None,
        score=best_score,
        threshold=threshold,
    )
