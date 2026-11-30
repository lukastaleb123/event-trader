from __future__ import annotations

import html
import re
from datetime import datetime, timezone
from time import struct_time
from calendar import timegm

_TAG = re.compile(r"<[^>]+>")
_WS = re.compile(r"\s+")


def strip_html(text: str) -> str:
    return _WS.sub(" ", html.unescape(_TAG.sub(" ", text or ""))).strip()


def iso_from_struct(t: struct_time | None) -> str:
    if not t:
        return datetime.now(timezone.utc).isoformat(timespec="seconds")
    return datetime.fromtimestamp(timegm(t), tz=timezone.utc).isoformat(timespec="seconds")
