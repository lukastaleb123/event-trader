"""Data shapes shared across the pipeline."""
from __future__ import annotations

import hashlib
from typing import Literal

from pydantic import BaseModel, Field


class RawItem(BaseModel):
    """One piece of news from any source."""

    source: str
    title: str
    url: str = ""
    published: str = ""  # ISO 8601, UTC
    summary: str = ""
    location: str = ""  # filled by structured feeds (GDACS, USGS)

    @property
    def id(self) -> str:
        key = (self.url or self.title).strip().lower()
        return hashlib.sha1(key.encode()).hexdigest()[:16]


# ---- Triage (cheap model) -------------------------------------------------

class TriageHit(BaseModel):
    index: int = Field(description="Index of the headline in the input list")
    score: int = Field(description="0-10: how likely this moves specific listed stocks in the next days/weeks")
    event_key: str = Field(description="Short slug naming the underlying real-world event, same for duplicates, e.g. 'jakarta-floods-2026-11'")
    category: Literal[
        "natural_disaster", "geopolitics", "trade_policy", "regulation", "corporate_leadership",
        "corporate_action", "supply_chain", "labor", "accident", "cyber", "macro", "other",
    ]
    why: str = Field(description="One sentence on the market angle")


class TriageResult(BaseModel):
    hits: list[TriageHit] = Field(description="Only headlines scoring 4 or more; omit the rest")


# ---- Exposure analysis (strong model) -------------------------------------

class ExposedCompany(BaseModel):
    ticker: str = Field(description="Yahoo Finance symbol, e.g. NVDA, BP.L, 2330.TW, BBCA.JK")
    name: str
    order: Literal[1, 2, 3] = Field(description="1 = directly hit, 2 = supplier/customer of a directly hit firm, 3 = commodity/sector knock-on")
    direction: Literal["negative", "positive", "mixed"]
    materiality: int = Field(description="1-5: share of revenue/earnings plausibly affected")
    mechanism: str = Field(description="Concrete causal chain, e.g. 'Cikarang plant ~15% of global capacity sits in flood zone'")
    ibkr_tradable: bool = Field(description="True if the stock, its ADR, or a close proxy is tradable on Interactive Brokers")
    trade_idea: str = Field(description="Instrument and side, or 'none' if no clean expression")


class EventAnalysis(BaseModel):
    event_key: str
    headline: str = Field(description="Neutral one-line description of the event")
    category: str
    location: str
    severity: int = Field(description="1-5 physical/political severity")
    expected_duration: str
    summary: str = Field(description="3-4 sentences: what happened and why markets should care")
    exposed: list[ExposedCompany]
    second_order_themes: list[str] = Field(description="Cross-company themes, e.g. 'Southeast Asia auto parts', 'Brent crude'")
    priced_in_check: str = Field(description="Filled after price check; leave empty")
    confidence: int = Field(description="1-5 confidence in the exposure map")
    sources: list[str] = Field(description="URLs used")


# ---- Daily brief (dashboard schema) ---------------------------------------

class Source(BaseModel):
    title: str
    url: str


class Theme(BaseModel):
    title: str
    detail: str
    tickers: list[str]


class BriefItem(BaseModel):
    ticker: str
    name: str
    signal: Literal["long", "short", "watch"]
    conviction: int = Field(description="1-5")
    headline: str
    take: str
    catalysts: list[str]
    risks: list[str]
    sources: list[Source]


class Position(BaseModel):
    ticker: str
    side: Literal["long", "short"]
    weight: float = Field(description="0-1 share of the risk budget; all weights sum to <= 1")
    rationale: str


class Package(BaseModel):
    summary: str
    positions: list[Position]
    risk: str = Field(description="Concentration, correlated exposure, what would invalidate the package")


class Brief(BaseModel):
    overview: str
    themes: list[Theme]
    items: list[BriefItem]
    package: Package
