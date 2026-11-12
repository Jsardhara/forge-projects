"""Text and JSON rendering. Both carry the same coverage ledger."""
import json

from .report import to_dict


def _count(stats):
    """A pinned count is a lower bound. Say so in the output, not only in the rule."""
    if stats.pinned:
        return ">=%d" % stats.core_size
    return str(stats.core_size)


def _coverage_line(coverage):
    if not coverage.prior_supplied:
        return ("coverage: no prior supplied -- the measurable fraction is unknown "
                "(pass --prior to measure it)")
    return ("coverage: measurable %d/%d, unmeasurable %d/%d (%s, %d of them zero-fork)"
            % (coverage.measurable, coverage.total, coverage.unmeasurable,
               coverage.total, "%.1f%%" % (coverage.unmeasurable_ratio * 100.0),
               coverage.unmeasurable_zero_fork))


def render_text(report):
    census = report.census
    lines = [
        "%s %s -- %d repos, %d cohorts, corpus stars %d..%d"
        % (report.tool, report.version, census.corpus_size, len(census.cohorts),
           census.corpus_min_stars, census.corpus_max_stars),
        _coverage_line(report.coverage),
    ]
    if census.undated:
        lines.append("  %d rows carry no creation date and are outside every cohort: %s"
                     % (len(census.undated),
                        ", ".join(repo.full_name for repo in census.undated[:5])))
    lines.append("cohorts:")
    for stats in census.cohorts:
        if stats.core_size:
            band = "band %d..%d (span %d)" % (stats.core_min, stats.core_max,
                                              stats.core_span)
            core = "zero-fork %s (%.1f%%)" % (_count(stats), stats.core_ratio * 100.0)
        else:
            band = "no zero-fork band"
            core = "zero-fork 0"
        lines.append("  %s  n=%d  %s  %s" % (stats.day, stats.size, core, band))

    verdict = report.verdict
    flagged = sum(1 for f in report.findings if f.severity == "FLAG")
    label = "CLEAR" if verdict.severity == "PASS" else verdict.severity
    lines.append("verdict: %s - score %d/%d - %d findings (%d flagged) - gate: %s"
                 % (label, verdict.score, 100, len(report.findings),
                    flagged, "FAIL" if verdict.gate_failed else "PASS"))
    for finding in report.findings:
        lines.append("  %-4s %s  %s" % (finding.severity, finding.code, finding.message))
    if not report.findings:
        lines.append("  no cohort in this corpus shows a farm signature")
    return "\n".join(lines)


def render_json(report):
    return json.dumps(to_dict(report), indent=2, sort_keys=True)


def render(report, fmt):
    if fmt == "json":
        return render_json(report)
    return render_text(report)
