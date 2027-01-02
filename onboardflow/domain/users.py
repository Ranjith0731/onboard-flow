"""Who is using the system, and how passwords are protected. Pure Python, standard library only."""

import hashlib
import hmac
import secrets
from dataclasses import dataclass

MIN_PASSWORD = 8


@dataclass(frozen=True)
class User:
    email: str
    role: str


def hash_password(password: str, salt: bytes | None = None) -> str:
    """scrypt is slow on purpose, and the random salt makes equal passwords look different."""
    salt = salt or secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def password_matches(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)
