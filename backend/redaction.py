"""
redaction.py — Brazilian PII redactor.

Patterns covered (in application order):
  1. Email addresses
  2. CNPJ  (14 digits, formatted or plain) — before CPF to avoid partial match
  3. CPF   (11 digits, formatted or plain)
  4. Brazilian phone numbers (+55 and local 8/9-digit formats)
  5. Account-number heuristic (6–12 consecutive digits not already replaced)

The engine sentinel 'BAIXA CONFIANÇA - REVISAR' is passed through unchanged;
it is a classification signal, not complaint text, and contains no PII.
"""

import re

# ---------------------------------------------------------------------------
# Compiled patterns — compiled once at module load; never recompiled per call.
# ---------------------------------------------------------------------------

# E-mail: standard RFC-ish pattern
_EMAIL = re.compile(
    r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"
)

# CNPJ: XX.XXX.XXX/XXXX-XX or 14 plain digits
# Must be matched before CPF since 14-digit strings can partially match the
# 11-digit CPF pattern.
_CNPJ = re.compile(
    r"\b\d{2}[.\-]?\d{3}[.\-]?\d{3}[/\-]?\d{4}[.\-]?\d{2}\b"
)

# CPF: XXX.XXX.XXX-XX or 11 plain digits
_CPF = re.compile(
    r"\b\d{3}[.\-]?\d{3}[.\-]?\d{3}[.\-]?\d{2}\b"
)

# Brazilian phone: optional +55, optional area code, 8 or 9-digit local number.
# Handles: +55 11 99999-8888, (21) 3333-4444, 1134567890, 98765-4321
_PHONE = re.compile(
    r"(?:\+55[\s\-]?)?"                      # optional country code
    r"(?:\(?\d{2}\)?[\s\-]?)?"              # optional area code
    r"(?:9[\s]?)?\d{4}[\s\-]?\d{4}"        # 8 or 9-digit local number
)

# Account-number heuristic: 6–12 consecutive digits not already replaced.
# Applied last to avoid double-redacting already-replaced tokens.
_ACCOUNT = re.compile(r"\b\d{6,12}\b")

_SENTINEL = "BAIXA CONFIANÇA - REVISAR"

# Ordered rules — sequence matters; CNPJ before CPF, email first.
_RULES: list[tuple[re.Pattern, str]] = [
    (_EMAIL,   "[EMAIL]"),
    (_CNPJ,    "[CNPJ]"),
    (_CPF,     "[CPF]"),
    (_PHONE,   "[PHONE]"),
    (_ACCOUNT, "[ACCOUNT]"),
]


def redact(text: str) -> str:
    """
    Replace Brazilian PII patterns in *text* with bracketed placeholders.

    The engine sentinel value is returned unchanged.

    Args:
        text: Raw complaint text, possibly containing PII.

    Returns:
        Redacted string with PII replaced by type-labelled placeholders.
        Empty input is returned as-is.
    """
    if not text:
        return text
    if text.strip() == _SENTINEL:
        return text
    for pattern, replacement in _RULES:
        text = pattern.sub(replacement, text)
    return text


def redact_series(series) -> "pd.Series":  # type: ignore[name-defined]
    """Apply redact() to every element of a pandas Series."""
    import pandas as pd  # local import to keep module importable without pandas
    return series.astype(str).apply(redact)
