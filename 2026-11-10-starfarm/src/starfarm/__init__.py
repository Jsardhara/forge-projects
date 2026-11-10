"""starfarm - star-manipulation classifier for `gh api` search payloads.

Reads one JSON payload already on disk, fires named corpus-level and
per-repository rules, and reports a severity-dominant verdict per repository.
No network, no credentials, no code execution.
"""

__version__ = "1.0.0"
