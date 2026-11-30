"""Thin wrapper over the Anthropic SDK: structured output, refusal fallback, typed errors."""
from __future__ import annotations

import logging
from typing import TypeVar

import anthropic
from pydantic import BaseModel

log = logging.getLogger(__name__)
T = TypeVar("T", bound=BaseModel)

_client: anthropic.Anthropic | None = None


def client() -> anthropic.Anthropic:
    global _client
    if _client is None:
        _client = anthropic.Anthropic(max_retries=4)
    return _client


def ask(model: str, system: str, user: str, schema: type[T], *, effort: str = "medium",
        max_tokens: int = 16000) -> T | None:
    """One structured call. Returns None on refusal so the caller can skip the item."""
    kwargs = {}
    if not model.startswith("claude-haiku"):
        # Server-side fallback if the model's safety classifier declines (e.g. war/disaster topics).
        kwargs = {"betas": ["server-side-fallback-2026-07-01"], "fallbacks": "default"}
    resp = client().beta.messages.parse(
        model=model,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user}],
        output_format=schema,
        output_config={"effort": effort},
        **kwargs,
    )
    if resp.stop_reason == "refusal":
        log.warning("model refused: %s", getattr(resp, "stop_details", None))
        return None
    if resp.stop_reason == "max_tokens":
        log.warning("hit max_tokens; output may be incomplete")
    u = resp.usage
    log.info("%s: in=%s out=%s", model, u.input_tokens, u.output_tokens)
    return resp.parsed_output
