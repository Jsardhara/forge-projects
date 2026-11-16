"""Core data model: rows as read, rows as measured, snapshots."""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType

from .units import Basis, TIER_BASE, SERVING_STANDARD, to_per_1m

TOKEN_CLASSES = ("input", "cached_input", "cache_write", "output")


class SheetError(Exception):
    """A sheet could not be read as a price sheet. Never a traceback to the user."""


@dataclass(frozen=True)
class PriceRow:
    """One row exactly as the sheet declared it, basis included and unjudged."""

    model: str
    vendor: str
    basis: Basis
    prices: MappingProxyType
    display_name: str = ""
    vendor_claimed_task_cost: float | None = None
    note: str = ""

    def raw(self, token_class: str):
        return self.prices.get(token_class)


@dataclass(frozen=True)
class PricedRow:
    """One row converted to USD per 1M tokens, or marked unmeasurable."""

    model: str
    vendor: str
    serving: str
    tier: str
    unit: str | None
    currency: str | None
    usd_per_1m: MappingProxyType
    display_name: str = ""
    vendor_claimed_task_cost: float | None = None
    unmeasured: str | None = None
    note: str = ""

    @property
    def key(self):
        return (self.model, self.serving, self.tier)


@dataclass(frozen=True)
class Snapshot:
    """A saved price sheet: where it came from and what it said."""

    sheet: str
    fetched_at: str
    rows: tuple
    source_path: str = ""
    chars_per_token: float | None = None

    def __len__(self) -> int:
        return len(self.rows)


def _unmeasured_reason(basis: Basis, chars_per_token) -> str | None:
    if basis.unit is None:
        return "unit not stated; a number without a unit is not a price"
    if basis.unit not in ("per_token", "per_1k_tokens", "per_1m_tokens", "per_character"):
        return f"unit {basis.unit!r} is not convertible to a per-1M-token price"
    if basis.currency is None:
        return "currency not stated; a number without a currency is not a price"
    if basis.unit == "per_character" and not chars_per_token:
        return ("per_character price with no chars_per_token declared; "
                "a character is not a token and this tool will not assume a ratio")
    return None


def normalize_row(row: PriceRow, chars_per_token=None) -> PricedRow:
    """Convert one declared row to USD per 1M tokens, or record why it cannot be."""
    reason = _unmeasured_reason(row.basis, chars_per_token)
    converted = {}
    for token_class in TOKEN_CLASSES:
        raw = row.raw(token_class)
        if reason is not None:
            converted[token_class] = None
            continue
        converted[token_class] = None if raw is None else to_per_1m(
            raw, row.basis.unit, chars_per_token)
    return PricedRow(
        model=row.model,
        vendor=row.vendor,
        serving=row.basis.serving,
        tier=row.basis.tier,
        unit=row.basis.unit,
        currency=row.basis.currency,
        usd_per_1m=MappingProxyType(converted),
        display_name=row.display_name,
        vendor_claimed_task_cost=row.vendor_claimed_task_cost,
        unmeasured=reason,
        note=row.note,
    )


def make_basis(unit=None, currency=None, serving=SERVING_STANDARD, tier=TIER_BASE) -> Basis:
    return Basis(unit=unit, currency=currency,
                 serving=serving or SERVING_STANDARD, tier=tier or TIER_BASE)
