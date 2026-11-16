"""Reading price sheets: the native format, and the real-world LiteLLM table."""

from __future__ import annotations

import json
import os

from .model import TOKEN_CLASSES, PriceRow, SheetError, Snapshot, make_basis

#: The two shapes this tool can read. ``auto`` picks one from the payload.
FORMATS = ("auto", "native", "litellm")

_LITELLM_SERVING_FIELDS = {
    "standard": {
        "input": "input_cost_per_token",
        "cached_input": "cache_read_input_token_cost",
        "cache_write": "cache_creation_input_token_cost",
        "output": "output_cost_per_token",
    },
    "batch": {
        "input": "input_cost_per_token_batches",
        "cached_input": "cache_read_input_token_cost_batches",
        "cache_write": "cache_creation_input_token_cost_batches",
        "output": "output_cost_per_token_batches",
    },
}


def detect_format(payload) -> str:
    """Name the shape of a parsed sheet, or refuse rather than guess."""
    if not isinstance(payload, dict):
        raise SheetError("a price sheet must be a JSON object at the top level")
    if "rows" in payload:
        return "native"
    for value in payload.values():
        if isinstance(value, dict) and "litellm_provider" in value:
            return "litellm"
    raise SheetError(
        "could not tell what this sheet is: no 'rows' key and no entry with "
        "'litellm_provider'. Pass --sheet-format native|litellm."
    )


def _require(payload, key, what):
    value = payload.get(key)
    if value is None or (isinstance(value, str) and not value.strip()):
        raise SheetError(f"sheet is missing '{key}'; {what}")
    return value


def load_native(payload, name=None, source_path="") -> Snapshot:
    """Read the native shape: a sheet object with a ``rows`` list."""
    if not isinstance(payload, dict):
        raise SheetError("a native sheet must be a JSON object")
    sheet_name = _require(payload, "sheet", "every row inherits from it")
    fetched_at = _require(payload, "fetched_at", "a diff without dates is not a changelog")
    rows = payload.get("rows")
    if not isinstance(rows, list):
        raise SheetError("sheet is missing 'rows' (a list of price rows)")

    sheet_unit = payload.get("unit")
    sheet_currency = payload.get("currency")
    sheet_vendor = payload.get("vendor", "")
    seen = {}
    built = []
    for index, raw in enumerate(rows):
        if not isinstance(raw, dict):
            raise SheetError(f"row index {index} is not an object")
        model = raw.get("model")
        if not isinstance(model, str) or not model.strip():
            raise SheetError(f"row index {index} has no 'model'")
        basis = make_basis(
            unit=raw.get("unit", sheet_unit),
            currency=raw.get("currency", sheet_currency),
            serving=raw.get("serving"),
            tier=raw.get("tier"),
        )
        key = (model, basis.serving, basis.tier)
        if key in seen:
            raise SheetError(
                f"duplicate row for model {model!r} serving {basis.serving!r} "
                f"tier {basis.tier!r} (index {index} repeats index {seen[key]})"
            )
        seen[key] = index
        built.append(PriceRow(
            model=model,
            vendor=raw.get("vendor", sheet_vendor) or "",
            basis=basis,
            prices=_frozen({cls: raw.get(cls) for cls in TOKEN_CLASSES}),
            display_name=raw.get("display_name") or raw.get("name") or "",
            vendor_claimed_task_cost=raw.get("vendor_claimed_task_cost"),
            note=raw.get("note") or "",
        ))
    return Snapshot(
        sheet=name or str(sheet_name),
        fetched_at=str(fetched_at),
        rows=tuple(built),
        source_path=source_path,
        chars_per_token=payload.get("chars_per_token"),
    )


def load_litellm(payload, name=None, source_path="", fetched_at="unstated") -> Snapshot:
    """Read a LiteLLM ``model_prices_and_context_window.json`` table.

    That table declares USD and per-token in its field names, so those two basis
    components are stated by the format rather than assumed here. Everything
    else (serving, tier) is derived from which field names are present.
    """
    if not isinstance(payload, dict) or not payload:
        raise SheetError("a LiteLLM price table must be a non-empty JSON object")
    built = []
    for model, entry in payload.items():
        if not isinstance(entry, dict):
            raise SheetError(f"LiteLLM entry {model!r} is not an object")
        serving, prices, note = _litellm_prices(entry)
        built.append(PriceRow(
            model=model,
            vendor=str(entry.get("litellm_provider") or ""),
            basis=make_basis(unit="per_token", currency="USD", serving=serving),
            prices=_frozen(prices),
            display_name=str(entry.get("model_name") or model),
            note=note,
        ))
    return Snapshot(
        sheet=name or os.path.basename(source_path) or "litellm",
        fetched_at=fetched_at,
        rows=tuple(built),
        source_path=source_path,
    )


def _litellm_prices(entry):
    """Pick the serving mode a LiteLLM entry is priced in, and read its classes.

    The serving mode is decided from the input/output fields only. A stray
    cached-input field must not promote an entry to ``standard`` when the
    standard input rate is not published.
    """
    for serving, anchors in (("standard", ("input_cost_per_token", "output_cost_per_token")),
                             ("batch", ("input_cost_per_token_batches",
                                        "output_cost_per_token_batches"))):
        if any(entry.get(anchor) is not None for anchor in anchors):
            fields = _LITELLM_SERVING_FIELDS[serving]
            return serving, {cls: entry.get(field) for cls, field in fields.items()}, ""
    empty = {cls: None for cls in TOKEN_CLASSES}
    return "standard", empty, "no token price in this entry (not a per-token model)"


def _frozen(mapping):
    from types import MappingProxyType
    return MappingProxyType(dict(mapping))


def load_snapshot(path, fmt="auto", name=None, fetched_at=None, chars_per_token=None) -> Snapshot:
    """Read a sheet from disk. Every failure names the path."""
    try:
        with open(path, "r", encoding="utf-8") as handle:
            payload = json.load(handle)
    except FileNotFoundError:
        raise SheetError(f"no such price sheet: {path}") from None
    except OSError as exc:
        raise SheetError(f"could not read {path}: {exc}") from None
    except json.JSONDecodeError as exc:
        raise SheetError(f"{path} is not valid JSON: {exc}") from None

    resolved = detect_format(payload) if fmt in (None, "auto") else fmt
    if resolved == "native":
        snapshot = load_native(payload, name=name, source_path=path)
    elif resolved == "litellm":
        snapshot = load_litellm(payload, name=name, source_path=path,
                                fetched_at=fetched_at or "unstated")
    else:
        raise SheetError(f"unknown sheet format {fmt!r}; use one of {', '.join(FORMATS)}")

    if fetched_at is not None and resolved == "native":
        snapshot = Snapshot(sheet=snapshot.sheet, fetched_at=fetched_at,
                            rows=snapshot.rows, source_path=snapshot.source_path,
                            chars_per_token=snapshot.chars_per_token)
    if chars_per_token is not None and snapshot.chars_per_token is None:
        snapshot = Snapshot(sheet=snapshot.sheet, fetched_at=snapshot.fetched_at,
                            rows=snapshot.rows, source_path=snapshot.source_path,
                            chars_per_token=chars_per_token)
    return snapshot
