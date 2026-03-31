"""
core/query_builder.py
─────────────────────
Converts a raw Newegg product name into a focused
site:bestbuy.com search query that returns accurate results.

Strategy
--------
1. Strip parenthetical spec noise  (e.g. "(2.5K Single Front Recording)")
2. Trim to a sensible character budget — long names confuse search engines
3. Trim at the last word boundary so we never split mid-token
4. Prefix with `site:bestbuy.com` to restrict results to Best Buy only
"""

from __future__ import annotations

import re

import config.settings as cfg


# Compiled once at import time for performance
_PARENS_RE = re.compile(r'\(.*?\)')
_MULTI_SPACE_RE = re.compile(r'\s{2,}')


def build_query(product_name: str) -> str:
    """
    Return a ``site:bestbuy.com`` search query derived from *product_name*.

    Parameters
    ----------
    product_name:
        Raw product name as it appears in the spreadsheet.

    Returns
    -------
    str
        A Google search query string ready to be sent to Serper.

    Examples
    --------
    >>> build_query("Vantrue N4-G Dual Dash Cam 3 Channel (2.5K Single Front)")
    'site:bestbuy.com Vantrue N4-G Dual Dash Cam 3 Channel'
    """
    name = product_name.strip()

    if cfg.STRIP_PARENS:
        name = _PARENS_RE.sub("", name)

    # Collapse multiple spaces introduced by stripping
    name = _MULTI_SPACE_RE.sub(" ", name).strip()

    # If stripping parentheses consumed everything, fall back to the raw name
    if not name:
        name = product_name.strip()
        if len(name) > cfg.MAX_QUERY_LENGTH:
            name = name[: cfg.MAX_QUERY_LENGTH].rsplit(" ", 1)[0].rstrip(",;")

    # Trim to budget at the last whole-word boundary
    elif len(name) > cfg.MAX_QUERY_LENGTH:
        name = name[: cfg.MAX_QUERY_LENGTH].rsplit(" ", 1)[0].rstrip(",;")

    return f"site:bestbuy.com {name}".strip()
