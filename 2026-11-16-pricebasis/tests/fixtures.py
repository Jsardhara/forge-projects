"""Shared builders for pricebasis tests.

Sheets are built as plain dicts so a test reads like the JSON it exercises.
"""

from __future__ import annotations

import json
import os

DEFAULT_SHEET = "acme-pricing"
DEFAULT_FETCHED = "2026-11-08T00:00:00Z"


def sheet(rows, *, name=DEFAULT_SHEET, fetched_at=DEFAULT_FETCHED,
          unit="per_1m_tokens", currency="USD", **extra):
    body = {"sheet": name, "fetched_at": fetched_at}
    if unit is not None:
        body["unit"] = unit
    if currency is not None:
        body["currency"] = currency
    body["rows"] = rows
    body.update(extra)
    return body


def row(model, *, input=None, cached_input=None, cache_write=None, output=None,
        vendor="acme", serving="standard", tier="base", **extra):
    built = {"model": model, "vendor": vendor, "serving": serving, "tier": tier}
    for key, value in (
        ("input", input),
        ("cached_input", cached_input),
        ("cache_write", cache_write),
        ("output", output),
    ):
        if value is not None:
            built[key] = value
    built.update(extra)
    return built


def write_json(directory, name, payload):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        json.dump(payload, handle, indent=2, sort_keys=True)
    return path


def write_text(directory, name, text):
    path = os.path.join(directory, name)
    with open(path, "w", encoding="utf-8") as handle:
        handle.write(text)
    return path


def litellm_entry(*, provider="openai", input=None, output=None,
                  cache_read=None, cache_write=None, mode="chat", **extra):
    built = {"litellm_provider": provider, "mode": mode}
    if input is not None:
        built["input_cost_per_token"] = input
    if output is not None:
        built["output_cost_per_token"] = output
    if cache_read is not None:
        built["cache_read_input_token_cost"] = cache_read
    if cache_write is not None:
        built["cache_creation_input_token_cost"] = cache_write
    built.update(extra)
    return built
