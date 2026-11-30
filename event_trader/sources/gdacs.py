"""GDACS: UN/EU Global Disaster Alert and Coordination System (floods, cyclones, quakes, volcanoes, droughts)."""
from __future__ import annotations

import feedparser
import requests

from ..config import HTTP_HEADERS
from ..models import RawItem
from ._util import iso_from_struct, strip_html

URL = "https://www.gdacs.org/xml/rss.xml"


def fetch() -> list[RawItem]:
    resp = requests.get(URL, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    parsed = feedparser.parse(resp.content)
    out = []
    for e in parsed.entries:
        level = (e.get("gdacs_alertlevel") or "").capitalize()
        if level == "Green":  # minor events: skip
            continue
        out.append(RawItem(
            source="GDACS",
            title=f"[{level or 'Alert'}] {strip_html(e.get('title', ''))}",
            url=e.get("link", ""),
            published=iso_from_struct(e.get("published_parsed")),
            summary=strip_html(e.get("summary", ""))[:500],
            location=e.get("gdacs_country", "") or "",
        ))
    return out
