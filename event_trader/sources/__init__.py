"""Collectors. Each returns a list of RawItem and never raises: a broken feed is logged and skipped."""
from __future__ import annotations

import logging

from ..config import load_yaml
from ..models import RawItem
from . import gdacs, gdelt, gmail, rss, usgs

log = logging.getLogger(__name__)


def collect_all() -> list[RawItem]:
    cfg = load_yaml("sources.yml")
    jobs = [
        ("rss", lambda: rss.fetch(cfg.get("rss", []))),
        ("gdacs", gdacs.fetch),
        ("usgs", usgs.fetch),
        ("gdelt", lambda: gdelt.fetch(cfg.get("gdelt", {}))),
        ("gmail", lambda: gmail.fetch(cfg.get("gmail", {}))),
    ]
    items: list[RawItem] = []
    for name, job in jobs:
        try:
            got = job()
            log.info("%s: %d items", name, len(got))
            items.extend(got)
        except Exception as e:  # one bad source must not stop the run
            log.warning("%s failed: %s", name, e)
    return items
