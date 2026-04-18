"""
api_service.py — Engine Wrapper

This module is the ONLY bridge between FastAPI (main.py) and the ML pipeline
(core_engine.py). It owns three responsibilities:

  1. init_ml_engine()           — warm up the classifier once at server startup
  2. process_file_in_memory()   — stateless, read-only classification of an
                                  uploaded file; NEVER writes back to the
                                  training base or cache.
  3. process_texts_in_memory()  — classify a list of strings directly (used by
                                  the webhook ingest endpoint); same validation
                                  and persistence path as (2).

GUARDRAILS (enforced here, not in core_engine.py):
  - add_to_base_batch(), add_to_base(), save_cache() are NEVER called.
  - core_engine.py is imported but never modified.

PERSISTENCE HOOK:
  When tenant_id is provided, persist_classified_dataframe() is called after
  classify_batch() results are written to the DataFrame and before KPI
  aggregation.  Persistence failures are logged and swallowed — the caller
  always receives the full JSON response regardless.
"""

import io
import os
import logging
import uuid

import pandas as pd

from core_engine import (
    ComplaintClassifier,
    SIMILARITY_THRESHOLD,
    COLUNA_OBSERVACAO,
    COLUNA_CLASSIFICACAO_NOVA,
    COLUNA_SCORE_NOVA,
    COLUNA_OBSERVACAO_REF,
)

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Risk Tier mapping — executive stratification of known telco categories.
# Any category not listed here defaults to "Standard Inquiry".
# ---------------------------------------------------------------------------
RISK_MAPPING: dict[str, str] = {
    # Critical Churn Risk
    "Quebra de Fidelização":                                              "Critical Churn Risk",
    "Multa por Quebra de Fidelização":                                    "Critical Churn Risk",
    "Churn Pré Pago":                                                     "Critical Churn Risk",
    "Cancelamento":                                                       "Critical Churn Risk",
    # Revenue Risk
    "Inadimplência":                                                      "Revenue Risk",
    "Sem registro de Pgto e/ou Bloqueio/Cancelamento por Inadimplência":  "Revenue Risk",
    "Price Up":                                                           "Revenue Risk",
    "Contestação de Fatura":                                              "Revenue Risk",
    "Desconhece/discorda mecânica da oferta":                             "Revenue Risk",
    # CX Friction
    "Recebimento de Ligações/Mensagens Publicitárias":                    "CX Friction",
    "Outbound":                                                           "CX Friction",
    "GRE":                                                                "CX Friction",
    "CRC":                                                                "CX Friction",
    "Falha de Rede mapeada com QA":                                       "CX Friction",
}

# ---------------------------------------------------------------------------
# Paths — resolved relative to this file so the server can be invoked from
# any working directory.
# ---------------------------------------------------------------------------
_BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
TRAINING_FILE = os.path.join(_BACKEND_DIR, "data", "Base Analitica - Janeiro.24 a Setembro.25.xlsx")

# ---------------------------------------------------------------------------
# Global classifier instance — created once, reused across all requests.
# ---------------------------------------------------------------------------
classifier = ComplaintClassifier()


def init_ml_engine() -> None:
    """
    Load the FAISS index and ML model into memory.

    Called once via FastAPI's lifespan startup hook (wired in main.py, Task 3).
    Tries the on-disk cache first for speed; falls back to rebuilding from the
    training Excel file if the cache is absent or stale.

    Raises:
        FileNotFoundError: If the training file is missing and no valid cache exists.
        RuntimeError: If the engine fails to initialise for any other reason.
    """
    logger.info("Initialising ML engine...")

    # Fast path — valid cache exists
    if classifier.load_cache(training_filepath=TRAINING_FILE):
        logger.info("ML engine ready (loaded from cache).")
        return

    # Slow path — build index from training data
    logger.info("Cache miss or stale — building index from training file.")

    if not os.path.exists(TRAINING_FILE):
        raise FileNotFoundError(
            f"Training file not found: {TRAINING_FILE}\n"
            "Place 'Base Analitica - Janeiro.24 a Setembro.25.xlsx' in backend/data/ and restart."
        )

    classifier.load_training_data(filepath=TRAINING_FILE)
    classifier.build_index(training_filepath=TRAINING_FILE)
    classifier.save_cache(training_filepath=TRAINING_FILE)
    logger.info("ML engine ready (index built and cached).")


