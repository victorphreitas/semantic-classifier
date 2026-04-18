"""
routes/insights_dashboard.py — Browser-facing Insights API.

Mounts at /api/insights. Accepts an optional session cookie; when no authenticated
tenant is found it returns demo data so the Insights page renders on first load.

Endpoints
---------
GET  /api/insights/weekly
    Ranked action items from anomaly_scores for the current week.

GET  /api/insights/explore
    Aggregated complaint history (top categories + timeline + paginated table).

POST /api/insights/feedback/{classification_id}
    Write a classification correction to classification_feedback.

GET  /api/insights/trust
    Feedback-based trust ratio: confirmed / (confirmed + corrected).
"""

import uuid
from datetime import datetime, timedelta, date

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel
from sqlalchemy import func, text
from sqlalchemy.orm import Session

from auth.security import decode_session_token
from db import get_db
from models import (
    AnomalyScore, Classification, ClassificationFeedback,
    Complaint, Organization,
)

router = APIRouter(prefix="/api/insights", tags=["insights-dashboard"])

# ---------------------------------------------------------------------------
# Demo seed data — rendered when no tenant session is present
# ---------------------------------------------------------------------------

_DEMO_ACTIONS = [
    {
        "id": "demo-1",
        "category_code": "Cancelamento",
        "sentence": "Corrija evasão acelerada em contratos pós-pago — evita ~1.876 reclamações",
        "vol_7d": 520,
        "z_score": 3.2,
        "percent_increase": 82.4,
        "is_alertable": True,
        "samples": [
            {"id": "ds1", "text": "Quero cancelar meu contrato, o serviço piorou muito nos últimos meses.", "category_code": "Cancelamento", "score": 0.94, "classification_id": "demo-c1"},
            {"id": "ds2", "text": "Solicito cancelamento imediato, cobranças incorretas todo mês.", "category_code": "Cancelamento", "score": 0.91, "classification_id": "demo-c2"},
            {"id": "ds3", "text": "Preciso cancelar urgente, ninguém resolve meu problema há semanas.", "category_code": "Cancelamento", "score": 0.89, "classification_id": "demo-c3"},
            {"id": "ds4", "text": "Empresa não cumpre o que prometeu na contratação, quero cancelar.", "category_code": "Cancelamento", "score": 0.87, "classification_id": "demo-c4"},
            {"id": "ds5", "text": "Fui cobrado por serviços que não contratei, solicito cancelamento.", "category_code": "Cancelamento", "score": 0.85, "classification_id": "demo-c5"},
        ],
    },
    {
        "id": "demo-2",
        "category_code": "Inadimplência",
        "sentence": "Corrija falhas no reconhecimento de pagamentos online — evita ~1.432 reclamações",
        "vol_7d": 398,
        "z_score": 2.8,
        "percent_increase": 65.1,
        "is_alertable": True,
        "samples": [
            {"id": "ds6", "text": "Paguei minha fatura mas continuo recebendo avisos de inadimplência.", "category_code": "Inadimplência", "score": 0.92, "classification_id": "demo-c6"},
            {"id": "ds7", "text": "Meu pagamento foi processado pelo banco mas o sistema não reconhece.", "category_code": "Inadimplência", "score": 0.90, "classification_id": "demo-c7"},
            {"id": "ds8", "text": "Recebi notificação de débito mesmo tendo pago em dia via Pix.", "category_code": "Inadimplência", "score": 0.88, "classification_id": "demo-c8"},
        ],
    },
    {
        "id": "demo-3",
        "category_code": "Falha de Rede",
        "sentence": "Corrija falha de rede móvel na região Norte — evita ~1.100 reclamações",
        "vol_7d": 276,
        "z_score": 2.4,
        "percent_increase": 58.3,
        "is_alertable": True,
        "samples": [
            {"id": "ds9",  "text": "Sem sinal há 3 dias na minha região, trabalho remoto impossível.", "category_code": "Falha de Rede", "score": 0.93, "classification_id": "demo-c9"},
            {"id": "ds10", "text": "Internet 4G completamente fora no bairro desde segunda-feira.", "category_code": "Falha de Rede", "score": 0.91, "classification_id": "demo-c10"},
            {"id": "ds11", "text": "Queda de sinal frequente, especialmente das 18h às 22h.", "category_code": "Falha de Rede", "score": 0.89, "classification_id": "demo-c11"},
        ],
    },
    {
        "id": "demo-4",
        "category_code": "Contestação de Fatura",
        "sentence": "Corrija cobranças duplicadas em faturas de clientes PJ — evita ~876 reclamações",
        "vol_7d": 210,
        "z_score": 2.1,
        "percent_increase": 52.0,
        "is_alertable": True,
        "samples": [
            {"id": "ds12", "text": "Fatura com cobrança duplicada do mesmo serviço, já é a terceira vez.", "category_code": "Contestação de Fatura", "score": 0.88, "classification_id": "demo-c12"},
            {"id": "ds13", "text": "Valor cobrado diferente do contrato, solicito correção imediata.", "category_code": "Contestação de Fatura", "score": 0.86, "classification_id": "demo-c13"},
        ],
    },
]

