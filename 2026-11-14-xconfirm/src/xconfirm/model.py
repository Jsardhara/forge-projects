"""Payload -> immutable items. Nothing is defaulted; bad input is loud.

Contract: the caller fetches, xconfirm only reads saved bytes. Every parse path
raises ``ParseError`` with the offending field named, because the failure this tool
exists to prevent is a silent zero that reads as a clean result.
"""

from __future__ import annotations

import datetime as dt
import email.utils
import html
import json
import os
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from typing import Iterable, Optional, Sequence

from .outlets import registrable_domain

UTC = dt.timezone.utc
_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
FEED_SUFFIXES = (".xml", ".rss", ".atom")


class ParseError(ValueError):
    """A payload could not be read as what it claims to be."""


@dataclass(frozen=True)
class Item:
    item_id: str
    title: str
    url: str
    outlet: str
    published: dt.datetime
    points: Optional[int]
    text: str = ""
    payload: str = ""


@dataclass(frozen=True)
class Payload:
    label: str
    kind: str
    items: tuple = field(default_factory=tuple)
    dropped: int = 0

    @property
    def newest(self) -> Optional[dt.datetime]:
        if not self.items:
            return None
        return max(item.published for item in self.items)

    def is_stale(self, cutoff: dt.datetime) -> bool:
        newest = self.newest
        return newest is None or newest < cutoff


def strip_html(value: str | None) -> str:
    if not value:
        return ""
    text = html.unescape(str(value))
    text = _TAG_RE.sub(" ", text)
    return _WS_RE.sub(" ", text).strip()


def parse_timestamp(value, naive_offset_minutes: Optional[int] = None) -> dt.datetime:
    """Parse ISO-8601 or RFC-822 into an aware UTC datetime.

    A naive timestamp is refused unless the caller declares the offset it should be
    read in — guessing UTC for a naive WordPress ``date`` field (site-local time)
    would shift every item by hours and silently change the freshness verdict.
    """
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"timestamp must be a non-empty string, got {value!r}")
    raw = value.strip()
    parsed: Optional[dt.datetime] = None
    try:
        parsed = dt.datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        try:
            parsed = email.utils.parsedate_to_datetime(raw)
        except (TypeError, ValueError) as exc:
            raise ParseError(f"unparseable timestamp {value!r}") from exc
    if parsed is None:
        raise ParseError(f"unparseable timestamp {value!r}")
    if parsed.tzinfo is None:
        if naive_offset_minutes is None:
            raise ParseError(
                f"naive timestamp {value!r}: no timezone in the payload — declare one "
                f"with naive_offset_minutes (CLI: --naive-offset) or supply date_gmt"
            )
        parsed = parsed.replace(tzinfo=dt.timezone(dt.timedelta(minutes=naive_offset_minutes)))
    return parsed.astimezone(UTC)


def _require_str(mapping: dict, key: str, where: str) -> str:
    value = mapping.get(key)
    if not isinstance(value, str) or not value.strip():
        raise ParseError(f"{where}: field {key!r} must be a non-empty string, got {value!r}")
    return value.strip()


def _optional_points(value, where: str) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, int):
        raise ParseError(f"{where}: points must be an int or null, got {value!r}")
    if value < 0:
        raise ParseError(f"{where}: points must not be negative, got {value}")
    return value


def _make_item(item_id, title, url, published, points, text, label) -> Item:
    clean_title = strip_html(title)
    if not clean_title:
        raise ParseError(f"{label}: item {item_id!r} has an empty title after cleaning")
    url = url or ""
    return Item(
        item_id=str(item_id),
        title=clean_title,
        url=url,
        outlet=registrable_domain(url),
        published=published,
        points=points,
        text=strip_html(text),
        payload=label,
    )


def parse_hn_payload(data, label: str, naive_offset_minutes: Optional[int] = None) -> tuple:
    """HN Algolia search JSON: {"hits": [...]}."""
    if not isinstance(data, dict):
        raise ParseError(f"{label}: expected an object with 'hits', got {type(data).__name__}")
    hits = data.get("hits")
    if not isinstance(hits, list):
        raise ParseError(f"{label}: 'hits' must be a list, got {type(hits).__name__}")
    items = []
    for index, hit in enumerate(hits):
        where = f"{label}[{index}]"
        if not isinstance(hit, dict):
            raise ParseError(f"{where}: hit must be an object")
        title = _require_str(hit, "title", where)
        url = hit.get("url") or ""
        if not isinstance(url, str):
            raise ParseError(f"{where}: url must be a string or null, got {type(url).__name__}")
        created = _require_str(hit, "created_at", where)
        item_id = hit.get("objectID") or index
        items.append(
            _make_item(
                item_id=item_id,
                title=title,
                url=url,
                published=parse_timestamp(created, naive_offset_minutes),
                points=_optional_points(hit.get("points"), where),
                text=hit.get("story_text") or "",
                label=label,
            )
        )
    return tuple(items)