def process_file_in_memory(
    file_bytes: bytes,
    tenant_id: str | None = None,
    source_id: str | None = None,
    file_token: str | None = None,
) -> dict:
    """
    Classify an uploaded file entirely in memory.  Read-only against the
    knowledge base — no writes to disk, no cache updates, no base expansion.

    Args:
        file_bytes:  Raw bytes of the uploaded .xlsx (or .csv) file.
        tenant_id:   Optional tenant UUID string. When present, results are
                     persisted to the database via persist_classified_dataframe().
        source_id:   Optional source UUID string (linked to the Source record).
        file_token:  Idempotency token for this upload. Generated internally if
                     not supplied; caller can pass the download token to link
                     download and persistence under the same token.

    Returns:
        A dict containing:
          - total_records        (int)
          - automation_rate      (float, 0–1)  — % of scores >= 0.80
          - exception_rate       (float, 0–1)  — % of scores <  0.70
          - top_categories       (list[dict])  — top 10 [{"category", "count"}]
          - confidence_distribution (dict)     — {"high", "medium", "low"} counts
          - preview              (list[dict])  — first 50 rows [{"text","category","score"}]
          - df_classified        (pd.DataFrame)— full result frame (for /tmp write in main.py)

    Raises:
        ValueError: If the 'observacao' column is missing from the uploaded file.
        RuntimeError: If the classifier has not been initialised yet.
    """
    if classifier.faiss_index is None:
        raise RuntimeError(
            "Classifier not initialised. init_ml_engine() must be called at startup."
        )

    # ------------------------------------------------------------------
    # 1. Read bytes → DataFrame
    # ------------------------------------------------------------------
    try:
        df = pd.read_excel(io.BytesIO(file_bytes))
    except Exception:
        df = pd.read_csv(io.BytesIO(file_bytes))

    # ------------------------------------------------------------------
    # 2. Column validation
    # ------------------------------------------------------------------
    if COLUNA_OBSERVACAO not in df.columns:
        raise ValueError(f"Missing required column: '{COLUNA_OBSERVACAO}'")

    # ------------------------------------------------------------------
    # 3. Isolate valid rows (non-empty observacao)
    # ------------------------------------------------------------------
    mask_valid = df[COLUNA_OBSERVACAO].notna() & (
        df[COLUNA_OBSERVACAO].astype(str).str.strip() != ""
    )
    df_valid = df[mask_valid].copy()
    texts = df_valid[COLUNA_OBSERVACAO].astype(str).tolist()

    total_records = len(df_valid)

    # ------------------------------------------------------------------
    # 4. Classify — READ-ONLY call; no base/cache mutations here
    # ------------------------------------------------------------------
    results = classifier.classify_batch(texts)

    # ------------------------------------------------------------------
    # 5. Write results back onto the DataFrame
    # ------------------------------------------------------------------
    df.loc[df_valid.index, COLUNA_CLASSIFICACAO_NOVA] = [r[COLUNA_CLASSIFICACAO_NOVA] for r in results]
    df.loc[df_valid.index, COLUNA_SCORE_NOVA]         = [r[COLUNA_SCORE_NOVA]         for r in results]
    df.loc[df_valid.index, COLUNA_OBSERVACAO_REF]     = [r[COLUNA_OBSERVACAO_REF]     for r in results]

    # ------------------------------------------------------------------
    # 5b. Persistence hook — runs only when tenant context is provided.
    #     Any failure is caught here, logged with context, and swallowed
    #     so the caller always receives the full KPI response.
    # ------------------------------------------------------------------
    if tenant_id:
        _token = file_token or str(uuid.uuid4())
        try:
            from persistence import persist_classified_dataframe
            persist_classified_dataframe(
                df=df,
                tenant_id=tenant_id,
                source_id=source_id,
                file_token=_token,
            )
        except Exception as _exc:
            logger.error(
                "Persistence hook failed — response unaffected. "
                "tenant_id=%s file_token=%s row_count=%d error=%r",
                tenant_id, _token, total_records, _exc,
            )

    # ------------------------------------------------------------------
    # 6. KPI calculations
    # ------------------------------------------------------------------
    scores = [r[COLUNA_SCORE_NOVA] for r in results]

    high_count   = sum(1 for s in scores if s >= 0.80)
    medium_count = sum(1 for s in scores if 0.70 <= s < 0.80)
    low_count    = sum(1 for s in scores if s < 0.70)

    # Automation = high + medium (both are correctly classified; only low needs review)
    automated_count = high_count + medium_count
    automation_rate = round(automated_count / total_records, 4) if total_records else 0.0
    exception_rate  = round(low_count       / total_records, 4) if total_records else 0.0

    # ------------------------------------------------------------------
    # 6b. ROI — estimated manual-review hours eliminated
    #     Assumption: 3 minutes of manual work saved per automated ticket
    # ------------------------------------------------------------------
    hours_saved = round((automated_count * 3) / 60, 1)

    # ------------------------------------------------------------------
    # 6c. Risk stratification — map each category to an executive risk tier
    # ------------------------------------------------------------------
    categories = [r[COLUNA_CLASSIFICACAO_NOVA] for r in results]
    risk_tiers = [RISK_MAPPING.get(cat, "Standard Inquiry") for cat in categories]

    df.loc[df_valid.index, "Risk_Tier"] = risk_tiers

    from collections import Counter
    risk_counts = Counter(risk_tiers)
    # Fixed display order for the executive chart
    tier_order = ["Critical Churn Risk", "Revenue Risk", "CX Friction", "Standard Inquiry"]
    risk_distribution = [
        {"tier": tier, "count": risk_counts.get(tier, 0)}
        for tier in tier_order
        if risk_counts.get(tier, 0) > 0
    ]

    # ------------------------------------------------------------------
    # 7. Top 10 categories
    # ------------------------------------------------------------------
    category_counts = (
        df_valid.assign(**{COLUNA_CLASSIFICACAO_NOVA: [r[COLUNA_CLASSIFICACAO_NOVA] for r in results]})
        [COLUNA_CLASSIFICACAO_NOVA]
        .value_counts()
        .head(10)
    )
    top_categories = [
        {"category": cat, "count": int(count)}
        for cat, count in category_counts.items()
    ]

    # ------------------------------------------------------------------
    # 8. Preview — first 50 classified rows
    # ------------------------------------------------------------------
    preview_rows = df_valid.head(50).copy()
    preview_scores = [r[COLUNA_SCORE_NOVA] for r in results[:50]]
    preview_categories = [r[COLUNA_CLASSIFICACAO_NOVA] for r in results[:50]]

    preview = [
        {
            "text":     str(row[COLUNA_OBSERVACAO]),
            "category": preview_categories[i],
            "score":    round(preview_scores[i], 4),
        }
        for i, (_, row) in enumerate(preview_rows.iterrows())
    ]

    # ------------------------------------------------------------------
    # 9. Return — download_token is assigned by main.py (Task 3)
    # ------------------------------------------------------------------
    return {
        "total_records":           total_records,
        "automation_rate":         automation_rate,
        "exception_rate":          exception_rate,
        "hours_saved":             hours_saved,
        "top_categories":          top_categories,
        "confidence_distribution": {
            "high":   high_count,
            "medium": medium_count,
            "low":    low_count,
        },
        "risk_distribution":       risk_distribution,
        "preview":                 preview,
        "df_classified":           df,   # stripped before JSON response in main.py
    }


