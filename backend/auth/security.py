"""
auth/security.py — Cryptographic utilities.

  • Passwords: bcrypt via passlib
  • Session tokens: itsdangerous URLSafeTimedSerializer (signed cookies)
  • Invitation / reset tokens: itsdangerous TimedSerializer (one-time links)
  • API keys: random 32-byte URL-safe token; stored as SHA-256 hex digest
"""

import hashlib
import os
import secrets

from itsdangerous import (
    BadSignature,
    SignatureExpired,
    TimedSerializer,
    URLSafeTimedSerializer,
)
from passlib.context import CryptContext

# ---------------------------------------------------------------------------
# Configuration — read from environment with safe defaults for local dev.
# ---------------------------------------------------------------------------
SECRET_KEY        = os.environ.get("SECRET_KEY", "change-me-in-production-use-32-random-bytes")
SESSION_MAX_AGE   = int(os.environ.get("SESSION_MAX_AGE_SECONDS", str(7 * 24 * 3600)))  # 7 days
INVITE_TOKEN_TTL  = int(os.environ.get("INVITE_TOKEN_TTL_SECONDS", str(72 * 3600)))     # 72 hours
RESET_TOKEN_TTL   = int(os.environ.get("RESET_TOKEN_TTL_SECONDS",  str(1 * 3600)))      # 1 hour

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

_session_serializer = URLSafeTimedSerializer(SECRET_KEY, salt="session")
_invite_serializer  = TimedSerializer(SECRET_KEY, salt="invite")
_reset_serializer   = TimedSerializer(SECRET_KEY, salt="reset")

# ---------------------------------------------------------------------------
# Password helpers
# ---------------------------------------------------------------------------

def hash_password(plain: str) -> str:
    return _pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    return _pwd_context.verify(plain, hashed)


# ---------------------------------------------------------------------------
# Session token helpers (stored in HTTP-only cookie)
# ---------------------------------------------------------------------------

def create_session_token(user_id: str, tenant_id: str) -> str:
    return _session_serializer.dumps({"user_id": user_id, "tenant_id": tenant_id})


def decode_session_token(token: str) -> dict | None:
    """Returns payload dict or None if expired / invalid."""
    try:
        return _session_serializer.loads(token, max_age=SESSION_MAX_AGE)
    except (SignatureExpired, BadSignature):
        return None


# ---------------------------------------------------------------------------
# Invitation token helpers
# ---------------------------------------------------------------------------

def create_invite_token(tenant_id: str, email: str, role: str) -> str:
    return _invite_serializer.dumps({"tenant_id": tenant_id, "email": email, "role": role})


def decode_invite_token(token: str) -> dict | None:
    try:
        return _invite_serializer.loads(token, max_age=INVITE_TOKEN_TTL)
    except (SignatureExpired, BadSignature):
        return None


# ---------------------------------------------------------------------------
# Password-reset token helpers
# ---------------------------------------------------------------------------

def create_reset_token(user_id: str) -> str:
    return _reset_serializer.dumps({"user_id": user_id})


def decode_reset_token(token: str) -> dict | None:
    try:
        return _reset_serializer.loads(token, max_age=RESET_TOKEN_TTL)
    except (SignatureExpired, BadSignature):
        return None


# ---------------------------------------------------------------------------
# API key helpers
# ---------------------------------------------------------------------------

_API_KEY_PREFIX = "ci_"


def generate_api_key() -> tuple[str, str]:
    """
    Generate a new API key.

    Returns:
        (raw_key, key_hash): raw_key is shown to the admin once and never
        stored; key_hash (SHA-256 hex) is what gets persisted to api_keys.
    """
    raw = _API_KEY_PREFIX + secrets.token_urlsafe(32)
    return raw, hash_api_key(raw)


def hash_api_key(raw_key: str) -> str:
    """SHA-256 is appropriate for high-entropy random tokens (unlike passwords)."""
    return hashlib.sha256(raw_key.encode()).hexdigest()
