"""Stage 3: daily brief across all events of the last 24h, plus a risk-aware trade package."""
from __future__ import annotations

import json
from datetime import datetime, timezone

from .config import ANALYST_MODEL
from .llm import ask
from .market import describe, moves
from .models import Brief

SYSTEM = """You write the morning brief for an event-driven trader (university student, trades on Interactive Brokers, \
wants direct, concise, precise writing with no filler). Input: the last 24h of analysed events with exposure maps, \
price moves, and the trader's watchlist.
Produce:
- overview: 3-5 sentences on what matters today and why.
- themes: cross-company threads where one event or several events hit multiple names at once \
(e.g. one flood hitting a supplier and three of its customers; oil supply shock across airlines and refiners).
- items: one per actionable or watch-worthy ticker, strongest first. Every watchlist ticker gets an item, \
signal 'watch' with a one-line take if nothing material happened. signal 'long'/'short' only when the mechanism is \
concrete AND the price move suggests it is not fully priced in. conviction 1-5. Cite sources (title + url) from the input only.
- package: combine the best ideas into one portfolio sketch. weights are shares of a risk budget summing to at most 1. \
Avoid stacking correlated bets on the same theme without saying so; pair longs/shorts to hedge common factors where sensible. \
risk: concentration, shared exposures, what would invalidate it, and suggested stops in plain words.
This is research to inform the trader's own decisions, not instructions to trade."""


def build(events: list[dict], watchlist: list[str]) -> tuple[dict, str]:
    tickers = set(watchlist)
    for rec in events:
        tickers.update(c["ticker"] for c in rec["analysis"]["exposed"])
    px = moves(sorted(tickers))

    compact = []
    for rec in events:
        a = rec["analysis"]
        compact.append({
            "event": a["headline"], "category": a["category"], "location": a["location"],
            "severity": a["severity"], "duration": a["expected_duration"], "summary": a["summary"],
            "themes": a["second_order_themes"], "confidence": a["confidence"],
            "exposed": a["exposed"], "sources": rec.get("sources", []),
            "price_moves": describe([c["ticker"] for c in a["exposed"]], px),
        })
    user = (
        f"Date: {datetime.now(timezone.utc):%Y-%m-%d}\n"
        f"Watchlist with moves: {describe(watchlist, px)}\n\n"
        f"Events (last 24h, {len(compact)}):\n{json.dumps(compact, ensure_ascii=False)}"
    )
    brief = ask(ANALYST_MODEL, SYSTEM, user, Brief, effort="high", max_tokens=32000)
    if brief is None:
        raise RuntimeError("brief generation was refused")

    now = datetime.now(timezone.utc)
    payload = {"date": f"{now:%Y-%m-%d}", "generated_at": now.isoformat(timespec="seconds"),
               **brief.model_dump(), "prices": px}
    return payload, to_markdown(payload)


def to_markdown(p: dict) -> str:
    lines = [f"# Event brief, {p['date']}", "", p["overview"], ""]
    if p["themes"]:
        lines.append("## Themes")
        for t in p["themes"]:
            lines.append(f"- **{t['title']}** ({', '.join(t['tickers'])}): {t['detail']}")
        lines.append("")
    lines.append("## Names")
    for it in p["items"]:
        lines.append(f"### {it['ticker']} · {it['name']} · {it['signal'].upper()} · conviction {it['conviction']}/5")
        lines.append(f"**{it['headline']}**  ")
        lines.append(it["take"])
        if it["catalysts"]:
            lines.append(f"- Catalysts: {'; '.join(it['catalysts'])}")
        if it["risks"]:
            lines.append(f"- Risks: {'; '.join(it['risks'])}")
        if it["sources"]:
            lines.append("- Sources: " + ", ".join(f"[{s['title']}]({s['url']})" for s in it["sources"]))
        lines.append("")
    pk = p["package"]
    lines += ["## Package", pk["summary"], ""]
    for pos in pk["positions"]:
        lines.append(f"- {pos['side'].upper()} {pos['ticker']} {pos['weight']:.0%}: {pos['rationale']}")
    lines += ["", f"**Risk:** {pk['risk']}", "",
              "_Research only, not investment advice. You decide every trade._"]
    return "\n".join(lines)


def alert_markdown(rec: dict) -> str:
    a = rec["analysis"]
    lines = [f"# ALERT: {a['headline']}", "",
             f"{a['category']} · {a['location']} · severity {a['severity']}/5 · confidence {a['confidence']}/5", "",
             a["summary"], "", f"**Priced in?** {a['priced_in_check']}", "", "## Exposed"]
    for c in a["exposed"]:
        lines.append(f"- **{c['ticker']}** {c['name']} (order {c['order']}, {c['direction']}, materiality {c['materiality']}/5): "
                     f"{c['mechanism']} → {c['trade_idea']}")
    lines += ["", "Sources: " + ", ".join(rec.get("sources", []))]
    return "\n".join(lines)
