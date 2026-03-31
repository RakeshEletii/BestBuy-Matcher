"""
core/matcher.py
───────────────
Scores how well a Best Buy product title matches the original
Newegg product name and assigns a ``MatchStatus``.

Algorithm
---------
Word-overlap (Jaccard-like):
    score = |common_words| / |product_name_words|

Thresholds (configurable in config/settings.py):
    score >= MATCH_THRESHOLD_HIGH  →  Matched
    score >= MATCH_THRESHOLD_MED   →  Closest Match
    score <  MATCH_THRESHOLD_MED   →  Low Confidence Match
    no URL found                   →  Not Found
"""

from __future__ import annotations

import re

import config.settings as cfg
from core.models import MatchResult, MatchStatus, SearchResult
from utils.logger import get_logger

log = get_logger()

_TOKEN_RE = re.compile(r"[a-zA-Z0-9]+")


def _tokenise(text: str) -> frozenset[str]:
    """Lowercase alphanumeric tokens, stopwords removed."""
    return frozenset(
        t for t in _TOKEN_RE.findall(text.lower())
        if t not in cfg.STOPWORDS
    )


def classify(product_name: str, result: SearchResult) -> MatchResult:
    """
    Given the original *product_name* and a *SearchResult*, return a
    fully-populated ``MatchResult``.

    Parameters
    ----------
    product_name:
        The Newegg product name used to generate the search query.
    result:
        The best candidate URL/title/snippet returned by Serper.

    Returns
    -------
    MatchResult
    """
    if not result.bb_url:
        log.debug("No URL returned → Not Found  |  %s", product_name[:60])
        return MatchResult(search=result, status=MatchStatus.NOT_FOUND)

    name_tokens  = _tokenise(product_name)
    title_tokens = _tokenise(result.bb_title)

    if not name_tokens:
        status = MatchStatus.LOW_CONFIDENCE
    else:
        overlap = name_tokens & title_tokens
        score   = len(overlap) / len(name_tokens)

        if score >= cfg.MATCH_THRESHOLD_HIGH:
            status = MatchStatus.MATCHED
        elif score >= cfg.MATCH_THRESHOLD_MED:
            status = MatchStatus.CLOSEST
        else:
            status = MatchStatus.LOW_CONFIDENCE

        log.debug(
            "Score %.2f (%d/%d tokens matched) → %s  |  %s",
            score, len(overlap), len(name_tokens), status.value, product_name[:50],
        )

    return MatchResult(search=result, status=status)
