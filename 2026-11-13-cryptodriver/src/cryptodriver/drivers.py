"""Headline-to-subject matching with an explicit, inspectable driver scope table.

No embeddings, no LLM, no inference from co-occurrence. A headline qualifies for a
subject only when it **names** that subject, or names a macro driver whose declared
``scope`` contains that subject's symbol. Every match carries the token n-grams that
produced it, so a reader can audit the link instead of trusting it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Dict, Iterable, List, Optional, Sequence, Tuple

from .model import Coin, Headline

#: Symbols that are ordinary English words or fragments. Matched only via the full name,
#: never as a bare token -- "near-term" is not NEAR, "the missing link" is not Chainlink.
AMBIGUOUS_SYMBOLS = frozenset(
    {"near", "link", "hype", "leo", "sol", "ada", "uni", "trx", "wbt", "figr_heloc"}
)

#: Coin names that *contain* another coin's name. Consumed longest-first so that
#: "Bitcoin Cash" can never attribute BTC.
COMPOUND_NAMES = ("bitcoin cash", "bitcoin sv", "ethereum classic", "ethereum pow", "usd coin")

_FOLD = str.maketrans(
    {
        "\u2018": "'",
        "\u2019": "'",
        "\u201c": '"',
        "\u201d": '"',
        "\u2013": "-",
        "\u2014": "-",
        "\u00a0": " ",
    }
)
_TOKEN_RE = re.compile(r"[a-z0-9][a-z0-9'&.\-]*")


@dataclass(frozen=True)
class Driver:
    key: str
    channel: str
    phrases: Tuple[str, ...]
    scope: frozenset


#: A small curated vocabulary, each entry with the transmission channel it stands for and
#: the subjects it is allowed to explain. The scope is the guard that stops a macro story
#: being pasted onto an idiosyncratic move: an Nvidia headline explains crypto beta, not
#: a privacy-coin sell-off.
MACRO_DRIVERS: Tuple[Driver, ...] = (
    Driver(
        key="nvidia",
        channel="ai-capex risk-off",
        phrases=("nvidia", "jensen huang"),
        scope=frozenset({"btc", "eth"}),
    ),
    Driver(
        key="fed",
        channel="rates / policy",
        phrases=("federal reserve", "fomc", "rate cut", "rate hike", "fed"),
        scope=frozenset({"btc", "eth"}),
    ),
    Driver(
        key="etf",
        channel="spot-etf flows",
        phrases=("spot bitcoin etf", "bitcoin etf", "etf outflows", "etf inflows"),
        scope=frozenset({"btc", "eth"}),
    ),
)


@dataclass(frozen=True)
class Match:
    headline: Headline
    kind: str
    matched: Tuple[str, ...]
    driver_key: Optional[str] = None
    channel: Optional[str] = None


def tokenize(text: str) -> Tuple[str, ...]:
    """Lowercase word tokens, punctuation folded, apostrophes kept inside words."""
    if not text:
        return ()
    folded = text.translate(_FOLD).lower()
    tokens = []
    for raw in _TOKEN_RE.findall(folded):
        cleaned = raw.rstrip("'&.-")
        if cleaned:
            tokens.append(cleaned)
    return tuple(tokens)


def _occurrences(tokens: Sequence[str], phrase: Sequence[str]) -> Iterable[int]:
    width = len(phrase)
    for start in range(0, len(tokens) - width + 1):
        if tuple(tokens[start : start + width]) == tuple(phrase):
            yield start


def _candidates(
    coin: Coin,
    drivers: Sequence[Driver],
    known_names: Sequence[str],
) -> Tuple[Tuple[Tuple[str, ...], str, Optional[Driver]], ...]:
    """Phrase -> (kind, driver). Subject name beats a shadow; shadows only consume."""
    table: Dict[Tuple[str, ...], Tuple[str, Optional[Driver]]] = {}
    for name in COMPOUND_NAMES:
        tokens = tokenize(name)
        if tokens:
            table[tokens] = ("shadow", None)
    for name in known_names:
        tokens = tokenize(name)
        if tokens:
            table.setdefault(tokens, ("shadow", None))

    name_tokens = tokenize(coin.name)
    if name_tokens:
        table[name_tokens] = ("subject", None)
    if len(coin.symbol) >= 2 and coin.symbol not in AMBIGUOUS_SYMBOLS:
        table[(coin.symbol,)] = ("subject", None)
    for driver in drivers:
        if coin.symbol not in driver.scope:
            continue
        for phrase in driver.phrases:
            tokens = tokenize(phrase)
            if tokens:
                table[tokens] = ("macro", driver)

    ordered = [(phrase, kind, driver) for phrase, (kind, driver) in table.items()]
    ordered.sort(key=lambda item: (-len(item[0]), " ".join(item[0])))
    return tuple(ordered)


def _match_one(
    headline: Headline,
    coin: Coin,
    drivers: Sequence[Driver],
    known_names: Sequence[str],
) -> Tuple[Match, ...]:
    tokens = tokenize(headline.title)
    if not tokens:
        return ()
    consumed = set()
    subject_phrases: List[str] = []
    macro_phrases: Dict[str, List[str]] = {}
    macro_channels: Dict[str, str] = {}

    for phrase, kind, driver in _candidates(coin, drivers, known_names):
        for start in _occurrences(tokens, phrase):
            span = range(start, start + len(phrase))
            if consumed.intersection(span):
                continue
            consumed.update(span)
            text = " ".join(phrase)
            if kind == "subject":
                subject_phrases.append(text)
            elif kind == "macro" and driver is not None:
                macro_phrases.setdefault(driver.key, []).append(text)
                macro_channels[driver.key] = driver.channel
            break

    matches: List[Match] = []
    if subject_phrases:
        matches.append(
            Match(
                headline=headline,
                kind="subject",
                matched=tuple(sorted(set(subject_phrases))),
            )
        )
    for key in sorted(macro_phrases):
        matches.append(
            Match(
                headline=headline,
                kind="macro",
                matched=tuple(sorted(set(macro_phrases[key]))),
                driver_key=key,
                channel=macro_channels[key],
            )
        )
    return tuple(matches)


def match_headlines(
    headlines: Sequence[Headline],
    coin: Coin,
    drivers: Sequence[Driver] = MACRO_DRIVERS,
    known_names: Sequence[str] = (),
) -> Tuple[Match, ...]:
    """Every qualifying match, subject first, then macro drivers by key."""
    matches: List[Match] = []
    for headline in headlines:
        matches.extend(_match_one(headline, coin, drivers, known_names))
    matches.sort(key=lambda m: (0 if m.kind == "subject" else 1, m.driver_key or ""))
    return tuple(matches)
