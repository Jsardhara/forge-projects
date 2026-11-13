"""cryptodriver -- attribute a crypto price move to a headline, or say no story."""

__version__ = "1.0.0"

from .attribution import ATTRIBUTED, CANNOT_MEASURE, NO_STORY, attribute  # noqa: F401
from .model import Coin, Feed, Headline, ParseError, Tape, parse_feed, parse_tape  # noqa: F401
from .movers import SubjectError, select_movers, select_subject  # noqa: F401

__all__ = [
    "ATTRIBUTED",
    "CANNOT_MEASURE",
    "NO_STORY",
    "Coin",
    "Feed",
    "Headline",
    "ParseError",
    "SubjectError",
    "Tape",
    "__version__",
    "attribute",
    "parse_feed",
    "parse_tape",
    "select_movers",
    "select_subject",
]
