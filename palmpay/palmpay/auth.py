"""Authentication helpers.

Admin
-----
There is exactly ONE admin account. Its credentials are fixed for the
application and cannot be created/duplicated through the UI. Defaults are
`admin` / `admin123`, overridable via the environment variables
`PALMPAY_ADMIN_USER` and `PALMPAY_ADMIN_PASSWORD` for deployments.

User
----
Users authenticate with the name they enrolled under plus the PIN they set at
enrollment. PIN verification lives in the database layer (salted hash); this
module just exposes a thin wrapper so the UI has a single auth entry point.
"""
from __future__ import annotations

import hmac
import os
from typing import Optional

from .database import Database, User

# Single, fixed admin identity. Overridable via env for real deployments.
ADMIN_USERNAME = os.environ.get("PALMPAY_ADMIN_USER", "admin")
ADMIN_PASSWORD = os.environ.get("PALMPAY_ADMIN_PASSWORD", "admin123")


def verify_admin(username: str, password: str) -> bool:
    """Constant-time check against the single admin credential pair."""
    if username is None or password is None:
        return False
    user_ok = hmac.compare_digest(username.strip(), ADMIN_USERNAME)
    pass_ok = hmac.compare_digest(password, ADMIN_PASSWORD)
    return user_ok and pass_ok


def verify_user(db: Database, name: str, pin: str) -> Optional[User]:
    """Return the authenticated User, or None if name/PIN is wrong."""
    if not name or not pin:
        return None
    return db.verify_user_login(name, pin)
