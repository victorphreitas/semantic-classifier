"""
email_service.py — Transactional email via Resend SDK.

When RESEND_API_KEY is unset the send is skipped and the message is printed to
stdout so local development keeps working without any external dependency.
"""

import logging
import os

logger = logging.getLogger(__name__)

_APP_URL = os.getenv("APP_URL", "http://localhost:3000")


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def send_transactional(to: str, subject: str, html: str, text: str) -> None:
    """Send a single transactional email.  No-ops with a console print in dev."""
    api_key = os.getenv("RESEND_API_KEY")
    if not api_key:
        logger.warning(
            "RESEND_API_KEY is not set — skipping real email send. "
            "Printing message to console for development."
        )
        print(
            f"\n{'='*60}\n"
            f"DEV EMAIL\n"
            f"To:      {to}\n"
            f"Subject: {subject}\n"
            f"{'-'*60}\n"
            f"{text}\n"
            f"{'='*60}\n"
        )
        return

    import resend  # imported lazily so the package is optional in dev

    resend.api_key = api_key
    from_addr = os.getenv("EMAIL_FROM", "noreply@auris.ai")

    resend.Emails.send(
        {
            "from": from_addr,
            "to": [to],
            "subject": subject,
            "html": html,
            "text": text,
        }
    )


# ---------------------------------------------------------------------------
# Portuguese email templates
# ---------------------------------------------------------------------------

def invitation_email(invite_token: str, role: str) -> tuple[str, str]:
    """Return (html, text) for a team invitation email."""
    accept_url = f"{_APP_URL}/accept-invite?token={invite_token}"
    role_pt = {"admin": "Administrador", "executive": "Executivo", "analyst": "Analista"}.get(role, role)

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f6f9;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;padding:40px 0;">
    <tr><td align="center">
      <table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08);">
        <tr><td style="background:#0f172a;padding:28px 40px;">
          <h1 style="margin:0;color:#ffffff;font-size:22px;letter-spacing:.5px;">Auris Intelligence</h1>
        </td></tr>
        <tr><td style="padding:40px;">
          <h2 style="margin:0 0 16px;color:#0f172a;font-size:20px;">Você foi convidado!</h2>
          <p style="margin:0 0 12px;color:#475569;font-size:15px;line-height:1.6;">
            Você recebeu um convite para ingressar na plataforma <strong>Auris Intelligence</strong>
            como <strong>{role_pt}</strong>.
          </p>
          <p style="margin:0 0 32px;color:#475569;font-size:15px;line-height:1.6;">
            Clique no botão abaixo para criar sua conta e começar a usar a plataforma.
          </p>
          <table cellpadding="0" cellspacing="0"><tr><td>
            <a href="{accept_url}"
               style="display:inline-block;background:#6366f1;color:#ffffff;font-size:15px;
                      font-weight:600;padding:14px 28px;border-radius:6px;text-decoration:none;">
              Aceitar Convite
            </a>
          </td></tr></table>
          <p style="margin:32px 0 0;color:#94a3b8;font-size:12px;">
            Este link expira em 72 horas. Se você não solicitou este convite, ignore este e-mail.
          </p>
          <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0;">
          <p style="margin:0;color:#94a3b8;font-size:12px;">
            Caso o botão não funcione, copie e cole este link no seu navegador:<br>
            <a href="{accept_url}" style="color:#6366f1;">{accept_url}</a>
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    text = (
        f"Você foi convidado para a Auris Intelligence\n"
        f"{'='*50}\n\n"
        f"Você recebeu um convite para ingressar como {role_pt}.\n\n"
        f"Acesse o link abaixo para criar sua conta:\n"
        f"{accept_url}\n\n"
        f"Este link expira em 72 horas.\n"
        f"Se você não solicitou este convite, ignore este e-mail.\n"
    )

    return html, text


def password_reset_email(reset_token: str) -> tuple[str, str]:
    """Return (html, text) for a password-reset email."""
    reset_url = f"{_APP_URL}/reset-password?token={reset_token}"

    html = f"""<!DOCTYPE html>
<html lang="pt-BR">
<head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:0;background:#f4f6f9;font-family:Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f6f9;padding:40px 0;">
    <tr><td align="center">
      <table width="560" cellpadding="0" cellspacing="0" style="background:#ffffff;border-radius:8px;overflow:hidden;box-shadow:0 2px 8px rgba(0,0,0,.08);">
        <tr><td style="background:#0f172a;padding:28px 40px;">
          <h1 style="margin:0;color:#ffffff;font-size:22px;letter-spacing:.5px;">Auris Intelligence</h1>
        </td></tr>
        <tr><td style="padding:40px;">
          <h2 style="margin:0 0 16px;color:#0f172a;font-size:20px;">Redefinição de Senha</h2>
          <p style="margin:0 0 12px;color:#475569;font-size:15px;line-height:1.6;">
            Recebemos uma solicitação para redefinir a senha da sua conta na
            <strong>Auris Intelligence</strong>.
          </p>
          <p style="margin:0 0 32px;color:#475569;font-size:15px;line-height:1.6;">
            Clique no botão abaixo para criar uma nova senha. O link é válido por <strong>1 hora</strong>.
          </p>
          <table cellpadding="0" cellspacing="0"><tr><td>
            <a href="{reset_url}"
               style="display:inline-block;background:#6366f1;color:#ffffff;font-size:15px;
                      font-weight:600;padding:14px 28px;border-radius:6px;text-decoration:none;">
              Redefinir Senha
            </a>
          </td></tr></table>
          <p style="margin:32px 0 0;color:#94a3b8;font-size:12px;">
            Se você não solicitou a redefinição de senha, ignore este e-mail —
            sua conta permanece segura.
          </p>
          <hr style="border:none;border-top:1px solid #e2e8f0;margin:24px 0;">
          <p style="margin:0;color:#94a3b8;font-size:12px;">
            Caso o botão não funcione, copie e cole este link no seu navegador:<br>
            <a href="{reset_url}" style="color:#6366f1;">{reset_url}</a>
          </p>
        </td></tr>
      </table>
    </td></tr>
  </table>
</body>
</html>"""

    text = (
        f"Redefinição de Senha — Auris Intelligence\n"
        f"{'='*50}\n\n"
        f"Recebemos uma solicitação para redefinir a senha da sua conta.\n\n"
        f"Acesse o link abaixo para criar uma nova senha (válido por 1 hora):\n"
        f"{reset_url}\n\n"
        f"Se você não solicitou a redefinição de senha, ignore este e-mail.\n"
        f"Sua conta permanece segura.\n"
    )

    return html, text
