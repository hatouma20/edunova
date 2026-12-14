"""Envoi d'e-mails par un serveur SMTP externe. Désactivé tant que rien n'est configuré."""

import smtplib
import ssl
from email.message import EmailMessage

from app.core.config import Settings


def enabled(settings: Settings) -> bool:
    return bool(settings.smtp_host and settings.smtp_from and settings.public_url)


def send(settings: Settings, to: str, subject: str, body: str) -> None:
    message = EmailMessage()
    message["From"], message["To"], message["Subject"] = settings.smtp_from, to, subject
    message.set_content(body)
    context = ssl.create_default_context()
    host, port = settings.smtp_host, settings.smtp_port
    server = (
        smtplib.SMTP_SSL(host, port, timeout=20, context=context)
        if settings.smtp_security == "ssl"
        else smtplib.SMTP(host, port, timeout=20)
    )
    with server:
        if settings.smtp_security == "starttls":
            server.starttls(context=context)
        if settings.smtp_user:
            server.login(settings.smtp_user, settings.smtp_password)
        server.send_message(message)
