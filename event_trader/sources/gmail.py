"""FT / Economist newsletters and alerts from your own Gmail inbox (IMAP + app password).

Full article text arrives legitimately through subscriptions you already pay for; nothing logs in to ft.com.
"""
from __future__ import annotations

import email
import imaplib
import logging
from datetime import datetime, timedelta, timezone
from email.header import decode_header, make_header
from email.utils import parsedate_to_datetime

from ..config import GMAIL_ADDRESS, GMAIL_APP_PASSWORD
from ..models import RawItem
from ._util import strip_html

log = logging.getLogger(__name__)


def _body(msg: email.message.Message) -> str:
    plain, html_ = "", ""
    for part in msg.walk():
        ctype = part.get_content_type()
        if part.get_content_maintype() == "multipart":
            continue
        payload = part.get_payload(decode=True)
        if not payload:
            continue
        text = payload.decode(part.get_content_charset() or "utf-8", errors="replace")
        if ctype == "text/plain" and not plain:
            plain = text
        elif ctype == "text/html" and not html_:
            html_ = text
    return strip_html(plain or html_)


def fetch(cfg: dict, hours: int = 3) -> list[RawItem]:
    if not (GMAIL_ADDRESS and GMAIL_APP_PASSWORD):
        log.info("gmail: GMAIL_ADDRESS / GMAIL_APP_PASSWORD not set, skipping")
        return []
    since = (datetime.now(timezone.utc) - timedelta(hours=hours))
    out: list[RawItem] = []
    with imaplib.IMAP4_SSL("imap.gmail.com") as imap:
        imap.login(GMAIL_ADDRESS, GMAIL_APP_PASSWORD)
        imap.select('"[Gmail]/All Mail"', readonly=True)
        for sender in cfg.get("senders", []):
            status, data = imap.search(None, "SINCE", since.strftime("%d-%b-%Y"), "FROM", f'"{sender}"')
            if status != "OK":
                continue
            for num in data[0].split()[-40:]:
                status, msg_data = imap.fetch(num, "(BODY.PEEK[])")
                if status != "OK" or not msg_data or not isinstance(msg_data[0], tuple):
                    continue
                msg = email.message_from_bytes(msg_data[0][1])
                try:
                    sent = parsedate_to_datetime(msg["Date"])
                except Exception:
                    sent = datetime.now(timezone.utc)
                if sent.tzinfo is None:
                    sent = sent.replace(tzinfo=timezone.utc)
                if sent < since:
                    continue
                subject = str(make_header(decode_header(msg.get("Subject", ""))))
                out.append(RawItem(
                    source=f"Gmail/{sender}",
                    title=subject,
                    url=f"gmail:{msg.get('Message-ID', num.decode())}",
                    published=sent.astimezone(timezone.utc).isoformat(timespec="seconds"),
                    summary=_body(msg)[:6000],  # newsletters carry many stories; triage sees the start
                ))
    return out
