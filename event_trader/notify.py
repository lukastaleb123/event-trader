"""Email delivery through Gmail SMTP (same app password as the inbox reader)."""
from __future__ import annotations

import logging
import smtplib
from email.message import EmailMessage

from .config import BRIEF_TO, GMAIL_ADDRESS, GMAIL_APP_PASSWORD

log = logging.getLogger(__name__)


def send(subject: str, markdown: str) -> bool:
    if not (GMAIL_ADDRESS and GMAIL_APP_PASSWORD and BRIEF_TO):
        log.info("email not configured; skipping send of %r", subject)
        return False
    msg = EmailMessage()
    msg["Subject"] = subject
    msg["From"] = GMAIL_ADDRESS
    msg["To"] = BRIEF_TO
    msg.set_content(markdown)
    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as s:
        s.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        s.send_message(msg)
    log.info("sent email %r", subject)
    return True
