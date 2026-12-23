"""Password hashing helpers for the demonstration administrator account."""

import hashlib
import hmac
import secrets


def hash_password(password: str, salt: bytes | None = None) -> tuple[bytes, bytes]:
    """Return a random salt and a PBKDF2-HMAC-SHA256 password hash."""
    actual_salt = salt or secrets.token_bytes(16)
    password_hash = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), actual_salt, 310_000
    )
    return actual_salt, password_hash


def verify_password(password: str, salt: bytes, expected_hash: bytes) -> bool:
    """Compare a candidate password hash without timing-sensitive equality."""
    _, candidate_hash = hash_password(password, salt)
    return hmac.compare_digest(candidate_hash, expected_hash)
