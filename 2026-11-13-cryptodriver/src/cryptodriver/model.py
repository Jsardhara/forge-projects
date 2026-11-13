"""Payload parsing.

Two rules govern this module:

* a payload we cannot read raises :class:`ParseError` -- it never degrades into an empty
  "clean" tape, because an empty tape renders as a confident absence of signal;
* a value that is absent stays ``None``. A missing 24h change is not a 0.00% move.
"""
from __future__ import annotations

import datetime as dt
import json
import math
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from email.utils import parsedate_to_datetime
from typing import Any, Iterable, Optional, Sequence, Tuple

UTC = dt.timezone.utc


class ParseError(ValueError):
    """A payload could not be read as what it claims to be."""


@dataclass(frozen=True)
class Coin:
    coin_id: str
    symbol: str
    name: str
    price: float
    pct_24h: Optional[float]
    last_updated: dt.datetime


@dataclass(frozen=True)
class Tape:
    coins: Tuple[Coin, ...]
    as_of: dt.datetime
    source: str


@dataclass(frozen=True)
class Headline:
    title: str
    url: str
    published: dt.datetime
    source: str


@dataclass(frozen=True)
class Feed:
    headlines: Tuple[Headline, ...]
    newest: Optional[dt.datetime]
    source: str


def parse_timestamp(value: Any, what: str) -> dt.datetime:
    """Parse an ISO-8601 instant and require an explicit timezone."""
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"{what}: expected an ISO-8601 string, got {value!r}")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"
    try:
        parsed = dt.datetime.fromisoformat(text)
    except ValueError as exc:
        raise ParseError(f"{what}: not an ISO-8601 timestamp: {value!r}") from exc
    if parsed.tzinfo is None:
        raise ParseError(f"{what}: timestamp has no timezone: {value!r}")
    return parsed.astimezone(UTC)


