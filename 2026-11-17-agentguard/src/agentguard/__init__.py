"""agentguard — post-hoc tool-call audit for AI agents.

Read the log you already have, apply a rule set that can see the arguments, and get
a ranked list of what a human must review — plus a coverage figure, so a partial
audit can never be reported as a clean one.
"""

__version__ = "1.0.0"

from .analyze import Finding, Report, analyze  # noqa: F401
from .loader import LoadResult, load_jsonl, parse_lines  # noqa: F401
from .model import ToolCall, Unreviewable  # noqa: F401
from .rules import Rule, RuleError, RuleSet  # noqa: F401
from .verdict import Verdict, decide, score_findings  # noqa: F401

__all__ = [
    "Finding",
    "LoadResult",
    "Report",
    "Rule",
    "RuleError",
    "RuleSet",
    "ToolCall",
    "Unreviewable",
    "Verdict",
    "analyze",
    "decide",
    "load_jsonl",
    "parse_lines",
    "score_findings",
]
