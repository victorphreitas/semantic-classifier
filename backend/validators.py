"""
Input and file validators for the Semantic Classifier backend.
Matches the calling signatures used in core_engine.py.
"""

import os
import pandas as pd


def validate_text_input(text, max_length=10000, field_name="texto"):
    """Validates and normalises a single text value."""
    if text is None:
        return ""
    try:
        if pd.isna(text):
            return ""
    except (TypeError, ValueError):
        pass
    cleaned = str(text).strip()
    return " ".join(cleaned.split())[:max_length]


def validate_threshold(threshold):
    """Validates that a similarity threshold is in [0.0, 1.0]."""
    threshold = float(threshold)
    if not 0.0 <= threshold <= 1.0:
        raise ValueError(f"Threshold deve estar entre 0.0 e 1.0, recebido: {threshold}")
    return threshold


def validate_excel_file(filepath, required_columns=None):
    """
    Validates that a file exists and (optionally) contains required columns.

    Returns a dict with a 'valid' key. Raises FileNotFoundError if the file
    does not exist.
    """
    if not os.path.exists(filepath):
        raise FileNotFoundError(f"Arquivo não encontrado: {filepath}")

    if required_columns:
        df_header = pd.read_excel(filepath, nrows=0)
        missing = [c for c in required_columns if c not in df_header.columns]
        if missing:
            return {'valid': False, 'missing_columns': missing}

    return {'valid': True}
