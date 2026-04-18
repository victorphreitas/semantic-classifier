import hashlib
import logging
import os
import uuid
import json
import math
from contextlib import asynccontextmanager
from datetime import date, datetime, timedelta

from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI, File, HTTPException, Request, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

from openai import OpenAI, AuthenticationError, APIConnectionError

from api_service import init_ml_engine, process_file_in_memory
from auth.router import router as auth_router
from routes.ingest import router as ingest_router
from routes.public_api import router as public_api_router
from routes.insights_dashboard import router as insights_router

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# OpenAI client
# ---------------------------------------------------------------------------
_openai_client = OpenAI()

_BRIEFING_SYSTEM_PROMPT = (
    "You are a Multi-Agent AI C-Suite for a major Telecom. "
    "You are analyzing today's complaint data. "
    "Agent 1 is the Chief Retention Officer (Focus: stopping churn). "
    "Agent 2 is the VP of Network Engineering (Focus: technical root causes). "
    "Agent 3 is the Director of Finance (Focus: Anatel fines, revenue leaks). "
    "Based on the provided data, output a JSON object with exactly three keys: "
    "'retention_strategy', 'engineering_strategy', and 'finance_strategy'. "
    "Each must be a highly specific, 2-sentence actionable directive."
)

_ACTION_SENTENCE_SYSTEM_PROMPT = (
    "Você é um analista de reclamações de telecom brasileiro. "
    "Escreva EXATAMENTE UMA frase de ação executiva em português do Brasil. "
    "Formato obrigatório: 'Corrija [problema específico] em [segmento ou região] — evita ~[N] reclamações'. "
    "Regras: máximo 120 caracteres, apenas números inteiros arredondados para N, "
    "sem aspas, sem ponto final, apenas a frase."
)


class BriefingRequest(BaseModel):
    total_records: int
    automation_rate: float
    risk_distribution: list
    top_categories: list


class ActionSentenceRequest(BaseModel):
    category_code: str
    vol_7d: int
    percent_increase: float
    samples: list[str]
    # Optional caching coordinates
    tenant_id: str | None = None
    week_start: str | None = None   # ISO date string


# ---------------------------------------------------------------------------
# Paths
# ---------------------------------------------------------------------------
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
TEMP_DIR = os.path.join(_BACKEND_DIR, "temp")

# ---------------------------------------------------------------------------
# Anomaly batch job
# ---------------------------------------------------------------------------

def _compute_anomaly_scores_for_tenant(tenant_id_str: str, db) -> list:
    """
    Compute z-score and percent-increase anomaly metrics per complaint category
    for the given tenant. Writes/updates rows in anomaly_scores.

    Returns list of (category_code, is_alertable) for newly alertable rows.
    """
    from sqlalchemy import text as sqla_text
    from models import AnomalyScore, Organization

    now = datetime.utcnow()
    today = date.today()
    week_start = today - timedelta(days=today.weekday())   # Monday
    window_28d = now - timedelta(days=28)
    cutoff_7d  = today - timedelta(days=7)

    # Per-day, per-category complaint counts over the last 28 days
    rows = db.execute(
        sqla_text("""
            SELECT
                cl.engine_category_code,
                DATE(c.ingested_at) AS day,
                COUNT(*)            AS cnt
            FROM classifications cl
            JOIN complaints c ON c.id = cl.complaint_id
            WHERE cl.tenant_id = :tid
              AND cl.is_current = true
              AND c.ingested_at >= :w28d
              AND cl.engine_category_code != 'BAIXA CONFIANÇA - REVISAR'
            GROUP BY cl.engine_category_code, DATE(c.ingested_at)
        """),
        {"tid": tenant_id_str, "w28d": window_28d},
    ).fetchall()

    # Organise into {category: {day: count}}
    from collections import defaultdict
    by_cat: dict = defaultdict(dict)
    for r in rows:
        by_cat[r.engine_category_code][r.day] = r.cnt

    newly_alertable = []

    for category_code, day_counts in by_cat.items():
        baseline = {d: v for d, v in day_counts.items() if d < cutoff_7d}
        recent   = {d: v for d, v in day_counts.items() if d >= cutoff_7d}

        if len(baseline) < 7:
            continue  # not enough history for a meaningful baseline

        vol_7d    = sum(recent.values())
        b_vals    = list(baseline.values())
        mean_28d  = sum(b_vals) / len(b_vals)

        if mean_28d == 0:
            continue

        variance  = sum((x - mean_28d) ** 2 for x in b_vals) / len(b_vals)
        std_28d   = math.sqrt(variance) if variance > 0 else 0

        daily_7d  = vol_7d / 7
        z_score   = (daily_7d - mean_28d) / std_28d if std_28d > 0 else 0
        pct_inc   = (daily_7d - mean_28d) / mean_28d * 100

        is_alertable = (z_score > 2 or pct_inc > 50) and vol_7d >= 20

        # Upsert into anomaly_scores
        existing = (
            db.query(AnomalyScore)
            .filter(
                AnomalyScore.tenant_id    == uuid.UUID(tenant_id_str),
                AnomalyScore.category_code == category_code,
                AnomalyScore.week_start   == week_start,
            )
            .first()
        )

        if existing:
            prev_alertable = existing.is_alertable
            existing.z_score          = z_score
            existing.percent_increase = pct_inc
            existing.vol_7d           = vol_7d
            existing.vol_28d_daily    = mean_28d
            existing.is_alertable     = is_alertable
            existing.computed_at      = now
            if is_alertable and not prev_alertable:
                newly_alertable.append((category_code, existing))
        else:
            new_row = AnomalyScore(
                tenant_id        = uuid.UUID(tenant_id_str),
                category_code    = category_code,
                week_start       = week_start,
                z_score          = z_score,
                percent_increase = pct_inc,
                vol_7d           = vol_7d,
                vol_28d_daily    = mean_28d,
                is_alertable     = is_alertable,
            )
            db.add(new_row)
            db.flush()
            if is_alertable:
                newly_alertable.append((category_code, new_row))

    db.commit()
    return newly_alertable


