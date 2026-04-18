"""
auth/router.py — Session authentication endpoints.

Routes (all mounted under /api/auth):
  POST /signup           — create org + first admin user
  POST /login            — issue session cookie
  POST /logout           — clear session cookie
  POST /forgot-password  — generate reset token (returned in dev, emailed in prod)
  POST /reset-password   — consume reset token and set new password
  POST /invite           — admin: generate invite token for a new team member
  POST /accept-invite    — complete registration from invite link
  POST /api-keys         — admin: create an API key for webhook ingest
  DELETE /api-keys/{id}  — admin: revoke an API key
"""

import os
import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel, EmailStr, field_validator
from sqlalchemy.orm import Session

from auth.dependencies import get_current_tenant, get_current_user, require_role
from auth.security import (
    create_invite_token,
    create_reset_token,
    create_session_token,
    decode_invite_token,
    decode_reset_token,
    generate_api_key,
    hash_password,
    verify_password,
)
from db import get_db
from email_service import invitation_email, password_reset_email, send_transactional
from models import ApiKey, Organization, User

router = APIRouter(prefix="/api/auth", tags=["auth"])

_SLUG_RE = re.compile(r"^[a-z0-9\-]{2,50}$")


# ---------------------------------------------------------------------------
# Request / response schemas
# ---------------------------------------------------------------------------

class SignupRequest(BaseModel):
    org_name:     str
    org_industry: str
    org_slug:     str
    email:        EmailStr
    password:     str

    @field_validator("org_slug")
    @classmethod
    def validate_slug(cls, v: str) -> str:
        if not _SLUG_RE.match(v):
            raise ValueError("slug must be 2–50 lowercase alphanumeric characters or hyphens")
        return v

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        return v