_today = date.today()
_DEMO_EXPLORE = {
    "range": "7d",
    "top_categories": [
        {"category": "Cancelamento",         "count": 520},
        {"category": "Inadimplência",        "count": 398},
        {"category": "Quebra de Fidelização","count": 276},
        {"category": "Contestação de Fatura","count": 210},
        {"category": "CRC",                  "count": 187},
        {"category": "GRE",                  "count": 143},
        {"category": "Outbound",             "count": 121},
        {"category": "Price Up",             "count": 98},
        {"category": "Churn Pré Pago",       "count": 87},
        {"category": "Falha de Rede",        "count": 76},
    ],
    "timeline": [
        {"date": (_today - timedelta(days=6)).isoformat(), "total": 198, "Cancelamento": 68, "Inadimplência": 52, "Quebra de Fidelização": 38, "Contestação de Fatura": 29, "CRC": 11},
        {"date": (_today - timedelta(days=5)).isoformat(), "total": 212, "Cancelamento": 75, "Inadimplência": 55, "Quebra de Fidelização": 41, "Contestação de Fatura": 31, "CRC": 10},
        {"date": (_today - timedelta(days=4)).isoformat(), "total": 189, "Cancelamento": 64, "Inadimplência": 48, "Quebra de Fidelização": 36, "Contestação de Fatura": 27, "CRC": 14},
        {"date": (_today - timedelta(days=3)).isoformat(), "total": 243, "Cancelamento": 87, "Inadimplência": 63, "Quebra de Fidelização": 47, "Contestação de Fatura": 35, "CRC": 11},
        {"date": (_today - timedelta(days=2)).isoformat(), "total": 267, "Cancelamento": 98, "Inadimplência": 71, "Quebra de Fidelização": 52, "Contestação de Fatura": 39, "CRC": 7},
        {"date": (_today - timedelta(days=1)).isoformat(), "total": 301, "Cancelamento": 112, "Inadimplência": 82, "Quebra de Fidelização": 58, "Contestação de Fatura": 43, "CRC": 6},
        {"date": _today.isoformat(),                       "total": 308, "Cancelamento": 116, "Inadimplência": 85, "Quebra de Fidelização": 61, "Contestação de Fatura": 42, "CRC": 4},
    ],
    "total": 1718,
    "page": 1,
    "page_size": 20,
    "items": [
        {"id": "di1",  "ingested_at": datetime.utcnow().isoformat(), "text": "Quero cancelar meu contrato, o serviço piorou muito.", "category": "Cancelamento", "score": 0.94, "classification_id": "demo-c1"},
        {"id": "di2",  "ingested_at": datetime.utcnow().isoformat(), "text": "Paguei minha fatura mas continuo recebendo avisos de inadimplência.", "category": "Inadimplência", "score": 0.92, "classification_id": "demo-c6"},
        {"id": "di3",  "ingested_at": datetime.utcnow().isoformat(), "text": "Sem sinal há 3 dias na minha região, trabalho impossível.", "category": "Falha de Rede", "score": 0.91, "classification_id": "demo-c9"},
        {"id": "di4",  "ingested_at": datetime.utcnow().isoformat(), "text": "Fatura com cobrança duplicada do mesmo serviço.", "category": "Contestação de Fatura", "score": 0.88, "classification_id": "demo-c12"},
        {"id": "di5",  "ingested_at": datetime.utcnow().isoformat(), "text": "Portabilidade solicitada há 15 dias sem retorno da empresa.", "category": "CRC", "score": 0.86, "classification_id": "demo-c13"},
        {"id": "di6",  "ingested_at": datetime.utcnow().isoformat(), "text": "Recebi ligação indevida às 22h para oferta de serviço.", "category": "Outbound", "score": 0.85, "classification_id": "demo-c14"},
        {"id": "di7",  "ingested_at": datetime.utcnow().isoformat(), "text": "Reajuste de 35% sem aviso prévio, quero cancelar.", "category": "Price Up", "score": 0.89, "classification_id": "demo-c15"},
        {"id": "di8",  "ingested_at": datetime.utcnow().isoformat(), "text": "Plano pré-pago bloqueado mesmo com crédito disponível.", "category": "Churn Pré Pago", "score": 0.87, "classification_id": "demo-c16"},
        {"id": "di9",  "ingested_at": datetime.utcnow().isoformat(), "text": "Multa por quebra de fidelidade indevida, estou no prazo.", "category": "Quebra de Fidelização", "score": 0.90, "classification_id": "demo-c17"},
        {"id": "di10", "ingested_at": datetime.utcnow().isoformat(), "text": "Internet banda larga caindo toda hora no horário comercial.", "category": "GRE", "score": 0.83, "classification_id": "demo-c18"},
    ],
}


