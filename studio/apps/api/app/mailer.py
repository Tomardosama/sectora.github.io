"""Envío de correos por SMTP (biblioteca estándar). Sin SMTP configurado, no se envía nada."""

import logging
import smtplib
import ssl
from email.message import EmailMessage

from .config import settings

logger = logging.getLogger("sectora.mailer")


def send_email(to: str, subject: str, body: str) -> bool:
    if not settings.email_enabled:
        return False
    message = EmailMessage()
    message["From"] = settings.smtp_from
    message["To"] = to
    message["Subject"] = subject
    message.set_content(body)
    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, context=ssl.create_default_context(), timeout=15) as server:
                _login_and_send(server, message)
        else:
            with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=15) as server:
                if settings.smtp_starttls:
                    server.starttls(context=ssl.create_default_context())
                _login_and_send(server, message)
        return True
    except (smtplib.SMTPException, OSError):
        # No se registra el destinatario ni el contenido: el enlace es una credencial.
        logger.exception("No se pudo enviar un correo por SMTP.")
        return False


def _login_and_send(server: smtplib.SMTP, message: EmailMessage) -> None:
    if settings.smtp_user:
        server.login(settings.smtp_user, settings.smtp_password)
    server.send_message(message)
