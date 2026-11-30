"""Paths, models and settings. Secrets come only from environment variables."""
from __future__ import annotations

import os
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
CONFIG_DIR = ROOT / "config"
DATA_DIR = Path(os.environ.get("EVENT_TRADER_DATA", ROOT / "data"))

# Cheap, fast model screens every headline; the strong model does the analysis.
TRIAGE_MODEL = os.environ.get("TRIAGE_MODEL", "claude-haiku-5-5")
ANALYST_MODEL = os.environ.get("ANALYST_MODEL", "claude-opus-5-5")

# Minimum triage score (0-10) for an item to get a full exposure analysis.
TRIAGE_THRESHOLD = int(os.environ.get("TRIAGE_THRESHOLD", "6"))
# Events scored at or above this trigger an immediate alert email.
ALERT_THRESHOLD = int(os.environ.get("ALERT_THRESHOLD", "9"))
# Hard cap on exposure analyses per run, to bound cost.
MAX_ANALYSES_PER_RUN = int(os.environ.get("MAX_ANALYSES_PER_RUN", "6"))

GMAIL_ADDRESS = os.environ.get("GMAIL_ADDRESS", "")
GMAIL_APP_PASSWORD = os.environ.get("GMAIL_APP_PASSWORD", "")
BRIEF_TO = os.environ.get("BRIEF_TO", "") or GMAIL_ADDRESS

HTTP_HEADERS = {"User-Agent": "event-trader/0.1 (personal research bot)"}


def load_yaml(name: str) -> dict:
    with open(CONFIG_DIR / name, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def watchlist() -> list[str]:
    return [t.strip().upper() for t in load_yaml("watchlist.yml").get("tickers", []) if t]
