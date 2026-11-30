"""Offline tests: no network, no API calls."""
from __future__ import annotations

import json
from unittest import mock

from anthropic.lib._parse._transform import transform_schema  # SDK's structured-output schema converter

from event_trader import models, state
from event_trader.brief import alert_markdown, to_markdown
from event_trader.models import RawItem, TriageHit
from event_trader.sources import usgs
from event_trader.triage import group_by_event


def test_schemas_convert_for_structured_outputs():
    for m in (models.TriageResult, models.EventAnalysis, models.Brief):
        transform_schema(m)


def test_item_id_stable_and_url_based():
    a = RawItem(source="x", title="A", url="https://e.com/1")
    b = RawItem(source="y", title="different", url="https://E.com/1")
    assert a.id == b.id


def test_usgs_filters_small_quakes():
    feed = {"features": [
        {"properties": {"mag": 6.8, "place": "near Jakarta", "time": 1764500000000, "url": "u1", "tsunami": 0, "alert": "orange", "felt": 10}},
        {"properties": {"mag": 4.7, "place": "nowhere", "time": 1764500000000, "url": "u2", "tsunami": 0}},
    ]}
    resp = mock.Mock(json=lambda: feed, raise_for_status=lambda: None)
    with mock.patch("event_trader.sources.usgs.requests.get", return_value=resp):
        items = usgs.fetch()
    assert [i.url for i in items] == ["u1"]
    assert "M6.8" in items[0].title


def test_group_by_event_orders_by_score():
    it = RawItem(source="s", title="t")
    h = lambda k, s: TriageHit(index=0, score=s, event_key=k, category="other", why="")
    groups = group_by_event([(it, h("a", 5)), (it, h("b", 9)), (it, h("a", 7))])
    assert list(groups) == ["b", "a"] and len(groups["a"]) == 2


def test_event_store_roundtrip(tmp_path, monkeypatch):
    monkeypatch.setattr(state, "EVENTS_DIR", tmp_path / "events")
    rec = {"analysed_at": "2999-01-01T00:00:00+00:00", "analysis": {"event_key": "k"}}
    state.append_event(rec)
    assert state.analysed_event_keys() == {"k"}


SAMPLE_BRIEF = {
    "date": "2026-11-30", "generated_at": "2026-11-30T07:00:00+00:00", "overview": "Floods in Jakarta.",
    "themes": [{"title": "Indonesia autos", "detail": "Plants shut", "tickers": ["TM", "7203.T"]}],
    "items": [{"ticker": "TM", "name": "Toyota", "signal": "short", "conviction": 3, "headline": "Karawang plant flooded",
               "take": "Two weeks lost output.", "catalysts": ["Plant restart date"], "risks": ["Insurance"],
               "sources": [{"title": "FT", "url": "https://ft.com/x"}]}],
    "package": {"summary": "Small short.", "positions": [{"ticker": "TM", "side": "short", "weight": 0.3, "rationale": "r"}], "risk": "Low"},
}


def test_brief_schema_and_markdown():
    models.Brief.model_validate({k: SAMPLE_BRIEF[k] for k in ("overview", "themes", "items", "package")})
    md = to_markdown(SAMPLE_BRIEF)
    assert "TM · Toyota · SHORT" in md and "30%" in md


def test_alert_markdown():
    a = {"event_key": "k", "headline": "Flood", "category": "natural_disaster", "location": "Jakarta", "severity": 4,
         "expected_duration": "2 weeks", "summary": "s", "second_order_themes": [], "priced_in_check": "TM 1d -1.0%",
         "confidence": 3, "sources": [], "exposed": [{"ticker": "TM", "name": "Toyota", "order": 1, "direction": "negative",
         "materiality": 3, "mechanism": "plant", "ibkr_tradable": True, "trade_idea": "short TM"}]}
    models.EventAnalysis.model_validate(a)
    assert "ALERT: Flood" in alert_markdown({"analysis": a, "sources": ["u"]})
