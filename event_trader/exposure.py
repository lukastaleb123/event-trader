"""Stage 2: strong model maps an event to exposed companies (1st, 2nd and 3rd order)."""
from __future__ import annotations

from .config import ANALYST_MODEL
from .llm import ask
from .models import EventAnalysis, RawItem, TriageHit

SYSTEM = """You are an event-driven equity analyst. Given reports of one real-world event, map which listed companies \
are exposed and how. Think like a supply-chain and geography analyst:
1st order: companies with plants, mines, ports, stores, offices, fleets or large revenue in the affected place, or named directly.
2nd order: their key suppliers and customers (who single-sources from them? who loses a buyer?).
3rd order: commodity, freight, insurance or sector knock-ons, and beneficiaries (competitors who gain share).
Rules:
- Be specific about mechanism and rough magnitude; say when a link is your inference rather than reported.
- Prefer instruments the trader can buy or short on Interactive Brokers (US/UK/EU/JP/HK listings, ADRs, liquid ETFs). \
If a directly hit company is only listed on an exchange IBKR does not reach, keep it but give a tradable proxy in trade_idea.
- Use Yahoo Finance ticker symbols with exchange suffixes for non-US listings.
- 4-12 companies, ranked by materiality. Quality over quantity; no padding with megacaps that are barely affected.
- If the event has no clean equity angle, return an empty exposed list and say why in summary.
- Leave priced_in_check empty."""


def analyse(event_key: str, group: list[tuple[RawItem, TriageHit]], watchlist: list[str]) -> EventAnalysis | None:
    reports = []
    for item, hit in group[:8]:
        reports.append(
            f"- ({item.source}, {item.published}) {item.title}\n  {item.summary[:2500]}\n  url: {item.url}\n  triage note: {hit.why}"
        )
    user = (
        f"Event key: {event_key}\nCategory guess: {group[0][1].category}\n"
        f"Trader's watchlist (flag if exposed): {', '.join(watchlist) or 'none'}\n\nReports:\n" + "\n".join(reports)
    )
    return ask(ANALYST_MODEL, SYSTEM, user, EventAnalysis, effort="high", max_tokens=16000)
