"""CLI.

  python -m event_trader scan     # hourly: collect -> triage -> exposure analysis -> alerts
  python -m event_trader brief    # daily: write the brief (data/briefs/) and email it
  python -m event_trader sources  # dry run: collect only, print counts and a sample (no API cost)
"""
from __future__ import annotations

import argparse
import logging
from collections import Counter
from datetime import datetime, timezone

from . import notify, sources, state
from .brief import alert_markdown, build
from .config import ALERT_THRESHOLD, MAX_ANALYSES_PER_RUN, TRIAGE_THRESHOLD, watchlist
from .exposure import analyse
from .market import describe, moves
from .triage import group_by_event, triage

log = logging.getLogger("event_trader")


def cmd_sources() -> None:
    items = sources.collect_all()
    print(Counter(i.source.split("/")[0] for i in items))
    for i in items[:15]:
        print(f"- ({i.source}) {i.title}")


def cmd_scan() -> None:
    seen = state.load_seen()
    items = [i for i in sources.collect_all() if i.id not in seen]
    log.info("%d new items", len(items))
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    if not items:
        return

    hits = triage(items)
    for i in items:  # mark everything seen so it is never re-triaged
        seen[i.id] = now
    state.save_seen(seen)

    done = state.analysed_event_keys()
    wl = watchlist()
    groups = {k: g for k, g in group_by_event(hits).items()
              if k not in done and max(h.score for _, h in g) >= TRIAGE_THRESHOLD}
    for n, (key, group) in enumerate(groups.items()):
        if n >= MAX_ANALYSES_PER_RUN:
            log.info("analysis cap reached; %d events deferred to triage next time", len(groups) - n)
            break
        analysis = analyse(key, group, wl)
        if analysis is None:
            continue
        analysis.event_key = key
        px = moves([c.ticker for c in analysis.exposed])
        analysis.priced_in_check = describe([c.ticker for c in analysis.exposed], px)
        score = max(h.score for _, h in group)
        rec = {"analysed_at": now, "score": score, "analysis": analysis.model_dump(),
               "sources": sorted({i.url for i, _ in group if i.url and not i.url.startswith("gmail:")})}
        state.append_event(rec)
        log.info("analysed %s (score %d, %d exposed)", key, score, len(analysis.exposed))
        if score >= ALERT_THRESHOLD and analysis.exposed:
            notify.send(f"[Event alert] {analysis.headline}", alert_markdown(rec))


def cmd_brief() -> None:
    events = state.load_events(days=1)
    payload, md = build(events, watchlist())
    path = state.write_brief(payload["date"], payload, md)
    log.info("brief written to %s (%d events, %d items)", path, len(events), len(payload["items"]))
    notify.send(f"Event brief {payload['date']}", md)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    p = argparse.ArgumentParser(prog="event_trader")
    p.add_argument("command", choices=["scan", "brief", "sources"])
    args = p.parse_args()
    {"scan": cmd_scan, "brief": cmd_brief, "sources": cmd_sources}[args.command]()


if __name__ == "__main__":
    main()
