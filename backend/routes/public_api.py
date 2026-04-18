"""
routes/public_api.py — Tenant-scoped read API (v1).

All endpoints:
  • Require X-API-Key authentication (get_api_key_tenant dependency).
  • Are scoped by tenant_id — no cross-tenant data is ever accessible.
  • Are paginated and filterable.

GET /api/v1/complaints
  Returns paginated, filtered complaints with their current classification.

GET /api/v1/insights/weekly
  Returns an anomaly-ranked action list: categories whose 7-day volume
  exceeds their 28-day daily average by the largest margin (top 10).
  This is the placeholder implementation per Prompt 2 spec; Phase 3 will
  replace the anomaly logic with a proper statistical model.
"""

from datetime import datetime, timedelta
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from auth.dependencies import get_api_key_tenant
from db import get_db
from models import Classification, Complaint, Organization

router = APIRouter(prefix="/api/v1", tags=["public-api"])


# ---------------------------------------------------------------------------
# GET /api/v1/complaints
# ---------------------------------------------------------------------------

@router.get("/complaints")
def list_complaints(
    tenant: Organization = Depends(get_api_key_tenant),
    db: Session = Depends(get_db),
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=200)] = 50,
    from_date: Annotated[datetime | None, Query()] = None,
    to_date: Annotated[datetime | None, Query()] = None,
    confidence_tier: Annotated[str | None, Query()] = None,
):
    """
    Paginated list of complaints with their current classification.

    Filters:
      from_date / to_date — ingested_at range (ISO 8601)
      confidence_tier     — 'high' | 'medium' | 'low'
    """
    # Base query: complaints joined to their current classification.
    q = (
        db.query(Complaint, Classification)
        .outerjoin(
            Classification,
            (Classification.complaint_id == Complaint.id)
            & Classification.is_current.is_(True),
        )
        .filter(Complaint.tenant_id == tenant.id)
    )

    if from_date:
        q = q.filter(Complaint.ingested_at >= from_date)
    if to_date:
        q = q.filter(Complaint.ingested_at <= to_date)
    if confidence_tier:
        if confidence_tier not in ("high", "medium", "low"):
            from fastapi import HTTPException
            raise HTTPException(status_code=400, detail="confidence_tier must be high, medium, or low")
        q = q.filter(Classification.confidence_tier == confidence_tier)

    total = q.count()
    rows = q.order_by(Complaint.ingested_at.desc()).offset((page - 1) * page_size).limit(page_size).all()

    items = []
    for complaint, classification in rows:
        item = {
            "id":           str(complaint.id),
            "ingested_at":  complaint.ingested_at.isoformat(),
            "external_id":  complaint.external_id,
            "text_preview": complaint.raw_text[:200],
        }
        if classification:
            item["classification"] = {
                "engine_category_code": classification.engine_category_code,
                "similarity_score":     float(classification.similarity_score),
                "confidence_tier":      classification.confidence_tier,
                "needs_review":         classification.needs_review,
                "classified_at":        classification.classified_at.isoformat(),
            }
        items.append(item)

    return {
        "total":     total,
        "page":      page,
        "page_size": page_size,
        "items":     items,
    }


# ---------------------------------------------------------------------------
# GET /api/v1/insights/weekly
# ---------------------------------------------------------------------------

@router.get("/insights/weekly")
def weekly_insights(
    tenant: Organization = Depends(get_api_key_tenant),
    db: Session = Depends(get_db),
):
    """
    Anomaly-ranked action list for the weekly executive view.

    Algorithm (Phase 2 placeholder):
      For each engine_category_code, compute:
        • 7-day volume  = complaints classified in the last 7 days
        • 28-day daily average = complaints in the last 28 days / 28
        • spike_ratio = 7d_daily_avg / 28d_daily_avg
                      = (7d_volume / 7) / (28d_volume / 28)
                      = (7d_volume * 4) / 28d_volume

      Return top 10 by spike_ratio, descending.

    Phase 3 will replace this with a proper statistical anomaly detector.
    """
    now = datetime.utcnow()
    window_7d  = now - timedelta(days=7)
    window_28d = now - timedelta(days=28)

    result = db.execute(
        text("""
            WITH base AS (
                SELECT
                    cl.engine_category_code,
                    COUNT(*) FILTER (WHERE c.ingested_at >= :w7d)  AS vol_7d,
                    COUNT(*) FILTER (WHERE c.ingested_at >= :w28d) AS vol_28d
                FROM classifications cl
                JOIN complaints c ON c.id = cl.complaint_id
                WHERE
                    cl.tenant_id  = :tenant_id
                    AND cl.is_current = true
                    AND c.ingested_at >= :w28d
                GROUP BY cl.engine_category_code
            )
            SELECT
                engine_category_code,
                vol_7d,
                vol_28d,
                ROUND(
                    CASE WHEN vol_28d = 0 THEN 0
                         ELSE (vol_7d::numeric * 4.0) / vol_28d
                    END, 3
                ) AS spike_ratio
            FROM base
            ORDER BY spike_ratio DESC
            LIMIT 10
        """),
        {
            "tenant_id": str(tenant.id),
            "w7d":       window_7d,
            "w28d":      window_28d,
        },
    ).fetchall()

    actions = [
        {
            "category":    row.engine_category_code,
            "vol_7d":      row.vol_7d,
            "vol_28d":     row.vol_28d,
            "spike_ratio": float(row.spike_ratio),
            "action":      f"Review '{row.engine_category_code}': 7-day volume is "
                           f"{float(row.spike_ratio):.1f}× the 28-day daily average.",
        }
        for row in result
    ]

    return {
        "generated_at": now.isoformat(),
        "window_days":  {"short": 7, "long": 28},
        "actions":      actions,
        "note": "Placeholder anomaly detection. Phase 3 will apply statistical significance testing.",
    }