def _generate_sentence_for_row(row, samples: list[str]) -> str:
    """Call GPT-4o-mini and return a single Portuguese action sentence."""
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key or api_key == "your_key_here":
        return f"Revise '{row.category_code}' — pico de {int(row.percent_increase)}% detectado esta semana"

    estimated_excess = max(20, int(row.vol_7d - float(row.vol_28d_daily) * 7))
    user_content = (
        f"Categoria: {row.category_code}\n"
        f"Volume nos últimos 7 dias: {row.vol_7d} reclamações\n"
        f"Aumento sobre baseline: {float(row.percent_increase):.0f}%\n"
        f"Excesso estimado: {estimated_excess} reclamações\n"
        f"Exemplos de reclamações:\n" +
        "\n".join(f"  {i+1}. {s[:150]}" for i, s in enumerate(samples[:5]))
    )
    try:
        resp = _openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _ACTION_SENTENCE_SYSTEM_PROMPT},
                {"role": "user",   "content": user_content},
            ],
            max_tokens=80,
            temperature=0.3,
        )
        sentence = resp.choices[0].message.content.strip().strip('"').strip("'")
        return sentence[:120]
    except Exception as exc:
        logger.warning("GPT action sentence failed: %s", exc)
        return f"Corrija '{row.category_code}' — evita ~{estimated_excess} reclamações"


def _send_alert_for_row(tenant, row, sentence: str, samples: list[str]) -> None:
    """
    Send email (and Slack if configured) for a newly alertable anomaly.
    Skips if an alert was already sent for this (tenant, category) in the last 7 days.
    """
    from db import SessionLocal
    from models import AnomalyScore

    resend_key = os.environ.get("RESEND_API_KEY", "")
    email_from = os.environ.get("EMAIL_FROM", "noreply@example.com")
    app_url    = os.environ.get("APP_URL", "http://localhost:5173")

    # 7-day cooldown check (query fresh session for safety)
    db2 = SessionLocal()
    try:
        recent = (
            db2.query(AnomalyScore)
            .filter(
                AnomalyScore.tenant_id     == tenant.id,
                AnomalyScore.category_code == row.category_code,
                AnomalyScore.alert_sent_at >= datetime.utcnow() - timedelta(days=7),
            )
            .first()
        )
        if recent:
            return  # cooldown active

        # Mark sent_at before sending to prevent duplicate sends on retry
        row.alert_sent_at = datetime.utcnow()
        db2.merge(row)
        db2.commit()
    finally:
        db2.close()

    # Slack notification (optional — per-tenant webhook in env or org config)
    slack_url = os.environ.get("SLACK_WEBHOOK_URL", "")
    if slack_url:
        try:
            import urllib.request, json as _json
            payload = _json.dumps({
                "text": f":rotating_light: *Auris Alerta* — {sentence}\n"
                        f"Categoria: `{row.category_code}` · +{float(row.percent_increase):.0f}% · {row.vol_7d} reclamações em 7 dias"
            }).encode()
            req = urllib.request.Request(slack_url, data=payload, headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=5)
        except Exception as exc:
            logger.warning("Slack alert failed: %s", exc)

    if not resend_key or resend_key.startswith("re_your"):
        logger.info("Alerta ignorado (RESEND_API_KEY não configurado): %s", row.category_code)
        return

    try:
        import resend
        resend.api_key = resend_key
        samples_html = "".join(f"<li>{s[:200]}</li>" for s in samples[:8])
        html_body = f"""
        <h2>Alerta Auris Intelligence</h2>
        <p><strong>{sentence}</strong></p>
        <p>Categoria: <code>{row.category_code}</code><br>
           Volume (7 dias): {row.vol_7d} reclamações<br>
           Aumento: {float(row.percent_increase):.0f}% acima do baseline</p>
        <h3>Exemplos de reclamações</h3>
        <ul>{samples_html}</ul>
        <p><a href="{app_url}/insights">Ver painel de Insights →</a></p>
        """
        from db import SessionLocal
        from models import User
        db3 = SessionLocal()
        try:
            admins = (
                db3.query(User)
                .filter(User.tenant_id == tenant.id, User.role == "admin", User.is_active.is_(True))
                .all()
            )
            for admin in admins:
                resend.Emails.send({
                    "from":    email_from,
                    "to":      admin.email,
                    "subject": f"[Auris] {sentence[:80]}",
                    "html":    html_body,
                })
        finally:
            db3.close()
    except Exception as exc:
        logger.error("Falha ao enviar alerta por e-mail: %s", exc)