class LoginRequest(BaseModel):
    email:    EmailStr
    password: str


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token:        str
    new_password: str

    @field_validator("new_password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        return v


class InviteRequest(BaseModel):
    email: EmailStr
    role:  str

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        if v not in ("admin", "executive", "analyst"):
            raise ValueError("role must be admin, executive, or analyst")
        return v


class AcceptInviteRequest(BaseModel):
    token:    str
    password: str

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 8:
            raise ValueError("password must be at least 8 characters")
        return v


class CreateApiKeyRequest(BaseModel):
    label: str | None = None


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@router.post("/signup", status_code=status.HTTP_201_CREATED)
def signup(req: SignupRequest, db: Session = Depends(get_db)):
    """Create a new organization and its first admin user."""
    if db.query(Organization).filter(Organization.slug == req.org_slug).first():
        raise HTTPException(status_code=409, detail="Organization slug already taken.")

    org = Organization(
        name=req.org_name,
        industry=req.org_industry,
        slug=req.org_slug,
    )
    db.add(org)
    db.flush()  # get org.id before inserting user

    existing = (
        db.query(User)
        .filter(User.tenant_id == org.id, User.email == req.email)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered for this organization.")

    user = User(
        tenant_id=org.id,
        email=req.email,
        hashed_password=hash_password(req.password),
        role="admin",
    )
    db.add(user)
    db.commit()

    return {"message": "Organization and admin user created.", "org_id": str(org.id)}


@router.post("/login")
def login(req: LoginRequest, response: Response, db: Session = Depends(get_db)):
    """Authenticate and set an HTTP-only session cookie."""
    user = (
        db.query(User)
        .filter(User.email == req.email, User.is_active.is_(True))
        .first()
    )
    if user is None or not verify_password(req.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid credentials.")

    token = create_session_token(str(user.id), str(user.tenant_id))
    response.set_cookie(
        key="session_token",
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,    # set to True in production (HTTPS only)
        max_age=7 * 24 * 3600,
    )
    return {"message": "Logged in.", "role": user.role, "tenant_id": str(user.tenant_id)}


@router.post("/logout")
def logout(response: Response):
    """Clear the session cookie."""
    response.delete_cookie("session_token")
    return {"message": "Logged out."}


@router.post("/forgot-password")
def forgot_password(req: ForgotPasswordRequest, db: Session = Depends(get_db)):
    """
    Generate a password-reset token.
    In production: send via email. In development: returned in the response body.
    """
    user = db.query(User).filter(User.email == req.email, User.is_active.is_(True)).first()
    # Always return 200 to avoid email enumeration.
    if user is None:
        return {"message": "If that email is registered, a reset link has been sent."}

    token = create_reset_token(str(user.id))
    html, text = password_reset_email(token)
    send_transactional(
        to=req.email,
        subject="Redefinição de senha — Auris Intelligence",
        html=html,
        text=text,
    )
    response: dict = {"message": "If that email is registered, a reset link has been sent."}
    if not os.getenv("RESEND_API_KEY"):
        response["dev_reset_token"] = token   # REMOVE in production
    return response


@router.post("/reset-password")
def reset_password(req: ResetPasswordRequest, db: Session = Depends(get_db)):
    payload = decode_reset_token(req.token)
    if payload is None:
        raise HTTPException(status_code=400, detail="Reset token is invalid or expired.")

    user = db.query(User).filter(User.id == uuid.UUID(payload["user_id"])).first()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found.")

    user.hashed_password = hash_password(req.new_password)
    db.commit()
    return {"message": "Password updated."}


@router.post("/invite", dependencies=[Depends(require_role("admin"))])
def invite(
    req: InviteRequest,
    user: User = Depends(get_current_user),
):
    """
    Generate an invitation token for a new team member.
    In production: send via email. In development: returned in the response body.
    """
    token = create_invite_token(str(user.tenant_id), req.email, req.role)
    html, text = invitation_email(token, req.role)
    send_transactional(
        to=req.email,
        subject="Convite para Auris Intelligence",
        html=html,
        text=text,
    )
    response: dict = {"message": f"Invitation created for {req.email} with role '{req.role}'."}
    if not os.getenv("RESEND_API_KEY"):
        response["dev_invite_token"] = token   # REMOVE in production
    return response


@router.post("/accept-invite", status_code=status.HTTP_201_CREATED)
def accept_invite(req: AcceptInviteRequest, db: Session = Depends(get_db)):
    """Complete registration from an invite token."""
    payload = decode_invite_token(req.token)
    if payload is None:
        raise HTTPException(status_code=400, detail="Invite token is invalid or expired.")

    tenant_id = uuid.UUID(payload["tenant_id"])

    existing = (
        db.query(User)
        .filter(User.tenant_id == tenant_id, User.email == payload["email"])
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered for this organization.")

    user = User(
        tenant_id=tenant_id,
        email=payload["email"],
        hashed_password=hash_password(req.password),
        role=payload["role"],
    )
    db.add(user)
    db.commit()
    return {"message": "Account created.", "user_id": str(user.id)}


@router.post("/api-keys", dependencies=[Depends(require_role("admin"))])
def create_api_key(
    req: CreateApiKeyRequest,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new API key for the tenant.
    The raw key is returned once and never stored — store it securely.
    """
    raw_key, key_hash = generate_api_key()
    api_key = ApiKey(
        tenant_id=user.tenant_id,
        label=req.label,
        key_hash=key_hash,
    )
    db.add(api_key)
    db.commit()
    return {
        "id":      str(api_key.id),
        "api_key": raw_key,    # shown once; never retrievable again
        "label":   api_key.label,
    }


@router.delete("/api-keys/{key_id}", dependencies=[Depends(require_role("admin"))])
def revoke_api_key(
    key_id: str,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Revoke (soft-delete) an API key. Tenant-scoped: admins can only revoke their own keys."""
    api_key = (
        db.query(ApiKey)
        .filter(
            ApiKey.id == uuid.UUID(key_id),
            ApiKey.tenant_id == user.tenant_id,
        )
        .first()
    )
    if api_key is None:
        raise HTTPException(status_code=404, detail="API key not found.")

    api_key.is_active = False
    db.commit()
    return {"message": "API key revoked."}
