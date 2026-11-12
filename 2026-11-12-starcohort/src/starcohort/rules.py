"""The five census rules.

Each rule states its reasoning beside its threshold, because a threshold without
a reason is a number nobody can argue with. Severity is the worst single finding's
severity -- stacked findings never promote (see verdict.py).
"""
from dataclasses import dataclass

SEVERITY_RANK = {"PASS": 0, "INFO": 1, "WARN": 2, "FLAG": 3}


@dataclass(frozen=True)
class Finding:
    code: str
    severity: str
    subject: str
    message: str


@dataclass(frozen=True)
class RuleParams:
    """Thresholds, all overridable from the CLI."""

    # A cohort needs this many rows before its shape means anything.
    min_cohort: int = 5
    # Zero forks across a whole creation day is the signature: real attention
    # converts to forks, a purchased count does not.
    zero_fork_ratio: float = 0.80
    # A genuine cohort of same-day repositories spreads across the star range.
    # A farm compresses into a sliver of it.
    span_ratio: float = 0.05
    # Blind fraction at which a delta verdict stops being trustworthy.
    coverage_warn: float = 0.40
    coverage_flag: float = 0.70
    # One creation day holding most of the corpus means the ranking is one cohort.
    dominance_ratio: float = 0.50


def _pct(value):
    return "%.1f%%" % (value * 100.0)


def _zero_fork_rule(census, params, out):
    for stats in census.cohorts:
        if stats.size < params.min_cohort or stats.core_ratio < params.zero_fork_ratio:
            continue
        out.append(Finding(
            code="SC-001",
            severity="FLAG",
            subject=stats.day,
            message="%d of %d repositories created %s have zero forks (%s) -- "
                    "a cohort, not %d adoptions"
                    % (stats.core_size, stats.size, stats.day,
                       _pct(stats.core_ratio), stats.core_size),
        ))


def _band_rule(census, params, out):
    if census.corpus_span <= 0:
        return
    for stats in census.cohorts:
        if stats.core_size < params.min_cohort or stats.core_span is None:
            continue
        ratio = stats.core_span / census.corpus_span
        if ratio >= params.span_ratio:
            continue
        out.append(Finding(
            code="SC-002",
            severity="FLAG",
            subject=stats.day,
            message="the %d zero-fork repos of %s occupy %d of the corpus's %d "
                    "stars (%s) -- a compressed band, not a spread"
                    % (stats.core_size, stats.day, stats.core_span,
                       census.corpus_span, _pct(ratio)),
        ))


def _coverage_rule(coverage, params, out):
    if not coverage.prior_supplied or coverage.unmeasurable_ratio is None:
        return
    ratio = coverage.unmeasurable_ratio
    if ratio <= params.coverage_warn:
        return
    severity = "FLAG" if ratio > params.coverage_flag else "WARN"
    out.append(Finding(
        code="SC-003",
        severity=severity,
        subject="coverage",
        message="%d/%d rows (%s) first appear today and carry no prior -- a delta "
                "verdict cannot see them, %d of them zero-fork"
                % (coverage.unmeasurable, coverage.total, _pct(ratio),
                   coverage.unmeasurable_zero_fork),
    ))


def _pinning_rule(census, params, out):
    for stats in census.cohorts:
        if not stats.pinned or stats.core_size < params.min_cohort:
            continue
        out.append(Finding(
            code="SC-004",
            severity="WARN",
            subject=stats.day,
            message="the %s zero-fork band starts at the corpus floor (%d stars) -- "
                    "the star-sorted page cut truncates it, so the cohort is >=%d, "
                    "not %d"
                    % (stats.day, census.corpus_min_stars, stats.core_size,
                       stats.core_size),
        ))


def _dominance_rule(census, params, out):
    if census.corpus_size <= 0:
        return
    for stats in census.cohorts:
        share = stats.size / census.corpus_size
        if share < params.dominance_ratio:
            continue
        out.append(Finding(
            code="SC-005",
            severity="INFO",
            subject=stats.day,
            message="%d of %d rows (%s) were created on %s -- this corpus is one "
                    "cohort, so any star-ranked reading of it is a reading of that "
                    "cohort" % (stats.size, census.corpus_size, _pct(share), stats.day),
        ))


def evaluate(census, coverage, params=None):
    """Run every rule. Returns findings ordered worst-first, then by code."""
    params = params or RuleParams()
    out = []
    _zero_fork_rule(census, params, out)
    _band_rule(census, params, out)
    _coverage_rule(coverage, params, out)
    _pinning_rule(census, params, out)
    _dominance_rule(census, params, out)
    return tuple(sorted(out, key=lambda f: (-SEVERITY_RANK[f.severity], f.code,
                                            f.subject)))


def codes(findings):
    """The distinct rule codes present, in order of first appearance."""
    seen = []
    for finding in findings:
        if finding.code not in seen:
            seen.append(finding.code)
    return seen
