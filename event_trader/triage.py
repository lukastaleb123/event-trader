"""Stage 1: cheap model scores every new headline for tradable relevance."""
from __future__ import annotations

import logging

from .config import TRIAGE_MODEL
from .llm import ask
from .models import RawItem, TriageHit, TriageResult

log = logging.getLogger(__name__)
BATCH = 80

SYSTEM = """You screen a raw news stream for an event-driven equity trader.
Score each headline 0-10 for how likely the underlying real-world event moves the price of SPECIFIC listed companies \
(directly, or through their suppliers, customers, commodities or regulators) over the next days or weeks.
High scores: natural disasters near industrial/port/mining hubs, factory fires, strikes, sanctions, tariffs, export bans, \
coups, blockades, CEO exits or returns, product recalls, cyberattacks, major regulatory rulings, surprise M&A.
Low scores: opinion pieces, generic market wraps, sports, celebrity, routine data already scheduled, old news.
Newsletter digests may contain several stories; score the single most tradable one and name it in `why`.
Give duplicates of the same event the same event_key. Return only items scoring 4 or more."""


def _fmt(i: int, item: RawItem) -> str:
    limit = 1500 if item.source.startswith("Gmail/") else 240
    extra = f" | {item.summary[:limit]}" if item.summary else ""
    loc = f" [{item.location}]" if item.location else ""
    return f"{i}. ({item.source}){loc} {item.title}{extra}"


def triage(items: list[RawItem]) -> list[tuple[RawItem, TriageHit]]:
    out: list[tuple[RawItem, TriageHit]] = []
    for start in range(0, len(items), BATCH):
        chunk = items[start:start + BATCH]
        user = "Headlines:\n" + "\n".join(_fmt(i, it) for i, it in enumerate(chunk))
        result = ask(TRIAGE_MODEL, SYSTEM, user, TriageResult, effort="low", max_tokens=8000)
        if result is None:
            continue
        for hit in result.hits:
            if 0 <= hit.index < len(chunk):
                out.append((chunk[hit.index], hit))
    log.info("triage: %d of %d items scored >= 4", len(out), len(items))
    return out


def group_by_event(hits: list[tuple[RawItem, TriageHit]]) -> dict[str, list[tuple[RawItem, TriageHit]]]:
    groups: dict[str, list[tuple[RawItem, TriageHit]]] = {}
    for item, hit in hits:
        groups.setdefault(hit.event_key, []).append((item, hit))
    # strongest events first
    return dict(sorted(groups.items(), key=lambda kv: -max(h.score for _, h in kv[1])))
