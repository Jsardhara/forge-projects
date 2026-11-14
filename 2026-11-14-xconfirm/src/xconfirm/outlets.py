"""Outlet identity.

An outlet is the registrable domain of the item's own URL — never the feed it
arrived in. Two TechCrunch posts are one outlet, whichever payload delivered them.

The public-suffix list here is a deliberately small curated set of the multi-label
suffixes that actually appear in news URLs. It is not the Public Suffix List: an
unrecognised suffix degrades to "last two labels", which is conservative (it may
merge ``a.co.zz`` and ``b.co.zz`` into ``co.zz``) and never splits a real outlet
into two identities where the truth is knowable from the URL alone.
"""

from __future__ import annotations

import ipaddress
from urllib.parse import urlsplit

MULTI_LABEL_SUFFIXES = frozenset({
    "co.uk", "org.uk", "ac.uk", "gov.uk", "me.uk", "ltd.uk", "plc.uk",
    "com.au", "net.au", "org.au", "edu.au", "gov.au",
    "co.nz", "net.nz", "org.nz",
    "co.jp", "or.jp", "ne.jp", "ac.jp", "go.jp",
    "com.br", "net.br", "org.br",
    "com.cn", "net.cn", "org.cn", "gov.cn",
    "co.in", "net.in", "org.in",
    "com.mx", "com.ar", "com.tr", "com.sg", "com.hk", "com.tw", "com.my",
    "com.ph", "com.vn", "com.eg", "com.ng", "com.pk", "com.sa", "com.ua",
    "com.pl", "com.ru", "com.es", "com.pt", "com.gr",
    "co.za", "co.il", "co.kr", "co.id", "co.th", "co.at", "co.no",
    "or.at", "or.kr", "ne.kr",
})


def _host(value: str | None) -> str:
    """Best-effort hostname from a URL or bare host. Empty string when unknown."""
    if not value or not isinstance(value, str):
        return ""
    raw = value.strip()
    if not raw:
        return ""
    if "://" in raw or raw.startswith("//"):
        try:
            return (urlsplit(raw if "://" in raw else "http:" + raw).hostname or "").strip()
        except ValueError:
            return ""
    head = raw.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0]
    if "." not in head or " " in head:
        return ""
    try:
        return (urlsplit("//" + raw).hostname or "").strip()
    except ValueError:
        return ""


def _is_ip(host: str) -> bool:
    try:
        ipaddress.ip_address(host)
    except ValueError:
        return False
    return True


def registrable_domain(url_or_host: str | None) -> str:
    """Return the registrable domain, or "" when the value names no host."""
    host = _host(url_or_host).rstrip(".").lower()
    if not host:
        return ""
    if _is_ip(host):
        return host
    labels = [label for label in host.split(".") if label]
    if len(labels) <= 2:
        return ".".join(labels)
    suffix = ".".join(labels[-2:])
    keep = 3 if suffix in MULTI_LABEL_SUFFIXES else 2
    return ".".join(labels[-keep:])
