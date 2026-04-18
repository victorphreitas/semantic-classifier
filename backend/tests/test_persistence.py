"""
tests/test_persistence.py

Unit tests for backend/persistence.py.

All DB interactions are mocked — no real database is needed.

Test coverage:
  1. Happy path — all three confidence tiers written correctly.
  2. Sentinel detection — needs_review=True when category is BAIXA CONFIANÇA.
  3. Idempotent re-run — no inserts when (tenant_id, file_token) already exists.
  4. DB failure — exception is logged and re-raised; caller suppresses it.

Run with:
    cd backend && pytest tests/test_persistence.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import uuid
from unittest.mock import MagicMock, patch, call
import pandas as pd
import pytest

from persistence import _derive_confidence_tier, persist_classified_dataframe, _SENTINEL

# ---------------------------------------------------------------------------
# _derive_confidence_tier (pure function — no mocking needed)
# ---------------------------------------------------------------------------

class TestDeriveConfidenceTier:
    def test_high(self):
        assert _derive_confidence_tier(0.80) == "high"
        assert _derive_confidence_tier(0.95) == "high"
        assert _derive_confidence_tier(1.0)  == "high"

    def test_medium(self):
        assert _derive_confidence_tier(0.70) == "medium"
        assert _derive_confidence_tier(0.75) == "medium"
        assert _derive_confidence_tier(0.799) == "medium"

    def test_low(self):
        assert _derive_confidence_tier(0.69) == "low"
        assert _derive_confidence_tier(0.0)  == "low"
        assert _derive_confidence_tier(0.50) == "low"


# ---------------------------------------------------------------------------
# Helpers — build a minimal classified DataFrame
# ---------------------------------------------------------------------------

def _make_df(rows: list[dict]) -> pd.DataFrame:
    """Build a DataFrame as api_service would produce after classify_batch()."""
    return pd.DataFrame(rows)


def _row(text="Sinal caiu", cat="Falha de Rede mapeada com QA", score=0.85, ref="ref text"):
    return {
        "observacao": text,
        "Classificação Sugerida": cat,
        "Score Semantico": score,
        "Observação de Referência (Match)": ref,
    }


def _sentinel_row(text="Reclamação obscura"):
    return {
        "observacao": text,
        "Classificação Sugerida": _SENTINEL,
        "Score Semantico": 0.55,
        "Observação de Referência (Match)": "N/A",
    }


# ---------------------------------------------------------------------------
# persist_classified_dataframe tests
# ---------------------------------------------------------------------------

TENANT_ID  = str(uuid.uuid4())
FILE_TOKEN = str(uuid.uuid4())


def _make_mock_session(existing_count=0):
    """Return a mock SessionLocal() that simulates idempotency check."""
    mock_session = MagicMock()
    scalar_mock = MagicMock()
    scalar_mock.scalar.return_value = None if existing_count == 0 else 1
    mock_session.execute.return_value = scalar_mock
    mock_session.__enter__ = lambda s: s
    mock_session.__exit__ = MagicMock(return_value=False)
    return mock_session


class TestHappyPath:
    def test_three_tiers_inserted(self):
        df = _make_df([
            _row(score=0.92, cat="Cancelamento"),        # high
            _row(score=0.74, cat="Price Up"),             # medium
            _sentinel_row(),                              # low + needs_review
        ])
        mock_session = MagicMock()
        mock_session.execute.return_value.scalar.return_value = None  # idempotency miss

        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        # Verify commit was called (transaction completed)
        mock_session.commit.assert_called_once()
        # Verify execute was called at least 4 times:
        # idempotency check, complaint insert, classification insert, upsert counter
        assert mock_session.execute.call_count >= 4

    def test_all_confidence_tiers_in_rows(self):
        """Verify classification_rows contain correct tier for each score."""
        df = _make_df([
            _row(score=0.90, cat="Cancelamento"),
            _row(score=0.72, cat="Price Up"),
            _sentinel_row(),
        ])

        captured_classification_rows = []

        def capture_execute(stmt, params=None):
            if isinstance(params, list) and params and "confidence_tier" in params[0]:
                captured_classification_rows.extend(params)
            m = MagicMock()
            m.scalar.return_value = None
            return m

        mock_session = MagicMock()
        mock_session.execute.side_effect = capture_execute

        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        tiers = {r["confidence_tier"] for r in captured_classification_rows}
        assert "high" in tiers
        assert "medium" in tiers
        assert "low" in tiers


class TestSentinelDetection:
    def test_needs_review_true_for_sentinel(self):
        df = _make_df([_sentinel_row()])

        captured_rows: list[dict] = []

        def capture_execute(stmt, params=None):
            if isinstance(params, list) and params and "needs_review" in params[0]:
                captured_rows.extend(params)
            m = MagicMock()
            m.scalar.return_value = None
            return m

        mock_session = MagicMock()
        mock_session.execute.side_effect = capture_execute

        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        assert all(r["needs_review"] is True for r in captured_rows)

    def test_needs_review_false_for_normal_category(self):
        df = _make_df([_row(score=0.88, cat="Cancelamento")])

        captured_rows: list[dict] = []

        def capture_execute(stmt, params=None):
            if isinstance(params, list) and params and "needs_review" in params[0]:
                captured_rows.extend(params)
            m = MagicMock()
            m.scalar.return_value = None
            return m

        mock_session = MagicMock()
        mock_session.execute.side_effect = capture_execute

        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        assert all(r["needs_review"] is False for r in captured_rows)


class TestIdempotency:
    def test_no_inserts_on_duplicate(self):
        df = _make_df([_row()])

        mock_session = MagicMock()
        # Return truthy scalar to simulate existing record
        mock_session.execute.return_value.scalar.return_value = 1

        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        # Only idempotency check SELECT was executed, no inserts
        mock_session.execute.assert_called_once()
        mock_session.commit.assert_not_called()


class TestDBFailureHandling:
    def test_exception_propagated_for_caller_to_swallow(self):
        """
        persist_classified_dataframe raises on DB failure.
        The caller (api_service) catches it and returns the JSON response anyway.
        """
        df = _make_df([_row()])

        mock_session = MagicMock()
        mock_session.execute.side_effect = [
            MagicMock(**{"scalar.return_value": None}),  # idempotency check passes
            Exception("DB connection lost"),               # complaint insert fails
        ]

        with patch("persistence.SessionLocal", return_value=mock_session):
            with pytest.raises(Exception, match="DB connection lost"):
                persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        mock_session.rollback.assert_called_once()
        mock_session.commit.assert_not_called()

    def test_empty_df_is_noop(self):
        """A DataFrame with no classified rows produces no DB calls."""
        df = pd.DataFrame({"observacao": ["text"], "Classificação Sugerida": [None]})

        mock_session = MagicMock()
        with patch("persistence.SessionLocal", return_value=mock_session):
            persist_classified_dataframe(df, TENANT_ID, None, FILE_TOKEN)

        mock_session.execute.assert_not_called()
