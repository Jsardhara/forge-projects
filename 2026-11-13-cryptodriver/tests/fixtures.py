"""Shared builders for cryptodriver's tests.

Every timestamp is derived from an injected reference instant (``NOW``) rather than
hardcoded, so the suite cannot date-rot. The CLI always receives ``--now`` in tests.
"""
from __future__ import annotations

import datetime as dt
import html
from email.utils import format_datetime

UTC = dt.timezone.utc

#: Reference instant used by the CLI tests. Deterministic, and never compared to the
#: wall clock, so this constant cannot rot.
NOW = dt.datetime(2026, 11, 13, 6, 0, 0, tzinfo=UTC)


def iso(when: dt.datetime) -> str:
    """Render a CoinGecko-style timestamp."""
    return when.astimezone(UTC).strftime("%Y-%m-%dT%H:%M:%S.000Z")


def coin_row(
    symbol: str,
    name: str,
    price: float,
    pct,
    when: dt.datetime | None = None,
    coin_id: str | None = None,
) -> dict:
    """One row shaped exactly like a CoinGecko /coins/markets entry."""
    return {
        "id": coin_id or name.lower().replace(" ", "-"),
        "symbol": symbol,
        "name": name,
        "current_price": price,
        "price_change_percentage_24h": pct,
        "last_updated": iso(when or (NOW - dt.timedelta(minutes=20))),
    }


def tape_rows(rows) -> list:
    return list(rows)


def btc_row(pct=-6.85236, when=None, price=68452.0) -> dict:
    return coin_row("btc", "Bitcoin", price, pct, when)


def rss(items, channel="test feed") -> str:
    """Build an RSS 2.0 document. ``items`` = [(title, when, url)]."""
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0"><channel>',
        f"<title>{html.escape(channel)}</title>",
    ]
    for title, when, url in items:
        parts.append(
            "<item>"
            f"<title><![CDATA[{title}]]></title>"
            f"<pubDate>{format_datetime(when.astimezone(UTC))}</pubDate>"
            f'<guid isPermaLink="true">{html.escape(url)}</guid>'
            "<description><![CDATA[<p>body</p>]]></description>"
            "</item>"
        )
    parts.append("</channel></rss>")
    return "".join(parts)


def atom(items, title="test atom") -> str:
    """Build an Atom 1.0 document. ``items`` = [(title, when, url)]."""
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<feed xmlns="http://www.w3.org/2005/Atom">',
        f"<title>{html.escape(title)}</title>",
    ]
    for entry_title, when, url in items:
        parts.append(
            "<entry>"
            f"<title>{html.escape(entry_title)}</title>"
            f'<link rel="alternate" href="{html.escape(url)}"/>'
            f"<updated>{when.astimezone(UTC).strftime('%Y-%m-%dT%H:%M:%SZ')}</updated>"
            "</entry>"
        )
    parts.append("</feed>")
    return "".join(parts)


def fng_doc(value=20, classification="Extreme Fear", when=None) -> str:
    """Fear & Greed payload, newest first."""
    when = when or NOW
    return (
        '{"name": "Fear and Greed Index", "data": [{"value": "%s", '
        '"value_classification": "%s", "timestamp": "%d"}], '
        '"metadata": {"error": null}}'
        % (value, classification, int(when.timestamp()))
    )


#: The real 2026-11-13 Cointelegraph headline that closed the eight-session blind spot.
NVDA_HEADLINE = (
    "Bitcoin slides toward $71K as Nvidia stock tumbles after Huang steps down",
    dt.datetime(2026, 11, 12, 15, 46, 6, tzinfo=UTC),
    "https://cointelegraph.com/news/bitcoin-slides-toward-71k-nvidia-stock-tumbles-huang-steps-down",
)

UNRELATED_HEADLINE = (
    "Gemini's quarterly retail trading volume sinks to 3-year low",
    dt.datetime(2026, 11, 13, 0, 52, 42, tzinfo=UTC),
    "https://cointelegraph.com/news/gemini-retail-volume-three-year-low",
)
