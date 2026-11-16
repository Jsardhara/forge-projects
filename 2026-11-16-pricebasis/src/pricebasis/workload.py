"""Cost per unit of work, from a declared workload mix and nothing else."""

from __future__ import annotations

from .model import TOKEN_CLASSES


class WorkloadError(ValueError):
    """A workload mix could not be parsed."""


def parse_workload(spec: str) -> dict:
    """Parse ``input=20000,cached_input=80000,output=8000`` into token counts."""
    if spec is None:
        raise WorkloadError("workload: nothing given")
    workload = {}
    for chunk in str(spec).split(","):
        chunk = chunk.strip()
        if not chunk:
            continue
        if "=" not in chunk:
            raise WorkloadError(
                f"workload: {chunk!r} is not class=count (classes: {', '.join(TOKEN_CLASSES)})")
        name, _, raw = chunk.partition("=")
        name = name.strip()
        if name not in TOKEN_CLASSES:
            raise WorkloadError(
                f"workload: {name!r} is not a token class (classes: {', '.join(TOKEN_CLASSES)})")
        try:
            count = int(raw.strip())
        except ValueError:
            raise WorkloadError(f"workload: {raw.strip()!r} is not a whole number of tokens") from None
        if count < 0:
            raise WorkloadError(f"workload: {name} cannot be negative")
        workload[name] = count
    if not workload:
        raise WorkloadError("workload: no token classes given")
    return workload


def cost_per_task(usd_per_1m, workload):
    """USD for one task under ``workload``, or None if a needed class is unpriced.

    A class the row does not price is never substituted with another class's
    price and never read as zero -- either of those would invent a saving.
    """
    if not workload:
        return None
    total = 0.0
    for token_class, tokens in workload.items():
        if not tokens:
            continue
        price = usd_per_1m.get(token_class)
        if price is None:
            return None
        total += tokens * price / 1_000_000.0
    return total
