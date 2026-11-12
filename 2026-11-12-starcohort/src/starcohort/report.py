"""The assembled report: everything a reader needs to judge the verdict themselves."""
from dataclasses import dataclass

from . import __version__


@dataclass(frozen=True)
class Report:
    source: str
    prior: object
    census: object
    coverage: object
    findings: tuple
    verdict: object
    params: object
    tool: str = "starcohort"
    version: str = __version__


def build_report(source, prior_path, census, coverage, findings, verdict, params):
    return Report(source=source, prior=prior_path, census=census, coverage=coverage,
                  findings=tuple(findings), verdict=verdict, params=params)


def _cohort_dict(stats):
    return {
        "day": stats.day,
        "size": stats.size,
        "core_size": stats.core_size,
        "core_ratio": stats.core_ratio,
        "core_min": stats.core_min,
        "core_max": stats.core_max,
        "core_span": stats.core_span,
        "core_median": stats.core_median,
        "cohort_span": stats.cohort_span,
        "unmeasured_forks": stats.unmeasured_forks,
        "pinned": stats.pinned,
    }


def _coverage_dict(coverage):
    return {
        "prior_supplied": coverage.prior_supplied,
        "prior_path": coverage.prior_path,
        "total": coverage.total,
        "measurable": coverage.measurable,
        "unmeasurable": coverage.unmeasurable,
        "unmeasurable_ratio": coverage.unmeasurable_ratio,
        "unmeasurable_zero_fork": coverage.unmeasurable_zero_fork,
        "new_names": list(coverage.new_names),
    }


def to_dict(report):
    census = report.census
    return {
        "tool": report.tool,
        "version": report.version,
        "source": report.source,
        "prior": report.prior,
        "corpus": {
            "size": census.corpus_size,
            "min_stars": census.corpus_min_stars,
            "max_stars": census.corpus_max_stars,
            "span": census.corpus_span,
            "undated": [repo.full_name for repo in census.undated],
            "incomplete_results": census.incomplete_results,
        },
        "coverage": _coverage_dict(report.coverage),
        "cohorts": [_cohort_dict(stats) for stats in census.cohorts],
        "findings": [
            {"code": f.code, "severity": f.severity, "subject": f.subject,
             "message": f.message}
            for f in report.findings
        ],
        "verdict": report.verdict.severity,
        "score": report.verdict.score,
        "fail_on": report.verdict.fail_on,
        "gate_failed": report.verdict.gate_failed,
        "exit_code": report.verdict.exit_code,
    }
