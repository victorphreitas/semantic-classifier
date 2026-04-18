"""
auth/dependencies.py — FastAPI dependency functions for auth and tenancy.

Tenant isolation strategy: ORM-scoped queries (chosen over PostgreSQL RLS).
Every read/write query in application code MUST receive tenant_id from
get_current_tenant() and filter by it.  See RUNBOOK.md for rationale.

Public dependencies (importable by route modules):
  get_current_user()     → User (requires valid session cookie)
  get_current_tenant()   → Organization (derived from session)
  require_role(*roles)   → raises 403 if user's role is not in the set
  get_api_key_tenant()   → Organization (from X-API-Key header)
"""

import uuid
from functools import wraps

from fastapi import Cookie, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from auth.security import decode_session_token, hash_api_key
from db import get_db
from models import ApiKey, Organization, User


# ---------------------------------------------------------------------------
# Session-based auth (browser / dashboard)
# ---------------------------------------------------------------------------

def get_current_user(
    session_token: str | None = Cookie(default=None),
    db: Session = Depends(get_db),
) -> User:
    """
    Decode the signed session cookie and return the authenticated User.
    Raises 401 if the cookie is absent, expired, or tampered.
    """
    if not session_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated.",
        )

    payload = decode_session_token(session_token)
    if payload is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid.",
        )

    user = (
        db.query(User)
        .filter(
            User.id == uuid.UUID(payload["user_id"]),
            User.is_active.is_(True),
        )
        .first()
    )
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated.",
        )
    return user


def get_current_tenant(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Organization:
    org = (
        db.query(Organization)
        .filter(
            Organization.id == user.tenant_id,
            Organization.is_active.is_(True),
        )
        .first()
    )
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization not found or deactivated.",
        )
    return org


def require_role(*allowed_roles: str):
    """
    Dependency factory that enforces role access.

    Usage:
        @router.post("/admin-only")
        async def endpoint(user: User = Depends(require_role("admin"))):
            ...
    """
    def _dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role '{user.role}' is not permitted for this action.",
            )
        return user

    return _dependency


# ---------------------------------------------------------------------------
# API-key auth (webhook / programmatic ingest)
# ---------------------------------------------------------------------------

def get_api_key_tenant(
    x_api_key: str | None = Header(default=None, alias="X-API-Key"),
    db: Session = Depends(get_db),
) -> Organization:
    """
    Authenticate a request using the X-API-Key header.

    Looks up the SHA-256 hash of the supplied key in api_keys, returns the
    owning Organization.  Raises 401 on missing/invalid key.
    """
    if not x_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="X-API-Key header is required.",
        )

    key_hash = hash_api_key(x_api_key)
    api_key_row = (
        db.query(ApiKey)
        .filter(ApiKey.key_hash == key_hash, ApiKey.is_active.is_(True))
        .first()
    )
    if api_key_row is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or revoked API key.",
        )

    # Record last-used timestamp without blocking the request on failure.
    try:
        from datetime import datetime
        api_key_row.last_used_at = datetime.utcnow()
        db.commit()
    except Exception:
        db.rollback()

    org = (
        db.query(Organization)
        .filter(
            Organization.id == api_key_row.tenant_id,
            Organization.is_active.is_(True),
        )
        .first()
    )
    if org is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Organization not found or deactivated.",
        )
    return org