def process_texts_in_memory(
    texts: list[str],
    metadata_list: list[dict] | None = None,
    tenant_id: str | None = None,
    source_id: str | None = None,
    batch_token: str | None = None,
) -> dict:
    """
    Classify a list of complaint strings directly.

    Used by the webhook ingest endpoint (POST /api/v1/ingest).  Shares the same
    validation, persistence hook, and KPI logic as process_file_in_memory() so
    that all ingestion paths are consistent.

    Args:
        texts:         List of raw complaint strings.
        metadata_list: Optional parallel list of metadata dicts (one per text).
        tenant_id:     Optional tenant UUID string; triggers DB persistence.
        source_id:     Optional source UUID string.
        batch_token:   Idempotency token for this batch; generated if not supplied.

    Returns:
        Dict with total_records, automation_rate, exception_rate,
        and confidence_distribution (no df_classified — not needed for ingest).

    Raises:
        ValueError:   If texts is empty or classifier is not initialised.
        RuntimeError: If the classifier has not been initialised yet.
    """
    if classifier.faiss_index is None:
        raise RuntimeError(
            "Classifier not initialised. init_ml_engine() must be called at startup."
        )

    if not texts:
        raise ValueError("texts list must not be empty.")

    df = pd.DataFrame({COLUNA_OBSERVACAO: texts})
    if metadata_list:
        import json
        df["_metadata"] = [
            json.dumps(m) if isinstance(m, dict) else "{}" for m in metadata_list
        ]

    mask_valid = df[COLUNA_OBSERVACAO].notna() & (
        df[COLUNA_OBSERVACAO].astype(str).str.strip() != ""
    )
    df_valid = df[mask_valid].copy()
    valid_texts = df_valid[COLUNA_OBSERVACAO].astype(str).tolist()
    total_records = len(df_valid)

    results = classifier.classify_batch(valid_texts)

    df.loc[df_valid.index, COLUNA_CLASSIFICACAO_NOVA] = [r[COLUNA_CLASSIFICACAO_NOVA] for r in results]
    df.loc[df_valid.index, COLUNA_SCORE_NOVA]         = [r[COLUNA_SCORE_NOVA]         for r in results]
    df.loc[df_valid.index, COLUNA_OBSERVACAO_REF]     = [r[COLUNA_OBSERVACAO_REF]     for r in results]

    if tenant_id:
        _token = batch_token or str(uuid.uuid4())
        try:
            from persistence import persist_classified_dataframe
            persist_classified_dataframe(
                df=df,
                tenant_id=tenant_id,
                source_id=source_id,
                file_token=_token,
            )
        except Exception as _exc:
            logger.error(
                "Persistence hook failed (ingest path) — response unaffected. "
                "tenant_id=%s batch_token=%s row_count=%d error=%r",
                tenant_id, _token, total_records, _exc,
            )

    scores = [r[COLUNA_SCORE_NOVA] for r in results]
    high_count   = sum(1 for s in scores if s >= 0.80)
    medium_count = sum(1 for s in scores if 0.70 <= s < 0.80)
    low_count    = sum(1 for s in scores if s < 0.70)
    automated_count = high_count + medium_count

    return {
        "total_records":           total_records,
        "automation_rate":         round(automated_count / total_records, 4) if total_records else 0.0,
        "exception_rate":          round(low_count       / total_records, 4) if total_records else 0.0,
        "confidence_distribution": {
            "high":   high_count,
            "medium": medium_count,
            "low":    low_count,
        },
    }