# ---------------------------------------------------------------------------
# Auth helper
# ---------------------------------------------------------------------------

def _resolve_tenant(request: Request, db: Session):
    """Return (Organization | None, user_id | None) from session cookie."""
    token = request.cookies.get("session_token")
    if not token:
        return None, None
    payload = decode_session_token(token)
    if not payload:
        return None, None
    org = db.query(Organization).filter(
        Organization.id == uuid.UUID(payload["tenant_id"]),
        Organization.is_active.is_(True),
    ).first()
    return org, payload.get("user_id")


# ---------------------------------------------------------------------------
# GET /api/insights/weekly
# ---------------------------------------------------------------------------

@router.get("/weekly")
def weekly_insights(request: Request, db: Session = Depends(get_db)):
    """
    Ranked action items for the current ISO week.

    Reads from anomaly_scores (written by nightly batch).
    Falls back to demo data when no tenant session exists.
    """
    tenant, _ = _resolve_tenant(request, db)
    if tenant is None:
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "trust_ratio": 0.97,
            "actions": _DEMO_ACTIONS,
            "is_demo": True,
        }

    # Current ISO week start (Monday)
    today = date.today()
    week_start = today - timedelta(days=today.weekday())

    rows = (
        db.query(AnomalyScore)
        .filter(
            AnomalyScore.tenant_id == tenant.id,
            AnomalyScore.week_start == week_start,
            AnomalyScore.is_alertable.is_(True),
        )
        .order_by(AnomalyScore.z_score.desc())
        .limit(5)
        .all()
    )

    if not rows:
        # No anomaly batch run yet — return empty but structured response
        return {
            "generated_at": datetime.utcnow().isoformat(),
            "trust_ratio": _trust_ratio(tenant.id, db),
            "actions": [],
            "is_demo": False,
        }

    # For each action, pull 5–10 sample complaints
    actions = []
    for row in rows:
        samples = _sample_complaints(tenant.id, row.category_code, db)
        actions.append({
            "id": str(row.id),
            "category_code": row.category_code,
            "sentence": row.action_sentence or f"Revise '{row.category_code}' — pico detectado esta semana",
            "vol_7d": row.vol_7d,
            "z_score": float(row.z_score),
            "percent_increase": float(row.percent_increase),
            "is_alertable": row.is_alertable,
            "samples": samples,
        })

    return {
        "generated_at": datetime.utcnow().isoformat(),
        "trust_ratio": _trust_ratio(tenant.id, db),
        "actions": actions,
        "is_demo": False,
    }


# ---------------------------------------------------------------------------
# GET /api/insights/explore
# ---------------------------------------------------------------------------

