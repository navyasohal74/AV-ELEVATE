"""Configurable SMTP email delivery service for AV Elevate (by AceVector).

Invariants:
- Never reports an email as sent unless SMTP accepts the recipient with zero refusals.
- Retries transient SMTP connection/server errors with bounded exponential backoff.
- Never logs raw activation/reset tokens or SMTP credentials.
"""

import html
import logging
import smtplib
import time
from email.message import EmailMessage
from typing import Any

from app.core.config import get_settings

logger = logging.getLogger("avelevate.email")


def is_email_configured() -> bool:
    settings = get_settings()
    return bool(settings.smtp_host.strip() and settings.smtp_from_email.strip())


def _send_with_retry(msg: EmailMessage, *, recipient_email: str, template: str) -> dict[str, Any]:
    from datetime import datetime, timezone

    settings = get_settings()
    now_iso = datetime.now(timezone.utc).isoformat()
    if not is_email_configured():
        return {
            "sent": False,
            "status": "NOT_CONFIGURED",
            "provider": "not_configured",
            "attempts": 0,
            "timestamp": now_iso,
            "error": None,
            "message": "Email delivery is not configured (SMTP_HOST / SMTP_FROM_EMAIL unset).",
        }

    max_attempts = max(1, min(settings.smtp_max_retries, 5))
    timeout_s = max(2, min(settings.smtp_timeout_seconds, 60))
    last_error: str | None = None

    for attempt in range(1, max_attempts + 1):
        try:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=timeout_s) as server:
                if settings.smtp_use_tls:
                    server.starttls()
                if settings.smtp_user and settings.smtp_password:
                    server.login(settings.smtp_user, settings.smtp_password)
                refused = server.send_message(msg)
                if refused:
                    logger.error(
                        "email.recipient_refused template=%s attempt=%d domain=%s",
                        template,
                        attempt,
                        recipient_email.split("@")[-1],
                    )
                    return {
                        "sent": False,
                        "status": "FAILED",
                        "provider": "smtp_refused",
                        "attempts": attempt,
                        "timestamp": datetime.now(timezone.utc).isoformat(),
                        "error": "RecipientRefused",
                        "message": "SMTP server refused recipient address.",
                    }
            logger.info(
                "email.sent template=%s attempt=%d domain=%s",
                template,
                attempt,
                recipient_email.split("@")[-1],
            )
            return {
                "sent": True,
                "status": "SENT",
                "provider": "smtp",
                "attempts": attempt,
                "timestamp": datetime.now(timezone.utc).isoformat(),
                "error": None,
                "message": "Email accepted for delivery by SMTP server.",
            }
        except (smtplib.SMTPServerDisconnected, smtplib.SMTPConnectError, smtplib.SMTPException, TimeoutError, OSError) as exc:
            last_error = type(exc).__name__
            logger.warning(
                "email.retry template=%s attempt=%d/%d error_type=%s",
                template,
                attempt,
                max_attempts,
                last_error,
            )
            if attempt < max_attempts:
                time.sleep(0.5 * (2 ** (attempt - 1)))

    return {
        "sent": False,
        "status": "FAILED",
        "provider": "smtp_error",
        "attempts": max_attempts,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "error": last_error,
        "message": f"SMTP delivery failed after {max_attempts} attempts ({last_error}).",
    }


def _branded_html(title: str, greeting: str, body_html: str, button_label: str, url: str, footnote: str) -> str:
    safe_url = html.escape(url, quote=True)
    return f"""<!doctype html>
<html>
  <body style="font-family: Inter, Arial, sans-serif; background:#F0EEE7; color:#292A27; padding:24px;">
    <div style="max-width:520px; margin:0 auto; background:#FBFAF6; border:1px solid #D8D3C8; border-radius:12px; padding:28px;">
      <div style="margin-bottom:18px;">
        <span style="display:inline-block; background:#292A27; color:#FBFAF6; font-weight:800; font-size:13px; padding:6px 10px; border-radius:8px; letter-spacing:0.5px;">AV</span>
        <span style="font-weight:700; font-size:16px; margin-left:8px; vertical-align:middle;">AV Elevate</span>
        <span style="font-size:12px; color:#77766F; margin-left:4px; vertical-align:middle;">by AceVector</span>
      </div>
      <h2 style="font-size:18px; margin:0 0 12px 0;">{html.escape(title)}</h2>
      <p style="font-size:14px; line-height:1.6; color:#3F3E39;">{greeting}</p>
      <p style="font-size:14px; line-height:1.6; color:#3F3E39;">{body_html}</p>
      <div style="margin:22px 0;">
        <a href="{safe_url}" style="display:inline-block; background:#805B3D; color:#FBFAF6; text-decoration:none; font-size:14px; font-weight:600; padding:11px 20px; border-radius:8px;">{html.escape(button_label)}</a>
      </div>
      <p style="font-size:12px; line-height:1.5; color:#77766F; border-top:1px solid #E6E3DA; padding-top:14px; margin-bottom:0;">{html.escape(footnote)}</p>
    </div>
  </body>
</html>"""


def send_activation_email(
    *,
    recipient_email: str,
    recipient_name: str,
    activation_url: str,
    expires_hours: int,
) -> dict[str, Any]:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = "Activate your AV Elevate account (by AceVector)"
    msg["From"] = settings.smtp_from_email
    msg["To"] = recipient_email
    msg.set_content(
        f"Hello {recipient_name},\n\n"
        "Welcome to AceVector! HR has created your AV Elevate onboarding account.\n\n"
        f"Activate your account and set your password (expires in {expires_hours} hours):\n"
        f"{activation_url}\n\n"
        "If you did not expect this invitation, please contact HR.\n\n"
        "— AV Elevate by AceVector\n"
    )
    msg.add_alternative(
        _branded_html(
            "Activate your AV Elevate account",
            f"Hello {html.escape(recipient_name)},",
            f"Welcome to AceVector! HR has prepared your 90-day onboarding workspace. Use the secure one-time link below (expires in {int(expires_hours)} hours) to set your password and activate your account.",
            "Activate Account",
            activation_url,
            "If you were not expecting this invitation, please contact AceVector HR. — AV Elevate by AceVector",
        ),
        subtype="html",
    )
    return _send_with_retry(msg, recipient_email=recipient_email, template="activation")


def send_password_reset_email(
    *,
    recipient_email: str,
    recipient_name: str,
    reset_url: str,
    expires_minutes: int,
) -> dict[str, Any]:
    settings = get_settings()
    msg = EmailMessage()
    msg["Subject"] = "Reset your AV Elevate password (by AceVector)"
    msg["From"] = settings.smtp_from_email
    msg["To"] = recipient_email
    msg.set_content(
        f"Hello {recipient_name},\n\n"
        f"We received a request to reset your AV Elevate password. This one-time link expires in {expires_minutes} minutes:\n"
        f"{reset_url}\n\n"
        "If you did not request a password reset, you can safely ignore this email.\n\n"
        "— AV Elevate by AceVector\n"
    )
    msg.add_alternative(
        _branded_html(
            "Reset your password",
            f"Hello {html.escape(recipient_name)},",
            f"We received a request to reset your AV Elevate password. Click below to set a new password (link expires in {int(expires_minutes)} minutes and signs out existing sessions).",
            "Reset Password",
            reset_url,
            "If you did not request this reset, no action is needed and your current password stays active. — AV Elevate by AceVector",
        ),
        subtype="html",
    )
    return _send_with_retry(msg, recipient_email=recipient_email, template="password_reset")
