"""
Email Sender — sends outreach emails via SendGrid (or SMTP fallback).
Always respects DRY_RUN mode.
"""
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config.settings import SENDGRID_API_KEY, FROM_EMAIL, FROM_NAME, DRY_RUN
from shared.logger import get_logger

log = get_logger("email_sender")


def send_email(to_email: str, to_name: str, subject: str, body_text: str, body_html: str = "") -> dict:
    """
    Send an email. Returns {"success": bool, "message": str}.
    Uses SendGrid if API key is set, otherwise logs (dry run equivalent).
    """
    if DRY_RUN:
        log.info(f"[DRY RUN] Would send email to {to_email}: {subject}")
        return {"success": True, "message": "DRY RUN — no email sent"}

    if not SENDGRID_API_KEY:
        log.warning("No SENDGRID_API_KEY set — email not sent")
        return {"success": False, "message": "No SendGrid API key configured"}

    try:
        import sendgrid
        from sendgrid.helpers.mail import Mail, Email, To, Content

        sg = sendgrid.SendGridAPIClient(api_key=SENDGRID_API_KEY)
        html_content = body_html or f"<pre>{body_text}</pre>"
        message = Mail(
            from_email=Email(FROM_EMAIL, FROM_NAME),
            to_emails=To(to_email, to_name),
            subject=subject,
            html_content=Content("text/html", html_content),
        )
        # Add plain text alternative
        message.add_content(Content("text/plain", body_text))

        response = sg.send(message)
        log.info(f"Email sent to {to_email} | status={response.status_code}")
        return {"success": response.status_code in (200, 201, 202), "message": str(response.status_code)}

    except ImportError:
        log.warning("sendgrid package not installed — falling back to SMTP")
        return _send_smtp(to_email, to_name, subject, body_text)
    except Exception as e:
        log.error(f"SendGrid error: {e}")
        return {"success": False, "message": str(e)}


def _send_smtp(to_email: str, to_name: str, subject: str, body: str) -> dict:
    """SMTP fallback (requires SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASS in .env)."""
    import os
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    user = os.getenv("SMTP_USER")
    password = os.getenv("SMTP_PASS")

    if not all([host, user, password]):
        return {"success": False, "message": "SMTP not configured"}

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = f"{FROM_NAME} <{FROM_EMAIL}>"
    msg["To"] = f"{to_name} <{to_email}>"
    msg.attach(MIMEText(body, "plain"))

    try:
        with smtplib.SMTP(host, port) as server:
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        log.info(f"SMTP email sent to {to_email}")
        return {"success": True, "message": "SMTP OK"}
    except Exception as e:
        log.error(f"SMTP error: {e}")
        return {"success": False, "message": str(e)}
