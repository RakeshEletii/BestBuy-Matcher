"""
core/models.py
──────────────
Pure data containers used throughout the pipeline.
No business logic here — just typed structures.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class MatchStatus(str, Enum):
    """Confidence level of a Best Buy product match."""
    MATCHED           = "Matched"
    CLOSEST           = "Closest Match"
    LOW_CONFIDENCE    = "Low Confidence Match"
    NOT_FOUND         = "Not Found"
    ERROR             = "ERROR"


@dataclass
class SearchResult:
    """Raw result returned by the Serper API for a single product."""
    bb_url:     str = ""
    bb_title:   str = ""
    bb_snippet: str = ""
    query:      str = ""


@dataclass
class MatchResult:
    """Final enriched result attached to one spreadsheet row."""
    search:  SearchResult = field(default_factory=SearchResult)
    status:  MatchStatus  = MatchStatus.NOT_FOUND

    # Convenience shorthands
    @property
    def bb_url(self)     -> str: return self.search.bb_url
    @property
    def bb_title(self)   -> str: return self.search.bb_title
    @property
    def bb_snippet(self) -> str: return self.search.bb_snippet
    @property
    def query(self)      -> str: return self.search.query
