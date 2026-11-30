"""Headline feeds (FT, The Economist, BBC, CNBC, ...)."""
from __future__ import annotations

import logging

import feedparser
import requests

from ..config import HTTP_HEADERS
from ..models import RawItem
from ._util import iso_from_struct, strip_html

log = logging.getLogger(__name__)


def fetch(feeds: list[dict]) -> list[RawItem]:
    out: list[RawItem] = []
    for feed in feeds:
        try:
            resp = requests.get(feed["url"], headers=HTTP_HEADERS, timeout=20)
            resp.raise_for_status()
            parsed = feedparser.parse(resp.content)
        except Exception as e:
            log.warning("rss %s failed: %s", feed.get("name"), e)
            continue
        for e in parsed.entries[:60]:
            title = strip_html(e.get("title", ""))
            if not title:
                continue
            out.append(RawItem(
                source=feed["name"],
                title=title,
                url=e.get("link", ""),
                published=iso_from_struct(e.get("published_parsed") or e.get("updated_parsed")),
                summary=strip_html(e.get("summary", ""))[:500],
            ))
    return out
