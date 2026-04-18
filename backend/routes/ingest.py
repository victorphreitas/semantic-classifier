"""
routes/ingest.py — Webhook complaint ingest endpoint.

POST /api/v1/ingest
  • Authenticated via X-API-Key header (per-tenant, hashed in api_keys table).
  • Rate-limited: 100 requests/minute per API key.
  • Constructs a DataFrame, calls api_service.process_texts_in_memory()
    (same validation + persistence path as the file-upload endpoint).
  • Returns lightweight JSON: complaint count + confidence distribution.

This endpoint is the single integration seam for all external sources:
Zendesk webhooks, email forwarders, CRM scrapers, Salesforce flows, etc.
See docs/INGESTION-API.md for the envelope specification.
"""

import uuid

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, field_validator
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlalchemy.orm import Session

from auth.dependencies import get_api_key_tenant
from db import get_db
from models import Organization, Source

router = APIRouter(prefix="/api/v1", tags=["ingest"])

# ---------------------------------------------------------------------------
# Rate limiter — keyed on API key header value, not IP.
# Prevents a misconfigured client from flooding the classification engine.
# ---------------------------------------------------------------------------
def _api_key_limiter_key(request: Request) -> str:
    return request.headers.get("X-API-Key", "anonymous")

limiter = Limiter(key_func=_api_key_limiter_key)


# ---------------------------------------------------------------------------
# Request schema
# ---------------------------------------------------------------------------

class ComplaintItem(BaseModel):
    text: str
    metadata: dict | None = None

    @field_validator("text")
    @classmethod
    def text_not_empty(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("text must not be empty")
        return v


class IngestRequest(BaseModel):
    complaints: list[ComplaintItem]

    @field_validator("complaints")
    @classmethod
    def at_least_one(cls, v):
        if not v:
            raise ValueError("complaints list must not be empty")
        return v


# ---------------------------------------------------------------------------
# Endpoint
# ---------------------------------------------------------------------------

def _get_or_create_webhook_source(tenant_id: uuid.UUID, db: Session) -> str:
    """Return the id of the tenant's webhook Source row, creating it if absent."""
    src = (
        db.query(Source)
        .filter(Source.tenant_id == tenant_id, Source.channel == "webhook", Source.is_active.is_(True))
        .first()
    )
    if src is None:
        src = Source(tenant_id=tenant_id, channel="webhook", label="Webhook Ingest")
        db.add(src)
        db.commit()
        db.refresh(src)
    return str(src.id)


@router.post("/ingest")
@limiter.limit("100/minute")
async def ingest(
    request: Request,                            # required by slowapi decorator
    body: IngestRequest,
    tenant: Organization = Depends(get_api_key_tenant),
    db: Session = Depends(get_db),
):
    """
    Classify a batch of complaints submitted via webhook.

    The handler delegates to api_service.process_texts_in_memory() so that:
      1. The same validation and guardrails apply as for file uploads.
      2. persist_classified_dataframe() is called automatically when tenant
         context is present (it always is here — API-key auth guarantees it).
      3. core_engine.py is never imported or called directly from this module.
    """
    # Lazy import avoids circular dependency and keeps engine init decoupled.
    from api_service import process_texts_in_memory

    texts         = [item.text for item in body.complaints]
    metadata_list = [item.metadata or {} for item in body.complaints]
    batch_token   = str(uuid.uuid4())
    source_id     = _get_or_create_webhook_source(tenant.id, db)

    result = process_texts_in_memory(
        texts=texts,
        metadata_list=metadata_list,
        tenant_id=str(tenant.id),
        source_id=source_id,
        batch_token=batch_token,
    )

    return {
        "batch_token":             batch_token,
        "total_records":           result["total_records"],
        "confidence_distribution": result["confidence_distribution"],
        "automation_rate":         result["automation_rate"],
        "exception_rate":          result["exception_rate"],
    }
