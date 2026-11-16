"""Units and basis.

A price is a number plus a basis. This module owns the number-to-USD-per-1M
conversion and the named basis, and it returns ``None`` -- never a guess -- when
the basis is not convertible.
"""

from __future__ import annotations

from dataclasses import dataclass

PER_TOKEN = "per_token"
PER_1K_TOKENS = "per_1k_tokens"
PER_1M_TOKENS = "per_1m_tokens"
PER_CHARACTER = "per_character"

SUPPORTED_UNITS = (PER_TOKEN, PER_1K_TOKENS, PER_1M_TOKENS, PER_CHARACTER)

#: Multiplier that turns a value in ``unit`` into USD per 1,000,000 tokens.
_SCALE_TO_1M = {
    PER_TOKEN: 1_000_000.0,
    PER_1K_TOKENS: 1_000.0,
    PER_1M_TOKENS: 1.0,
}

SERVING_STANDARD = "standard"
SERVINGS = (SERVING_STANDARD, "batch", "priority", "flex")
TIER_BASE = "base"


def to_per_1m(value, unit, chars_per_token=None):
    """Return ``value`` expressed in USD per 1M tokens, or None if not convertible.

    ``None`` is the answer for an unstated unit, an unknown unit, a non-numeric
    value, and a per-character price with no declared characters-per-token
    ratio. A zero value is a measurement and is returned as ``0.0``.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    if unit is None:
        return None
    if unit == PER_CHARACTER:
        if chars_per_token is None:
            return None
        if isinstance(chars_per_token, bool) or not isinstance(chars_per_token, (int, float)):
            return None
        if chars_per_token <= 0:
            return None
        return round(float(value) * float(chars_per_token) * 1_000_000.0, 12)
    scale = _SCALE_TO_1M.get(unit)
    if scale is None:
        return None
    return round(float(value) * scale, 12)


@dataclass(frozen=True)
class Basis:
    """What a number means. ``unit`` and ``currency`` may be None: unstated."""

    unit: str | None
    currency: str | None
    serving: str = SERVING_STANDARD
    tier: str = TIER_BASE

    def describe(self) -> str:
        unit = self.unit or "unit-unstated"
        currency = self.currency or "currency-unstated"
        return f"{unit} {currency} serving={self.serving} tier={self.tier}"

    @property
    def is_convertible(self) -> bool:
        """Whether the basis alone permits arithmetic (a ratio is checked later)."""
        return self.unit in SUPPORTED_UNITS and self.currency is not None


def format_per_1m(value) -> str:
    """Render a per-1M price; an unmeasurable one renders as a word, never 0."""
    if value is None:
        return "UNMEASURED"
    if abs(value) < 1.0:
        return f"{value:.4f}"
    return f"{value:.2f}"


def format_pct(value) -> str:
    if value is None:
        return "UNMEASURED"
    return f"{value:+.1f}%"
