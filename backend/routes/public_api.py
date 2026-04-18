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
from sqlalchemy import func  # noqa: F401 — used by subqueries in list_complaints
from sqlalchemy.orm import Session

from auth.dependencies import get_api_key_tenant
from db import get_db
from models import AnomalyScore, Classification, Complaint, Organization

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
    Anomaly-ranked action list — reads pre-computed rows from anomaly_scores.

    Scores are written by the nightly APScheduler batch (2am UTC).
    Alertable threshold: z_score > 2 OR percent_increase > 50%, AND vol_7d >= 20.
    """
    from datetime import date
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    rows = (
        db.query(AnomalyScore)
        .filter(
            AnomalyScore.tenant_id  == tenant.id,
            AnomalyScore.week_start == week_start,
        )
        .order_by(AnomalyScore.z_score.desc())
        .limit(10)
        .all()
    )

    actions = [
        {
            "category_code":    row.category_code,
            "vol_7d":           row.vol_7d,
            "vol_28d_daily":    float(row.vol_28d_daily),
            "z_score":          float(row.z_score),
            "percent_increase": float(row.percent_increase),
            "is_alertable":     row.is_alertable,
            "sentence":         row.action_sentence,
        }
        for row in rows
    ]

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "week_start":   week_start.isoformat(),
        "actions":      actions,
    }
