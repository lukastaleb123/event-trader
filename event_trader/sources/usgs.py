"""USGS: significant and M5.5+ earthquakes worldwide, past day."""
from __future__ import annotations

from datetime import datetime, timezone

import requests

from ..config import HTTP_HEADERS
from ..models import RawItem

URL = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_day.geojson"


def fetch() -> list[RawItem]:
    resp = requests.get(URL, headers=HTTP_HEADERS, timeout=30)
    resp.raise_for_status()
    out = []
    for f in resp.json().get("features", []):
        p = f["properties"]
        mag = p.get("mag") or 0
        if mag < 5.5 and not p.get("tsunami"):
            continue
        ts = datetime.fromtimestamp(p["time"] / 1000, tz=timezone.utc).isoformat(timespec="seconds")
        out.append(RawItem(
            source="USGS",
            title=f"M{mag:.1f} earthquake - {p.get('place', 'unknown location')}" + (" (tsunami flag)" if p.get("tsunami") else ""),
            url=p.get("url", ""),
            published=ts,
            summary=f"PAGER alert: {p.get('alert') or 'none'}. Felt reports: {p.get('felt') or 0}.",
            location=p.get("place", ""),
        ))
    return out