async def _run_anomaly_batch():
    """Nightly batch: compute anomaly scores + generate sentences + send alerts."""
    from db import SessionLocal
    from models import Organization
    from routes.insights_dashboard import _sample_complaints

    logger.info("Iniciando batch de anomalias — %s", datetime.utcnow().isoformat())
    db = SessionLocal()
    try:
        tenants = db.query(Organization).filter(Organization.is_active.is_(True)).all()
        for tenant in tenants:
            try:
                newly_alertable = _compute_anomaly_scores_for_tenant(str(tenant.id), db)
                for category_code, row in newly_alertable:
                    samples_raw = _sample_complaints(tenant.id, category_code, db)
                    sample_texts = [s["text"] for s in samples_raw]
                    if not row.action_sentence:
                        row.action_sentence = _generate_sentence_for_row(row, sample_texts)
                        db.commit()
                    _send_alert_for_row(tenant, row, row.action_sentence, sample_texts)
            except Exception as exc:
                logger.error("Erro no tenant %s: %s", tenant.id, exc)
    finally:
        db.close()
    logger.info("Batch de anomalias concluído.")


# ---------------------------------------------------------------------------
# Lifespan — model + scheduler startup
# ---------------------------------------------------------------------------
_scheduler = AsyncIOScheduler(timezone="UTC")


@asynccontextmanager
async def lifespan(app: FastAPI):
    os.makedirs(TEMP_DIR, exist_ok=True)
    init_ml_engine()
    _scheduler.add_job(
        _run_anomaly_batch,
        CronTrigger(hour=2, minute=0),
        id="nightly_anomaly_batch",
        replace_existing=True,
    )
    _scheduler.start()
    yield
    _scheduler.shutdown(wait=False)


# ---------------------------------------------------------------------------
# App
# ---------------------------------------------------------------------------
limiter = Limiter(key_func=get_remote_address)

app = FastAPI(
    title="Complaint Intelligence API",
    description="Wraps the ComplaintClassifier ML engine to provide REST endpoints for the MVP dashboard.",
    version="3.0.0",
    lifespan=lifespan,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth_router)
app.include_router(ingest_router)
app.include_router(public_api_router)
app.include_router(insights_router)

# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/health")
def health_check():
    return {"status": "ok", "message": "Semantic API is running"}


# ---------------------------------------------------------------------------
# POST /api/analyze
# ---------------------------------------------------------------------------
@app.post("/api/analyze")
async def analyze(
    request: Request,
    file: UploadFile = File(...),
):
    tenant_id = None
    session_token = request.cookies.get("session_token")
    if session_token:
        from auth.security import decode_session_token
        payload = decode_session_token(session_token)
        if payload:
            tenant_id = payload.get("tenant_id")

    try:
        file_bytes = await file.read()
        token = hashlib.sha256(file_bytes).hexdigest()
        result = process_file_in_memory(
            file_bytes,
            tenant_id=tenant_id,
            source_id=None,
            file_token=token,
        )
        df_classified = result.pop("df_classified")
        output_path = os.path.join(TEMP_DIR, f"{token}.xlsx")
        df_classified.to_excel(output_path, index=False)
        result["download_token"] = token
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Processing error: {str(exc)}")


