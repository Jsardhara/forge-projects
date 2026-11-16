"""pricebasis -- diff two price sheets without comparing numbers whose bases differ."""

from __future__ import annotations

__version__ = "0.1.0"

from .changelog import ChangelogError, append_changelog, read_changelog
from .diff import ClassChange, CompareResult, RowChange, compare
from .model import PriceRow, PricedRow, SheetError, Snapshot, normalize_row
from .rules import Finding, evaluate
from .sheet import load_snapshot
from .units import Basis, format_per_1m, format_pct, to_per_1m
from .verdict import SEVERITY_RANK, Verdict, verdict
from .workload import cost_per_task, parse_workload

__all__ = [
    "Basis",
    "ChangelogError",
    "ClassChange",
    "CompareResult",
    "Finding",
    "PriceRow",
    "PricedRow",
    "RowChange",
    "SEVERITY_RANK",
    "SheetError",
    "Snapshot",
    "Verdict",
    "append_changelog",
    "compare",
    "cost_per_task",
    "evaluate",
    "format_pct",
    "format_per_1m",
    "load_snapshot",
    "normalize_row",
    "parse_workload",
    "read_changelog",
    "to_per_1m",
    "verdict",
    "__version__",
]
