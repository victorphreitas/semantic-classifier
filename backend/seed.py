"""
seed.py — Local development seed script.

Creates a default Organization and admin User if they do not already exist.
All values are configurable via environment variables so CI and staging
environments can use their own credentials without modifying source code.

Usage:
    cd backend
    python seed.py

Environment variables:
    SEED_ORG_NAME       Default: "Demo Organization"
    SEED_ORG_INDUSTRY   Default: "demo"
    SEED_ORG_SLUG       Default: "demo-org"
    SEED_ADMIN_EMAIL    Default: "admin@demo.local"
    SEED_ADMIN_PASSWORD Default: "changeme123"   ← CHANGE in staging/prod
"""

import os
import sys

# Allow `python -m backend.seed` from the project root by ensuring the
# backend directory is on sys.path before the bare-module imports below.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv

# Load .env so DATABASE_URL and SECRET_KEY are available before any imports.
load_dotenv()

from db import SessionLocal
from models import Organization, User
from auth.security import hash_password

ORG_NAME      = os.environ.get("SEED_ORG_NAME",       "Demo Organization")
ORG_INDUSTRY  = os.environ.get("SEED_ORG_INDUSTRY",   "demo")
ORG_SLUG      = os.environ.get("SEED_ORG_SLUG",       "demo-org")
ADMIN_EMAIL   = os.environ.get("SEED_ADMIN_EMAIL",    "admin@demo.local")
ADMIN_PASSWORD = os.environ.get("SEED_ADMIN_PASSWORD", "changeme123")


def run():
    db = SessionLocal()
    try:
        org = db.query(Organization).filter(Organization.slug == ORG_SLUG).first()
        if org is None:
            org = Organization(
                name=ORG_NAME,
                industry=ORG_INDUSTRY,
                slug=ORG_SLUG,
            )
            db.add(org)
            db.flush()
            print(f"[seed] Created organization: '{ORG_NAME}' (slug={ORG_SLUG})")
        else:
            print(f"[seed] Organization already exists: '{org.name}' (id={org.id})")

        user = (
            db.query(User)
            .filter(User.tenant_id == org.id, User.email == ADMIN_EMAIL)
            .first()
        )
        if user is None:
            user = User(
                tenant_id=org.id,
                email=ADMIN_EMAIL,
                hashed_password=hash_password(ADMIN_PASSWORD),
                role="admin",
            )
            db.add(user)
            print(f"[seed] Created admin user: {ADMIN_EMAIL}")
        else:
            print(f"[seed] Admin user already exists: {user.email} (id={user.id})")

        db.commit()
        print("[seed] Done.")
        print(f"[seed] Org ID:  {org.id}")
        print(f"[seed] User ID: {user.id}")

    except Exception as exc:
        db.rollback()
        print(f"[seed] ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
    finally:
        db.close()


if __name__ == "__main__":
    run()