# ---------------------------------------------------------------------------
# POST /api/generate-briefing
# ---------------------------------------------------------------------------
@app.post("/api/generate-briefing")
async def generate_briefing(req: BriefingRequest):
    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key or api_key == "your_key_here":
        raise HTTPException(
            status_code=500,
            detail=(
                "AI Strategy Board unavailable: OPENAI_API_KEY is not configured. "
                "Add your key to backend/.env and restart the server."
            ),
        )
    try:
        user_content = (
            f"Total complaint records analyzed: {req.total_records}\n"
            f"Automation rate (AI confidence ≥ 0.80): {req.automation_rate:.1%}\n"
            f"Risk distribution: {req.risk_distribution}\n"
            f"Top complaint categories: {req.top_categories}"
        )
        response = _openai_client.chat.completions.create(
            model="gpt-4o-mini",
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": _BRIEFING_SYSTEM_PROMPT},
                {"role": "user",   "content": user_content},
            ],
        )
        return json.loads(response.choices[0].message.content)
    except AuthenticationError:
        raise HTTPException(status_code=500, detail="AI Strategy Board unavailable: OPENAI_API_KEY is invalid or expired.")
    except APIConnectionError:
        raise HTTPException(status_code=500, detail="AI Strategy Board unavailable: could not reach OpenAI API.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"AI Strategy Board error: {str(exc)}")


# ---------------------------------------------------------------------------
# POST /api/insights/generate-action-sentence
# ---------------------------------------------------------------------------
@app.post("/api/insights/generate-action-sentence")
async def generate_action_sentence(req: ActionSentenceRequest, request: Request):
    """
    Generate (and optionally cache) a single Portuguese action sentence.

    Cache key: (tenant_id, category_code, week_start).
    If a cached sentence already exists, returns it immediately.
    """
    # Try to return cached sentence if tenant context provided
    if req.tenant_id and req.week_start:
        try:
            from db import SessionLocal
            from models import AnomalyScore
            _week = date.fromisoformat(req.week_start)
            db = SessionLocal()
            try:
                row = (
                    db.query(AnomalyScore)
                    .filter(
                        AnomalyScore.tenant_id    == uuid.UUID(req.tenant_id),
                        AnomalyScore.category_code == req.category_code,
                        AnomalyScore.week_start   == _week,
                    )
                    .first()
                )
                if row and row.action_sentence:
                    return {"sentence": row.action_sentence, "cached": True}
            finally:
                db.close()
        except Exception:
            pass  # fall through to generation

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key or api_key == "your_key_here":
        estimated = max(20, int(req.vol_7d * req.percent_increase / (100 + req.percent_increase)))
        return {
            "sentence": f"Corrija '{req.category_code}' — evita ~{estimated} reclamações",
            "cached": False,
        }

    estimated_excess = max(20, int(req.vol_7d * req.percent_increase / (100 + req.percent_increase)))
    user_content = (
        f"Categoria: {req.category_code}\n"
        f"Volume nos últimos 7 dias: {req.vol_7d} reclamações\n"
        f"Aumento sobre baseline: {req.percent_increase:.0f}%\n"
        f"Excesso estimado: {estimated_excess} reclamações\n"
        f"Exemplos de reclamações:\n" +
        "\n".join(f"  {i+1}. {s[:150]}" for i, s in enumerate(req.samples[:5]))
    )
    try:
        resp = _openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": _ACTION_SENTENCE_SYSTEM_PROMPT},
                {"role": "user",   "content": user_content},
            ],
            max_tokens=80,
            temperature=0.3,
        )
        sentence = resp.choices[0].message.content.strip().strip('"').strip("'")[:120]

        # Cache the result
        if req.tenant_id and req.week_start:
            try:
                from db import SessionLocal
                from models import AnomalyScore
                _week = date.fromisoformat(req.week_start)
                db2 = SessionLocal()
                try:
                    row = (
                        db2.query(AnomalyScore)
                        .filter(
                            AnomalyScore.tenant_id    == uuid.UUID(req.tenant_id),
                            AnomalyScore.category_code == req.category_code,
                            AnomalyScore.week_start   == _week,
                        )
                        .first()
                    )
                    if row:
                        row.action_sentence = sentence
                        db2.commit()
                finally:
                    db2.close()
            except Exception:
                pass

        return {"sentence": sentence, "cached": False}
    except AuthenticationError:
        raise HTTPException(status_code=500, detail="OPENAI_API_KEY inválida.")
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Erro ao gerar frase: {str(exc)}")


# ---------------------------------------------------------------------------
# GET /api/download/{token}
# ---------------------------------------------------------------------------
@app.get("/api/download/{token}")
def download(token: str):
    file_path = os.path.join(TEMP_DIR, f"{token}.xlsx")
    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="File not found or token expired.")
    return FileResponse(
        path=file_path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename="Classified_Complaints.xlsx",
    )
