"""Password for the bot settings page. The owner picks it on first visit; only a salted hash is kept."""
from __future__ import annotations

import hashlib
import hmac
import secrets
import time

from .db import Store

COOKIE = "mb_session"
SESSION_S = 30 * 24 * 3600
ITERATIONS = 240_000


def _secret(store: Store) -> bytes:
    s = store.get("session_secret")
    if not s:
        s = secrets.token_hex(32)
        store.put("session_secret", s)
    return bytes.fromhex(s)


def has_password(store: Store) -> bool:
    return bool(store.get("password"))


def set_password(store: Store, password: str) -> None:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    store.put("password", {"salt": salt.hex(), "hash": digest.hex(), "iter": ITERATIONS})
    store.put("session_secret", secrets.token_hex(32))   # a new password logs out every old session


def check_password(store: Store, password: str) -> bool:
    rec = store.get("password")
    if not rec:
        return False
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(rec["salt"]), rec["iter"])
    return hmac.compare_digest(digest.hex(), rec["hash"])


def make_token(store: Store) -> str:
    exp = str(int(time.time()) + SESSION_S)
    sig = hmac.new(_secret(store), exp.encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"


def valid_token(store: Store, token: str | None) -> bool:
    if not token or "." not in token:
        return False
    exp, sig = token.split(".", 1)
    good = hmac.new(_secret(store), exp.encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, good) and exp.isdigit() and int(exp) > time.time()