@router.get("/explore")
def explore(
    request: Request,
    db: Session = Depends(get_db),
    range: str = Query(default="7d", pattern="^(24h|7d|30d)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str = Query(default=""),
):
    tenant, _ = _resolve_tenant(request, db)
    if tenant is None:
        demo = dict(_DEMO_EXPLORE)
        demo["range"] = range
        return demo

    delta = {"24h": timedelta(hours=24), "7d": timedelta(days=7), "30d": timedelta(days=30)}[range]
    since = datetime.utcnow() - delta

    # Top categories
    top_rows = db.execute(
        text("""
            SELECT cl.engine_category_code AS category, COUNT(*) AS cnt
            FROM classifications cl
            JOIN complaints c ON c.id = cl.complaint_id
            WHERE cl.tenant_id = :tid AND cl.is_current = true AND c.ingested_at >= :since
            GROUP BY cl.engine_category_code
            ORDER BY cnt DESC LIMIT 10
        """),
        {"tid": str(tenant.id), "since": since},
    ).fetchall()

    top_categories = [{"category": r.category, "count": r.cnt} for r in top_rows]

    # Timeline — daily counts for top 5 categories
    top5 = [r["category"] for r in top_categories[:5]]
    timeline_rows = db.execute(
        text("""
            SELECT
                DATE(c.ingested_at) AS day,
                cl.engine_category_code AS category,
                COUNT(*) AS cnt
            FROM classifications cl
            JOIN complaints c ON c.id = cl.complaint_id
            WHERE cl.tenant_id = :tid AND cl.is_current = true AND c.ingested_at >= :since
              AND cl.engine_category_code = ANY(:top5)
            GROUP BY DATE(c.ingested_at), cl.engine_category_code
            ORDER BY day
        """),
        {"tid": str(tenant.id), "since": since, "top5": top5},
    ).fetchall()

    # Pivot timeline
    tl: dict = {}
    for r in timeline_rows:
        key = r.day.isoformat()
        if key not in tl:
            tl[key] = {"date": key, "total": 0}
        tl[key][r.category] = r.cnt
        tl[key]["total"] += r.cnt
    timeline = sorted(tl.values(), key=lambda x: x["date"])

    # Paginated complaints
    base_q = (
        db.query(Complaint, Classification)
        .outerjoin(
            Classification,
            (Classification.complaint_id == Complaint.id) & Classification.is_current.is_(True),
        )
        .filter(Complaint.tenant_id == tenant.id, Complaint.ingested_at >= since)
    )
    if search:
        base_q = base_q.filter(Complaint.raw_text.ilike(f"%{search}%"))

    total = base_q.count()
    rows = (
        base_q
        .order_by(Complaint.ingested_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    items = [
        {
            "id": str(c.id),
            "ingested_at": c.ingested_at.isoformat(),
            "text": c.raw_text[:300],
            "category": cl.engine_category_code if cl else None,
            "score": float(cl.similarity_score) if cl else None,
            "classification_id": str(cl.id) if cl else None,
        }
        for c, cl in rows
    ]

    return {
        "range": range,
        "top_categories": top_categories,
        "timeline": timeline,
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": items,
    }


# ---------------------------------------------------------------------------
# POST /api/insights/feedback/{classification_id}
# ---------------------------------------------------------------------------

class FeedbackRequest(BaseModel):
    is_correct: bool
    suggested_category_code: str | None = None
    reason: str | None = None


@router.post("/feedback/{classification_id}")
def submit_feedback(
    classification_id: str,
    body: FeedbackRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    """
    Record a user correction for a classification.
    Works without a session (anonymous feedback) for the demo.
    Never re-classifies — only writes to classification_feedback.
    """
    # Demo IDs start with "demo-" — silently accept and return ok
    if classification_id.startswith("demo-"):
        return {"ok": True, "demo": True}

    try:
        clf_uuid = uuid.UUID(classification_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid classification_id format.")

    clf = db.query(Classification).filter(Classification.id == clf_uuid).first()
    if clf is None:
        raise HTTPException(status_code=404, detail="Classification not found.")

    _, user_id_str = _resolve_tenant(request, db)
    user_id = uuid.UUID(user_id_str) if user_id_str else None

    feedback = ClassificationFeedback(
        tenant_id=clf.tenant_id,
        classification_id=clf.id,
        submitted_by=user_id,
        suggested_category_code=body.suggested_category_code or clf.engine_category_code,
        reason=body.reason or ("confirmed" if body.is_correct else "incorrect"),
    )
    db.add(feedback)
    db.commit()
    return {"ok": True}


# ---------------------------------------------------------------------------
# GET /api/insights/trust
# ---------------------------------------------------------------------------

@router.get("/trust")
def trust_ratio(request: Request, db: Session = Depends(get_db)):
    tenant, _ = _resolve_tenant(request, db)
    if tenant is None:
        return {"trust_ratio": 0.97, "confirmed": 971, "total": 1000, "is_demo": True}
    return {"trust_ratio": _trust_ratio(tenant.id, db), "is_demo": False}


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _trust_ratio(tenant_id, db: Session) -> float:
    result = db.execute(
        text("""
            SELECT
                COUNT(*) FILTER (WHERE reason = 'confirmed') AS confirmed,
                COUNT(*) AS total
            FROM classification_feedback
            WHERE tenant_id = :tid
        """),
        {"tid": str(tenant_id)},
    ).fetchone()
    if not result or result.total == 0:
        return 1.0
    return round(result.confirmed / result.total, 4)


def _sample_complaints(tenant_id, category_code: str, db: Session, n: int = 8) -> list:
    rows = db.execute(
        text("""
            SELECT c.id, c.raw_text, cl.id AS clf_id, cl.similarity_score
            FROM complaints c
            JOIN classifications cl ON cl.complaint_id = c.id
            WHERE cl.tenant_id = :tid
              AND cl.engine_category_code = :code
              AND cl.is_current = true
              AND c.ingested_at >= NOW() - INTERVAL '7 days'
            ORDER BY cl.similarity_score DESC
            LIMIT :n
        """),
        {"tid": str(tenant_id), "code": category_code, "n": n},
    ).fetchall()
    return [
        {
            "id": str(r.id),
            "text": r.raw_text[:250],
            "category_code": category_code,
            "score": float(r.similarity_score),
            "classification_id": str(r.clf_id),
        }
        for r in rows
    ]
