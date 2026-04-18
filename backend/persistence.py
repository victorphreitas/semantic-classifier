"""
persistence.py — Complaint & classification persistence hook.

Entry point: persist_classified_dataframe()

Called from api_service.process_file_in_memory() (and process_texts_in_memory())
immediately after classify_batch() results are written back onto the DataFrame
and before KPI aggregation begins.

Column names are defined as local constants to avoid importing from core_engine
(constraint: persistence code does not import from core_engine directly).
"""

import logging
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import pandas as pd
from sqlalchemy import insert, text

from db import SessionLocal
from models import Classification, Complaint, UsageCounter
from redaction import redact

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Column name constants — must match what core_engine / api_service write.
# Defined here to avoid a circular import (api_service imports this module).
# ---------------------------------------------------------------------------
_COL_OBSERVACAO = "observacao"
_COL_CAT        = "Classificação Sugerida"
_COL_SCORE      = "Score Semantico"
_COL_REF        = "Observação de Referência (Match)"
_SENTINEL       = "BAIXA CONFIANÇA - REVISAR"


def _derive_confidence_tier(score: float) -> str:
    if score >= 0.80:
        return "high"
    if score >= 0.70:
        return "medium"
    return "low"


def persist_classified_dataframe(
    df: pd.DataFrame,
    tenant_id: str,
    source_id: str | None,
    file_token: str,
) -> None:
    """
    Bulk-insert complaints and classifications for the classified rows in *df*.

    Behaviour contract:
      1. PII-redacts the 'observacao' column before any DB write.
      2. Bulk-inserts complaints then classifications in a single transaction.
      3. Upserts the tenant's monthly usage_counters row atomically.
      4. Idempotent: if any complaint with this (tenant_id, file_token) already
         exists, the entire function is a no-op (logged at INFO).
      5. On any DB failure: rolls back, logs structured error context, returns
         None — the caller's JSON response is unaffected.

    Args:
        df:         Full DataFrame from process_file_in_memory(), with engine
                    output columns already written to valid rows.
        tenant_id:  UUID string of the owning tenant.
        source_id:  UUID string of the Source record, or None.
        file_token: UUID string used for idempotency and download linkage.
    """
    # Filter to rows where the engine ran (non-null category column).
    df_work = df[df[_COL_CAT].notna()].copy()
    row_count = len(df_work)

    if row_count == 0:
        logger.debug("persist_classified_dataframe: no classified rows to persist.")
        return

    tenant_uuid = uuid.UUID(str(tenant_id))
    source_uuid = uuid.UUID(str(source_id)) if source_id else None
    now = datetime.now(timezone.utc).replace(tzinfo=None)  # naive UTC for SQLAlchemy compat

    db = SessionLocal()
    try:
        # ------------------------------------------------------------------
        # Idempotency guard — one SELECT before any writes.
        # ------------------------------------------------------------------
        existing = db.execute(
            text(
                "SELECT 1 FROM complaints "
                "WHERE tenant_id = :tid "
                "AND metadata->>'file_token' = :ft "
                "LIMIT 1"
            ),
            {"tid": str(tenant_uuid), "ft": file_token},
        ).scalar()

        if existing:
            logger.info(
                "persist_classified_dataframe: already persisted "
                "(tenant=%s, file_token=%s) — skipping.",
                tenant_id,
                file_token,
            )
            return

        # ------------------------------------------------------------------
        # Build complaint and classification rows in Python.
        # UUIDs are generated here so classifications can reference them
        # without a round-trip to the DB.
        # ------------------------------------------------------------------
        complaint_rows: list[dict] = []
        classification_rows: list[dict] = []

        for _, row in df_work.iterrows():
            raw_text = redact(str(row.get(_COL_OBSERVACAO, "")))
            score = float(row[_COL_SCORE]) if pd.notna(row.get(_COL_SCORE)) else 0.0
            engine_code = str(row[_COL_CAT])
            ref_text = str(row[_COL_REF]) if pd.notna(row.get(_COL_REF)) else None

            complaint_id = uuid.uuid4()

            complaint_rows.append({
                "id":          complaint_id,
                "tenant_id":   tenant_uuid,
                "source_id":   source_uuid,
                "raw_text":    raw_text,
                "external_id": None,
                "ingested_at": now,
                "metadata":    {"file_token": file_token},
            })

            classification_rows.append({
                "id":                     uuid.uuid4(),
                "tenant_id":              tenant_uuid,
                "complaint_id":           complaint_id,
                "engine_category_code":   engine_code,
                "similarity_score":       round(score, 4),
                "matched_reference_text": ref_text,
                "confidence_tier":        _derive_confidence_tier(score),
                "needs_review":           engine_code == _SENTINEL,
                "is_current":             True,
                "classified_at":          now,
            })

        # ------------------------------------------------------------------
        # Bulk inserts — both tables in a single transaction.
        # ------------------------------------------------------------------
        db.execute(insert(Complaint.__table__), complaint_rows)
        db.execute(insert(Classification.__table__), classification_rows)

        # ------------------------------------------------------------------
        # Upsert usage counters — atomic increment, never overwrites.
        # ------------------------------------------------------------------
        db.execute(
            text("""
                INSERT INTO usage_counters
                    (id, tenant_id, period_year, period_month,
                     complaints_ingested, classifications_run, updated_at)
                VALUES
                    (:id, :tenant_id, :year, :month, :n, :n, now())
                ON CONFLICT (tenant_id, period_year, period_month)
                DO UPDATE SET
                    complaints_ingested = usage_counters.complaints_ingested + EXCLUDED.complaints_ingested,
                    classifications_run = usage_counters.classifications_run + EXCLUDED.classifications_run,
                    updated_at          = now()
            """),
            {
                "id":        str(uuid.uuid4()),
                "tenant_id": str(tenant_uuid),
                "year":      now.year,
                "month":     now.month,
                "n":         row_count,
            },
        )

        db.commit()
        logger.info(
            "persist_classified_dataframe: wrote %d rows "
            "(tenant=%s, file_token=%s).",
            row_count,
            tenant_id,
            file_token,
        )

    except Exception as exc:
        db.rollback()
        logger.error(
            "persist_classified_dataframe FAILED — response unaffected. "
            "tenant_id=%s file_token=%s row_count=%d error=%r",
            tenant_id,
            file_token,
            row_count,
            exc,
        )
        # Re-raise so the caller's try/except in api_service can log context
        # at its level and still return the JSON response.
        raise
    finally:
        db.close()