def parse_wp_payload(data, label: str, naive_offset_minutes: Optional[int] = None) -> tuple:
    """WordPress REST posts: [{"title": {"rendered": ...}, "link": ..., "date_gmt": ...}]."""
    if not isinstance(data, list):
        raise ParseError(f"{label}: expected a JSON array of posts, got {type(data).__name__}")
    items = []
    for index, post in enumerate(data):
        where = f"{label}[{index}]"
        if not isinstance(post, dict):
            raise ParseError(f"{where}: post must be an object, got {type(post).__name__}")
        title = post.get("title")
        if isinstance(title, dict):
            title = title.get("rendered")
        if not isinstance(title, str) or not title.strip():
            raise ParseError(f"{where}: field 'title' must be a non-empty string or {{'rendered': ...}}")
        link = _require_str(post, "link", where)
        if post.get("date_gmt"):
            published = parse_timestamp(post["date_gmt"], 0)
        elif post.get("date"):
            published = parse_timestamp(post["date"], naive_offset_minutes)
        else:
            raise ParseError(f"{where}: neither 'date_gmt' nor 'date' present")
        excerpt = post.get("excerpt")
        if isinstance(excerpt, dict):
            excerpt = excerpt.get("rendered")
        items.append(
            _make_item(
                item_id=post.get("id", index),
                title=title,
                url=link,
                published=published,
                points=None,
                text=excerpt or "",
                label=label,
            )
        )
    return tuple(items)


def _atom_text(entry, names: Sequence[str]) -> str:
    for name in names:
        node = entry.find(f"{{http://www.w3.org/2005/Atom}}{name}")
        if node is not None and node.text:
            return node.text
    return ""


def _atom_link(entry) -> str:
    fallback = ""
    for node in entry.findall("{http://www.w3.org/2005/Atom}link"):
        href = node.get("href") or ""
        if node.get("rel") in (None, "alternate"):
            return href
        fallback = fallback or href
    return fallback


def parse_feed_xml(text: str, label: str, return_dropped: bool = False):
    """RSS 2.0 or Atom. Items with no date are dropped and counted, never defaulted."""
    if not isinstance(text, str) or not text.strip():
        raise ParseError(f"{label}: empty feed")
    try:
        root = ET.fromstring(text)
    except ET.ParseError as exc:
        raise ParseError(f"{label}: not well-formed XML ({exc})") from exc
    rss_items = list(root.iter("item"))
    atom_entries = list(root.iter("{http://www.w3.org/2005/Atom}entry"))
    if not rss_items and not atom_entries:
        raise ParseError(f"{label}: XML contains neither RSS <item> nor Atom <entry>")
    items = []
    dropped = 0
    if rss_items:
        for index, node in enumerate(rss_items):
            title = (node.findtext("title") or "").strip()
            link = (node.findtext("link") or node.findtext("guid") or "").strip()
            published_raw = (node.findtext("pubDate") or node.findtext("date") or "").strip()
            if not title or not link or not published_raw:
                dropped += 1
                continue
            items.append(
                _make_item(
                    item_id=node.findtext("guid") or link,
                    title=title,
                    url=link,
                    published=parse_timestamp(published_raw),
                    points=None,
                    text=node.findtext("description") or "",
                    label=label,
                )
            )
    else:
        for index, entry in enumerate(atom_entries):
            title = _atom_text(entry, ("title",))
            link = _atom_link(entry)
            published_raw = _atom_text(entry, ("published", "updated"))
            if not title or not link or not published_raw:
                dropped += 1
                continue
            items.append(
                _make_item(
                    item_id=_atom_text(entry, ("id",)) or link,
                    title=title,
                    url=link,
                    published=parse_timestamp(published_raw),
                    points=None,
                    text=_atom_text(entry, ("summary", "content")),
                    label=label,
                )
            )
    result = tuple(items)
    return (result, dropped) if return_dropped else result


def _read_text(path: str) -> str:
    try:
        with open(path, "r", encoding="utf-8", errors="strict") as handle:
            return handle.read()
    except FileNotFoundError as exc:
        raise ParseError(f"payload not found: {path}") from exc
    except OSError as exc:
        raise ParseError(f"cannot read payload {path}: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise ParseError(f"payload {path} is not UTF-8: {exc}") from exc


def load_payload(path: str, label: Optional[str] = None, naive_offset_minutes: Optional[int] = None) -> Payload:
    """Load one saved payload, sniffing its kind by extension and then by shape."""
    if not isinstance(path, str) or not path:
        raise ParseError("payload path must be a non-empty string")
    label = label or os.path.basename(path)
    text = _read_text(path)
    lowered = path.lower()
    if lowered.endswith(FEED_SUFFIXES):
        items, dropped = parse_feed_xml(text, label, return_dropped=True)
        return Payload(label=label, kind="feed", items=items, dropped=dropped)
    if lowered.endswith(".json"):
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            raise ParseError(f"{label}: invalid JSON ({exc})") from exc
        if isinstance(data, dict) and isinstance(data.get("hits"), list):
            return Payload(label=label, kind="hn", items=parse_hn_payload(data, label, naive_offset_minutes))
        if isinstance(data, list) and (not data or isinstance(data[0], dict)):
            return Payload(label=label, kind="wp", items=parse_wp_payload(data, label, naive_offset_minutes))
        raise ParseError(f"{label}: JSON is neither HN search ({{'hits': [...]}}) nor a WP post array")
    if text.lstrip().startswith("<"):
        items, dropped = parse_feed_xml(text, label, return_dropped=True)
        return Payload(label=label, kind="feed", items=items, dropped=dropped)
    raise ParseError(f"{label}: unrecognised payload kind (expected .json, .xml, .rss or .atom)")


def newest_across(items: Iterable[Item]) -> Optional[dt.datetime]:
    newest = None
    for item in items:
        if newest is None or item.published > newest:
            newest = item.published
    return newest
