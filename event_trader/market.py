"""Price context: has the market already reacted? (Yahoo Finance via yfinance; IBKR feed can replace this later.)"""
from __future__ import annotations

import logging

import yfinance as yf

log = logging.getLogger(__name__)


def moves(tickers: list[str]) -> dict[str, dict]:
    """Last close, 1-day and 5-day % change for each ticker. Missing tickers are left out."""
    tickers = sorted({t for t in tickers if t})
    if not tickers:
        return {}
    try:
        df = yf.download(tickers, period="10d", interval="1d", auto_adjust=True,
                         progress=False, group_by="ticker", threads=True)
    except Exception as e:
        log.warning("yfinance failed: %s", e)
        return {}
    out = {}
    for t in tickers:
        try:
            closes = (df[t]["Close"] if len(tickers) > 1 else df["Close"]).dropna()
            if hasattr(closes, "columns"):  # single-ticker frames can come back 2-D
                closes = closes.iloc[:, 0]
            if len(closes) < 2:
                continue
            last = float(closes.iloc[-1])
            d1 = (last / float(closes.iloc[-2]) - 1) * 100
            d5 = (last / float(closes.iloc[-6]) - 1) * 100 if len(closes) >= 6 else None
            out[t] = {"last": round(last, 2), "chg_1d_pct": round(d1, 2),
                      "chg_5d_pct": round(d5, 2) if d5 is not None else None}
        except Exception:
            continue
    return out


def describe(tickers: list[str], px: dict[str, dict]) -> str:
    parts = []
    for t in tickers:
        m = px.get(t)
        if m:
            five = f", 5d {m['chg_5d_pct']:+.1f}%" if m["chg_5d_pct"] is not None else ""
            parts.append(f"{t} 1d {m['chg_1d_pct']:+.1f}%{five}")
        else:
            parts.append(f"{t} n/a")
    return "; ".join(parts)
