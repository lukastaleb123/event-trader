"""Small JSON/JSONL store under data/ (persisted between GitHub Actions runs on the `data` branch)."""
from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .config import DATA_DIR

SEEN = DATA_DIR / "seen.json"
EVENTS_DIR = DATA_DIR / "events"
BRIEFS_DIR = DATA_DIR / "briefs"
KEEP_DAYS = 7


def _now() -> datetime:
    return datetime.now(timezone.utc)


def load_seen() -> dict[str, str]:
    if SEEN.exists():
        return json.loads(SEEN.read_text())
    return {}


def save_seen(seen: dict[str, str]) -> None:
    cutoff = (_now() - timedelta(days=KEEP_DAYS)).isoformat()
    seen = {k: v for k, v in seen.items() if v >= cutoff}
    SEEN.parent.mkdir(parents=True, exist_ok=True)
    SEEN.write_text(json.dumps(seen, sort_keys=True))


def analysed_event_keys(days: int = 3) -> set[str]:
    keys = set()
    for rec in load_events(days):
        keys.add(rec["analysis"]["event_key"])
    return keys


def append_event(record: dict) -> None:
    EVENTS_DIR.mkdir(parents=True, exist_ok=True)
    path = EVENTS_DIR / f"{_now():%Y-%m-%d}.jsonl"
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False) + "\n")


def load_events(days: int = 1) -> list[dict]:
    out = []
    cutoff = (_now() - timedelta(days=days)).isoformat()
    for i in range(days + 1):
        path = EVENTS_DIR / f"{_now() - timedelta(days=i):%Y-%m-%d}.jsonl"
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                rec = json.loads(line)
                if rec.get("analysed_at", "") >= cutoff:
                    out.append(rec)
    return out


def write_brief(date: str, payload: dict, markdown: str) -> Path:
    BRIEFS_DIR.mkdir(parents=True, exist_ok=True)
    text = json.dumps(payload, ensure_ascii=False, indent=2)
    (BRIEFS_DIR / f"{date}.json").write_text(text, encoding="utf-8")
    (BRIEFS_DIR / "latest.json").write_text(text, encoding="utf-8")
    md = BRIEFS_DIR / f"{date}.md"
    md.write_text(markdown, encoding="utf-8")
    return md