def _number(value: Any, what: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ParseError(f"{what}: expected a number, got {value!r}")
    if not math.isfinite(value):
        raise ParseError(f"{what}: not a finite number: {value!r}")
    return float(value)


def _text(value: Any, what: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"{what}: expected a non-empty string, got {value!r}")
    return value.strip()


def parse_coin(row: Any, index: int) -> Coin:
    if not isinstance(row, dict):
        raise ParseError(f"row {index}: expected an object, got {type(row).__name__}")
    symbol = _text(row.get("symbol"), f"row {index} symbol").lower()
    label = f"{symbol} row"
    pct = row.get("price_change_percentage_24h")
    return Coin(
        coin_id=_text(row.get("id", symbol), f"{label} id"),
        symbol=symbol,
        name=_text(row.get("name"), f"{label} name"),
        price=_number(row.get("current_price"), f"{label} current_price"),
        pct_24h=None if pct is None else _number(pct, f"{label} price_change_percentage_24h"),
        last_updated=parse_timestamp(row.get("last_updated"), f"{label} last_updated"),
    )


def parse_tape(payload: Any, source: str = "<memory>") -> Tape:
    """Parse a CoinGecko ``/coins/markets`` array into an immutable :class:`Tape`."""
    if not isinstance(payload, list):
        raise ParseError(f"{source}: expected a JSON array of coins")
    if not payload:
        raise ParseError(f"{source}: payload is empty -- nothing to measure")
    coins = tuple(parse_coin(row, index) for index, row in enumerate(payload))
    symbols = [coin.symbol for coin in coins]
    duplicates = {symbol for symbol in symbols if symbols.count(symbol) > 1}
    if duplicates:
        raise ParseError(f"{source}: duplicate symbols {sorted(duplicates)}")
    return Tape(coins=coins, as_of=max(c.last_updated for c in coins), source=source)


def load_tape(path: str) -> Tape:
    with open(path, "r", encoding="utf-8") as handle:
        try:
            payload = json.load(handle)
        except ValueError as exc:
            raise ParseError(f"{path}: not valid JSON ({exc})") from exc
    return parse_tape(payload, source=path)


def _local_name(tag: str) -> str:
    return tag.rsplit("}", 1)[-1] if "}" in tag else tag


def _child_text(element: ET.Element, *names: str) -> Optional[str]:
    for name in names:
        for child in element:
            if _local_name(child.tag) == name:
                text = (child.text or "").strip()
                if text:
                    return text
    return None


def _entry_url(entry: ET.Element) -> str:
    guid = None
    for child in entry:
        if _local_name(child.tag) == "guid":
            text = (child.text or "").strip()
            permalink = child.attrib.get("isPermaLink", "").lower()
            if text.startswith("http") and permalink != "false":
                guid = text
    if guid:
        return guid
    link = _child_text(entry, "link")
    if link and link.startswith("http"):
        return link
    for child in entry:
        if _local_name(child.tag) == "link":
            href = child.attrib.get("href", "").strip()
            if href.startswith("http"):
                return href
    return guid or link or ""


def _entry_time(entry: ET.Element) -> Optional[dt.datetime]:
    for name in ("pubDate", "published", "updated"):
        raw = _child_text(entry, name)
        if raw is None:
            continue
        try:
            if name == "pubDate":
                parsed = parsedate_to_datetime(raw)
                if parsed.tzinfo is None:
                    parsed = parsed.replace(tzinfo=UTC)
                return parsed.astimezone(UTC)
            return parse_timestamp(raw, name)
        except (TypeError, ValueError, ParseError):
            return None
    return None


def parse_feed(text: str, source: str = "<memory>") -> Feed:
    """Parse an RSS 2.0 or Atom document. Undated items are dropped, never defaulted."""
    if not isinstance(text, str) or not text.strip():
        raise ParseError(f"{source}: feed is empty")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ParseError(f"{source}: not parseable XML ({exc})") from exc
    root_name = _local_name(root.tag)
    if root_name == "rss":
        entries: Sequence[ET.Element] = root.findall(".//item")
    elif root_name == "feed":
        entries = root.findall(".//{*}entry")
    else:
        raise ParseError(f"{source}: root element is <{root_name}>, not an RSS or Atom feed")

    headlines = []
    for entry in entries:
        title = _child_text(entry, "title")
        published = _entry_time(entry)
        if not title or published is None:
            continue
        headlines.append(
            Headline(title=title, url=_entry_url(entry), published=published, source=source)
        )
    ordered = tuple(sorted(headlines, key=lambda h: h.published, reverse=True))
    return Feed(
        headlines=ordered,
        newest=ordered[0].published if ordered else None,
        source=source,
    )


def load_feed(path: str) -> Feed:
    with open(path, "r", encoding="utf-8", errors="replace") as handle:
        return parse_feed(handle.read(), source=path)


def parse_fear_greed(payload: Any) -> Optional[Tuple[int, str]]:
    """Return ``(value, classification)`` or ``None``. Context only -- never a verdict input."""
    try:
        entry = payload["data"][0]
        return int(entry["value"]), str(entry["value_classification"])
    except (KeyError, IndexError, TypeError, ValueError):
        return None


def load_fear_greed(path: str) -> Optional[Tuple[int, str]]:
    try:
        with open(path, "r", encoding="utf-8") as handle:
            return parse_fear_greed(json.load(handle))
    except (OSError, ValueError):
        return None


def merge_feeds(feeds: Iterable[Feed]) -> Tuple[Headline, ...]:
    """Flatten several feeds, newest first, keeping every headline once by URL."""
    seen = set()
    merged = []
    for feed in feeds:
        for headline in feed.headlines:
            key = headline.url or (headline.source, headline.title, headline.published)
            if key in seen:
                continue
            seen.add(key)
            merged.append(headline)
    return tuple(sorted(merged, key=lambda h: h.published, reverse=True))
