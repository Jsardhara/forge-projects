"""The diff: what counts as a price change, and what must never be one.

Two numbers are only comparable when their bases agree. Where the basis moved,
this module reports the move and withholds the percentage instead of computing
one across incomparable units.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .model import TOKEN_CLASSES, PricedRow, SheetError, Snapshot, normalize_row
from .workload import cost_per_task

CHANGED = "CHANGED"
ADDED = "ADDED"
RETIRED = "RETIRED"
RENAMED = "RENAMED"
REBASED = "REBASED"
UNCHANGED = "UNCHANGED"

#: Kinds that mean "something the caller must act on".
ALERTING_KINDS = (CHANGED, RETIRED, RENAMED, REBASED)

_NON_ALNUM = re.compile(r"[^a-z0-9]+")


@dataclass(frozen=True)
class ClassChange:
    token_class: str
    old_usd: float | None
    new_usd: float | None
    pct: float | None


@dataclass(frozen=True)
class RowChange:
    kind: str
    model: str
    old_model: str | None
    vendor: str
    serving: str
    tier: str
    classes: tuple
    work_old: float | None = None
    work_new: float | None = None
    work_pct: float | None = None
    note: str = ""
    vendor_claimed_task_cost: float | None = None


@dataclass(frozen=True)
class CompareResult:
    sheet: str
    old_fetched_at: str
    new_fetched_at: str
    rows: tuple
    unmeasured: tuple
    compared: int
    workload: dict | None = None

    def by_kind(self, kind):
        return tuple(row for row in self.rows if row.kind == kind)

    def kinds(self):
        return {row.kind for row in self.rows}

    @property
    def unchanged(self) -> int:
        return len(self.by_kind(UNCHANGED))

    @property
    def changed(self) -> int:
        return sum(1 for row in self.rows if row.kind in ALERTING_KINDS)


def compare(old: Snapshot, new: Snapshot, *, workload=None, chars_per_token=None,
            tolerance=1e-9, aliases=None) -> CompareResult:
    """Diff two snapshots of the same sheet."""
    if old.sheet != new.sheet:
        raise SheetError(
            f"these are different sheets ({old.sheet!r} vs {new.sheet!r}); "
            "diffing them would compare unrelated rows. Pass --sheet-name to "
            "stamp both sides with one identity."
        )
    ratio = chars_per_token
    if ratio is None:
        ratio = new.chars_per_token if new.chars_per_token is not None else old.chars_per_token

    old_rows, old_unmeasured = _measured(old, ratio)
    new_rows, new_unmeasured = _measured(new, ratio)
    pairs = _pair(old_rows, new_rows, aliases or {})

    rows = []
    compared = 0
    for old_key, new_key, hint in pairs:
        if old_key is None:
            rows.append(_single(ADDED, new_rows[new_key], workload))
        elif new_key is None:
            rows.append(_single(RETIRED, old_rows[old_key], workload))
        else:
            compared += 1
            rows.append(_pair_change(old_rows[old_key], new_rows[new_key], hint,
                                     workload, tolerance))

    rows.sort(key=lambda row: (row.model, row.serving, row.tier))
    return CompareResult(
        sheet=new.sheet,
        old_fetched_at=old.fetched_at,
        new_fetched_at=new.fetched_at,
        rows=tuple(rows),
        unmeasured=tuple(old_unmeasured + new_unmeasured),
        compared=compared,
        workload=dict(workload) if workload else None,
    )


def _measured(snapshot, ratio):
    keyed = {}
    unmeasured = []
    for row in snapshot.rows:
        priced = normalize_row(row, ratio)
        if priced.unmeasured is not None:
            unmeasured.append(priced)
            continue
        keyed[priced.key] = priced
    return keyed, unmeasured


def _pair(old_rows, new_rows, aliases):
    """Decide which old row corresponds to which new row, and on what grounds."""
    pairs = []
    shared = set(old_rows) & set(new_rows)
    for key in sorted(shared):
        pairs.append((key, key, None))

    leftover_old = {k: old_rows[k] for k in set(old_rows) - shared}
    leftover_new = {k: new_rows[k] for k in set(new_rows) - shared}

    for old_key, target in _alias_pairs(leftover_old, leftover_new, aliases):
        pairs.append((old_key, target, RENAMED))
        leftover_old.pop(old_key, None)
        leftover_new.pop(target, None)

    for old_key, target in _rebase_pairs(leftover_old, leftover_new):
        pairs.append((old_key, target, REBASED))
        leftover_old.pop(old_key, None)
        leftover_new.pop(target, None)

    for old_key, target in _display_name_pairs(leftover_old, leftover_new):
        pairs.append((old_key, target, RENAMED))
        leftover_old.pop(old_key, None)
        leftover_new.pop(target, None)

    for key in sorted(leftover_old):
        pairs.append((key, None, None))
    for key in sorted(leftover_new):
        pairs.append((None, key, None))
    return pairs


def _alias_pairs(leftover_old, leftover_new, aliases):
    pairs = []
    for old_key in sorted(leftover_old):
        target_model = aliases.get(old_key[0])
        if target_model is None:
            continue
        candidate = (target_model, old_key[1], old_key[2])
        if candidate in leftover_new:
            pairs.append((old_key, candidate))
    return pairs


def _rebase_pairs(leftover_old, leftover_new):
    """Same model id, different serving or tier: the basis moved, not the price."""
    new_by_model = {}
    for key in leftover_new:
        new_by_model.setdefault(key[0], []).append(key)
    old_by_model = {}
    for key in leftover_old:
        old_by_model.setdefault(key[0], []).append(key)
    pairs = []
    for old_key in leftover_old:
        candidates = [k for k in new_by_model.get(old_key[0], ()) if k[1:] != old_key[1:]]
        if len(candidates) != 1:
            continue
        new_key = candidates[0]
        backwards = [k for k in old_by_model.get(new_key[0], ()) if k[1:] != new_key[1:]]
        if len(backwards) == 1:
            pairs.append((old_key, new_key))
    return pairs


def _normalize_name(text):
    return _NON_ALNUM.sub(" ", (text or "").lower()).strip()


def _display_name_pairs(leftover_old, leftover_new):
    """A rename is inferred only when exactly one row on each side claims a name."""
    old_groups = {}
    for key, row in leftover_old.items():
        name = _normalize_name(row.display_name)
        if name:
            old_groups.setdefault((row.vendor, name), []).append(key)
    new_groups = {}
    for key, row in leftover_new.items():
        name = _normalize_name(row.display_name)
        if name:
            new_groups.setdefault((row.vendor, name), []).append(key)
    pairs = []
    for group, old_keys in old_groups.items():
        new_keys = new_groups.get(group, [])
        if len(old_keys) != 1 or len(new_keys) != 1:
            continue
        old_key, new_key = old_keys[0], new_keys[0]
        if old_key[1:] != new_key[1:]:
            continue
        pairs.append((old_key, new_key))
    return pairs


def _single(kind, priced: PricedRow, workload):
    classes = tuple(
        ClassChange(cls, None if kind == ADDED else priced.usd_per_1m.get(cls),
                    priced.usd_per_1m.get(cls) if kind == ADDED else None, None)
        for cls in TOKEN_CLASSES
        if priced.usd_per_1m.get(cls) is not None
    )
    work = cost_per_task(priced.usd_per_1m, workload) if workload else None
    return RowChange(
        kind=kind,
        model=priced.model,
        old_model=priced.model if kind == RETIRED else None,
        vendor=priced.vendor,
        serving=priced.serving,
        tier=priced.tier,
        classes=classes,
        work_old=work if kind == RETIRED else None,
        work_new=work if kind == ADDED else None,
        work_pct=None,
        note=priced.note,
        vendor_claimed_task_cost=priced.vendor_claimed_task_cost,
    )


def _pair_change(old_row: PricedRow, new_row: PricedRow, hint, workload, tolerance):
    basis_notes = []
    if old_row.serving != new_row.serving:
        basis_notes.append(f"serving {old_row.serving} -> {new_row.serving}")
    if old_row.tier != new_row.tier:
        basis_notes.append(f"tier {old_row.tier} -> {new_row.tier}")
    if old_row.currency != new_row.currency:
        basis_notes.append(f"currency {old_row.currency} -> {new_row.currency}")
    rebased = bool(basis_notes)

    classes = []
    for token_class in TOKEN_CLASSES:
        old_usd = old_row.usd_per_1m.get(token_class)
        new_usd = new_row.usd_per_1m.get(token_class)
        if old_usd is None and new_usd is None:
            continue
        if old_usd is None or new_usd is None:
            classes.append(ClassChange(token_class, old_usd, new_usd, None))
            continue
        if _is_changed(old_usd, new_usd, tolerance):
            classes.append(ClassChange(
                token_class, old_usd, new_usd,
                None if rebased else _pct(old_usd, new_usd)))

    work_old = cost_per_task(old_row.usd_per_1m, workload) if workload else None
    work_new = cost_per_task(new_row.usd_per_1m, workload) if workload else None
    work_pct = None
    if not rebased and work_old is not None and work_new is not None:
        work_pct = _pct(work_old, work_new)

    if rebased:
        kind = REBASED
        note = "basis changed: " + "; ".join(basis_notes) + "; percentage withheld"
    elif classes or hint == RENAMED:
        kind = RENAMED if hint == RENAMED else CHANGED
        note = ""
    else:
        kind = UNCHANGED
        note = ""

    return RowChange(
        kind=kind,
        model=new_row.model,
        old_model=old_row.model if old_row.model != new_row.model else None,
        vendor=new_row.vendor,
        serving=new_row.serving,
        tier=new_row.tier,
        classes=tuple(classes),
        work_old=work_old,
        work_new=work_new,
        work_pct=work_pct,
        note=note,
        vendor_claimed_task_cost=(
            new_row.vendor_claimed_task_cost
            if new_row.vendor_claimed_task_cost is not None
            else old_row.vendor_claimed_task_cost),
    )


def _is_changed(old_usd, new_usd, tolerance):
    denominator = max(abs(old_usd), abs(new_usd))
    if denominator == 0:
        return False
    return abs(new_usd - old_usd) / denominator > tolerance


def _pct(old_value, new_value):
    if old_value == 0:
        return None
    return (new_value - old_value) / old_value * 100.0
