"""Shared fixtures for xconfirm tests. Stdlib only, no network."""

from __future__ import annotations

import datetime as dt
import json

UTC = dt.timezone.utc


def mk_item(
    item_id: str = "i1",
    title: str = "Nvidia third affair: Huang agrees to testify",
    url: str = "https://www.techcrunch.com/2026/11/13/huang-testify/",
    published: dt.datetime | None = None,
    points: int | None = 453,
    text: str = "",
    payload: str = "p",
):
    from xconfirm.model import Item
    from xconfirm.outlets import registrable_domain

    return Item(
        item_id=item_id,
        title=title,
        url=url,
        outlet=registrable_domain(url),
        published=published or dt.datetime(2026, 11, 14, 1, 26, tzinfo=UTC),
        points=points,
        text=text,
        payload=payload,
    )


def hn_hit(
    title: str,
    url: str | None,
    created_at: str = "2026-11-14T01:26:00Z",
    points: int | None = 453,
    object_id: str = "1",
    story_text: str | None = None,
):
    return {
        "objectID": object_id,
        "title": title,
        "url": url,
        "points": points,
        "created_at": created_at,
        "story_text": story_text,
    }


def hn_payload(hits):
    return {"hits": hits, "nbHits": len(hits)}


def wp_post(
    title: str,
    link: str,
    date: str | None = "2026-11-14T09:00:00",
    post_id: int = 1,
    excerpt: str = "",
):
    post = {
        "id": post_id,
        "title": {"rendered": title},
        "link": link,
        "excerpt": {"rendered": excerpt},
    }
    if date is not None:
        post["date"] = date
    return post


def rss(items, channel_title: str = "Cointelegraph"):
    """items: list of dicts with title, link, pubDate, description, guid."""
    parts = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<rss version="2.0"><channel>',
        f"<title>{channel_title}</title>",
    ]
    for it in items:
        parts.append("<item>")
        parts.append(f"<title>{it['title']}</title>")
        parts.append(f"<link>{it['link']}</link>")
        parts.append(f"<guid isPermaLink=\"true\">{it.get('guid', it['link'])}</guid>")
        if it.get("pubDate"):
            parts.append(f"<pubDate>{it['pubDate']}</pubDate>")
        if it.get("description"):
            parts.append(f"<description><![CDATA[{it['description']}]]></description>")
        parts.append("</item>")
    parts.append("</channel></rss>")
    return "".join(parts)


def atom(entries):
    parts = ['<?xml version="1.0" encoding="utf-8"?>',
             '<feed xmlns="http://www.w3.org/2005/Atom"><title>ATOM</title>']
    for e in entries:
        parts.append("<entry>")
        parts.append(f"<title>{e['title']}</title>")
        parts.append(f'<link href="{e["href"]}" rel="alternate"/>')
        parts.append(f"<updated>{e['updated']}</updated>")
        if e.get("summary"):
            parts.append(f"<summary>{e['summary']}</summary>")
        parts.append("</entry>")
    parts.append("</feed>")
    return "".join(parts)


def write_json(tmpdir, name, data):
    import os

    path = os.path.join(str(tmpdir), name)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh)
    return path


def write_text(tmpdir, name, text):
    import os

    path = os.path.join(str(tmpdir), name)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path
