"""GDELT DOC 2.0 API: worldwide news articles matching event keywords, last 2 hours."""
from __future__ import annotations

from datetime import datetime, timezone

import requests

from ..config import HTTP_HEADERS
from ..models import RawItem

URL = "https://api.gdeltproject.org/api/v2/doc/doc"


def fetch(cfg: dict) -> list[RawItem]:
    if not cfg.get("enabled", True):
        return []
    params = {
        "query": " ".join(cfg["query"].split()),
        "mode": "artlist",
        "format": "json",
        "timespan": "2h",
        "maxrecords": "150",
        "sort": "hybridrel",
    }
    resp = requests.get(URL, params=params, headers=HTTP_HEADERS, timeout=45)
    resp.raise_for_status()
    if not resp.text.strip().startswith("{"):
        raise RuntimeError(f"GDELT returned non-JSON: {resp.text[:120]}")
    out = []
    for a in resp.json().get("articles", []):
        seen = a.get("seendate", "")  # e.g. 20261130T131500Z
        try:
            ts = datetime.strptime(seen, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc).isoformat(timespec="seconds")
        except ValueError:
            ts = ""
        out.append(RawItem(
            source=f"GDELT/{a.get('domain', '')}",
            title=a.get("title", "").strip(),
            url=a.get("url", ""),
            published=ts,
            location=a.get("sourcecountry", ""),
        ))
    return [i for i in out if i.title]
