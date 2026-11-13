"""Mover ranking and subject selection.

Stablecoins are excluded **by symbol**, not by a price heuristic: a stable that de-pegs
1% is not the story of the tape, and USDT/USDC/USDS/USDE/DAI all sit in today's top 25
printing ~0.00%.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Tuple

from .model import Coin, Tape

#: Numeraire and dollar-pegged assets. A move in these is a move in the ruler.
STABLE_SYMBOLS = frozenset(
    {
        "usdt",
        "usdc",
        "usds",
        "usde",
        "dai",
        "busd",
        "tusd",
        "fdusd",
        "pyusd",
        "usdd",
        "frax",
        "lusd",
        "usdp",
        "gusd",
        "rlusd",
        "usd1",
        "usdt0",
    }
)


class SubjectError(ValueError):
    """The requested subject cannot be measured on this tape."""


@dataclass(frozen=True)
class Mover:
    coin: Coin

    @property
    def magnitude(self) -> float:
        return abs(self.coin.pct_24h or 0.0)


@dataclass(frozen=True)
class Movers:
    ranked: Tuple[Mover, ...]
    excluded_stable: Tuple[Coin, ...]
    unmeasured: Tuple[Coin, ...]
    breadth_negative: int
    breadth_total: int
    breadth_leader_negative: bool

    @property
    def breadth_ratio(self) -> float:
        """Share of the measured tape moving in the leader's direction."""
        if self.breadth_total == 0:
            return 0.0
        if self.breadth_leader_negative:
            return self.breadth_negative / self.breadth_total
        return (self.breadth_total - self.breadth_negative) / self.breadth_total


def select_movers(tape: Tape) -> Movers:
    stables = tuple(coin for coin in tape.coins if coin.symbol in STABLE_SYMBOLS)
    rest = tuple(coin for coin in tape.coins if coin.symbol not in STABLE_SYMBOLS)
    measured = tuple(Mover(coin) for coin in rest if coin.pct_24h is not None)
    unmeasured = tuple(coin for coin in rest if coin.pct_24h is None)
    ranked = tuple(sorted(measured, key=lambda m: (-m.magnitude, m.coin.symbol)))
    negatives = sum(1 for mover in measured if (mover.coin.pct_24h or 0.0) < 0)
    return Movers(
        ranked=ranked,
        excluded_stable=stables,
        unmeasured=unmeasured,
        breadth_negative=negatives,
        breadth_total=len(measured),
        breadth_leader_negative=bool(ranked) and (ranked[0].coin.pct_24h or 0.0) < 0,
    )


def select_subject(movers: Movers, symbol: Optional[str] = None) -> Mover:
    """Pick the move to explain: the largest non-stable magnitude, or a named symbol."""
    if symbol:
        wanted = symbol.strip().lower()
        if wanted in STABLE_SYMBOLS:
            raise SubjectError(
                f"{wanted} is a stablecoin -- its move is the ruler, not the measurement"
            )
        for mover in movers.ranked:
            if mover.coin.symbol == wanted:
                return mover
        for coin in movers.unmeasured:
            if coin.symbol == wanted:
                raise SubjectError(f"{wanted} carries no 24h change on this tape")
        raise SubjectError(f"{wanted} is not in the tape")
    if not movers.ranked:
        raise SubjectError("no non-stablecoin on this tape carries a 24h change")
    return movers.ranked[0]
