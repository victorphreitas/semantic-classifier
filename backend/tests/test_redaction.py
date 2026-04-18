"""
tests/test_redaction.py

Unit tests for backend/redaction.py.
No external dependencies required — imports only the standard library and
the redaction module.

Run with:
    cd backend && pytest tests/test_redaction.py -v
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from redaction import redact, _SENTINEL


# ---------------------------------------------------------------------------
# CPF
# ---------------------------------------------------------------------------

class TestCPF:
    def test_formatted_dot_dash(self):
        assert redact("CPF: 123.456.789-09") == "CPF: [CPF]"

    def test_formatted_only_dots(self):
        result = redact("cadastro 123.456.789.09")
        assert "[CPF]" in result

    def test_plain_11_digits(self):
        result = redact("cpf 12345678909 aqui")
        assert "[CPF]" in result
        assert "12345678909" not in result

    def test_short_number_not_redacted(self):
        # 5 digits — not a CPF
        assert redact("item 12345") == "item 12345"

    def test_cpf_in_sentence(self):
        result = redact("O cliente com CPF 321.654.987-00 ligou ontem")
        assert "321" not in result
        assert "[CPF]" in result


# ---------------------------------------------------------------------------
# CNPJ
# ---------------------------------------------------------------------------

class TestCNPJ:
    def test_formatted(self):
        result = redact("CNPJ: 12.345.678/0001-90")
        assert "[CNPJ]" in result
        assert "12.345.678" not in result

    def test_plain_14_digits(self):
        result = redact("empresa 12345678000190 registrada")
        assert "[CNPJ]" in result
        assert "12345678000190" not in result

    def test_cnpj_before_cpf(self):
        # CNPJ (14 digits) must not be partially matched as CPF (11 digits)
        result = redact("12.345.678/0001-90")
        assert "[CNPJ]" in result
        # Should NOT produce both [CNPJ] and [CPF] for the same token
        assert result.count("[CNPJ]") == 1


# ---------------------------------------------------------------------------
# Phone numbers
# ---------------------------------------------------------------------------

class TestPhone:
    def test_with_country_code_and_hyphen(self):
        result = redact("ligue +55 11 99999-8888")
        assert "[PHONE]" in result

    def test_local_with_parentheses(self):
        result = redact("tel (21) 3333-4444")
        assert "[PHONE]" in result

    def test_plain_10_digits(self):
        result = redact("fone 1134567890 aqui")
        assert "[PHONE]" in result or "[ACCOUNT]" in result  # 10-digit may match either

    def test_9_digit_local(self):
        result = redact("98765-4321")
        assert "[PHONE]" in result or "[ACCOUNT]" in result


# ---------------------------------------------------------------------------
# Email
# ---------------------------------------------------------------------------

class TestEmail:
    def test_simple_email(self):
        assert redact("contato@empresa.com.br") == "[EMAIL]"

    def test_email_in_sentence(self):
        result = redact("enviar para usuario@gmail.com por favor")
        assert "[EMAIL]" in result
        # No @ should remain outside the placeholder
        remaining = result.replace("[EMAIL]", "")
        assert "@" not in remaining

    def test_email_with_plus(self):
        result = redact("addr: user+tag@domain.org")
        assert "[EMAIL]" in result

    def test_multiple_emails(self):
        result = redact("a@b.com e c@d.net")
        assert result.count("[EMAIL]") == 2


# ---------------------------------------------------------------------------
# Sentinel preserved
# ---------------------------------------------------------------------------

class TestSentinel:
    def test_sentinel_passes_through_unchanged(self):
        assert redact(_SENTINEL) == _SENTINEL

    def test_sentinel_with_whitespace(self):
        # Sentinel with leading/trailing space is NOT the exact sentinel,
        # so it goes through normal redaction (which in this case changes nothing
        # since the sentinel text contains no PII patterns).
        result = redact("  " + _SENTINEL + "  ")
        assert _SENTINEL in result


# ---------------------------------------------------------------------------
# No false positives
# ---------------------------------------------------------------------------

class TestNoFalsePositives:
    def test_plain_text_unchanged(self):
        text = "O serviço está com falha na rede neste mês"
        assert redact(text) == text

    def test_year_not_redacted(self):
        result = redact("ocorreu em 2024")
        assert "2024" in result

    def test_empty_string(self):
        assert redact("") == ""

    def test_none_handled(self):
        # None is not a string but callers may pass via str(None) → "None"
        assert redact("None") == "None"

    def test_short_numbers_in_text(self):
        result = redact("3 itens, 42 pendentes, valor R$ 99")
        assert "3" in result
        assert "42" in result
        assert "99" in result
