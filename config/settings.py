"""
config/settings.py
──────────────────
Single source of truth for all configurable parameters.
Edit this file to change behaviour without touching business logic.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

#from dotenv import load_dotenv

#load_dotenv()

# ── Paths ─────────────────────────────────────────────────────────────────────
ROOT_DIR    = Path(__file__).resolve().parent.parent
INPUT_FILE  = ROOT_DIR / "Neweggs Products with AI review summary.xlsx"
OUTPUT_FILE = ROOT_DIR / "BB_bestbuy_matched.xlsx"
LOG_FILE    = ROOT_DIR / "matcher.log"


# ── Excel columns ─────────────────────────────────────────────────────────────
PRODUCT_NAME_COL = "product_name"   # column that holds the Newegg product name
NEWEGG_URL_COL   = "url"            # column that holds the Newegg product URL

# New columns written to the output
OUT_COL_BB_NAME    = "BB_Product_Name"
OUT_COL_BB_URL     = "BB_URL"
OUT_COL_BB_SNIPPET = "BB_Snippet"
OUT_COL_STATUS     = "BB_Match_Status"
OUT_COL_QUERY      = "BB_Search_Query"   # useful for debugging / review


# ── Serper API ─────────────────────────────────────────────────────────────────
SERPER_API_KEY    = "a002b1f43430ced6e1f0f5ea6667cc207023513b"
SERPER_ENDPOINT   = "https://google.serper.dev/search"
SERPER_NUM_RESULTS = 3      # top-N results to fetch per query (1–10)
SERPER_COUNTRY    = "us"    # gl parameter — ISO 3166-1 alpha-2 country code
SERPER_LANGUAGE   = "en"    # hl parameter — BCP-47 language code


# ── Query building ────────────────────────────────────────────────────────────
MAX_QUERY_LENGTH  = 80      # max chars of product name to include in query
STRIP_PARENS      = True    # remove text inside parentheses (noisy spec text)


# ── HTTP / retry ──────────────────────────────────────────────────────────────
REQUEST_TIMEOUT   = 10      # seconds before a single request times out
MAX_RETRIES       = 3       # attempts before marking a row as ERROR
RETRY_BACKOFF     = [1, 3, 5]   # seconds to wait before each retry attempt
RATE_LIMIT_WAIT   = 10      # extra wait when HTTP 429 is received


# ── Throughput ────────────────────────────────────────────────────────────────
DELAY_BETWEEN_REQUESTS = 0.35   # seconds between successful API calls


# ── Progress checkpointing ────────────────────────────────────────────────────
CHECKPOINT_EVERY = 50       # save output to disk every N rows


# ── Match scoring ─────────────────────────────────────────────────────────────
# Word-overlap thresholds between product_name and BB title.
# Adjust these if you find too many false positives / negatives.
MATCH_THRESHOLD_HIGH = 0.50   # >= this → "Matched"
MATCH_THRESHOLD_MED  = 0.25   # >= this → "Closest Match"
                               # <  this → "Low Confidence" (URL found but weak)
                               # no URL  → "Not Found"

# Words ignored when comparing product names to BB titles
STOPWORDS: frozenset[str] = frozenset({
    "the", "a", "an", "and", "or", "for", "with",
    "in", "on", "at", "to", "of", "by", "from",
})


# ── Excel styling ─────────────────────────────────────────────────────────────
@dataclass
class ColumnStyle:
    width: int

# Explicit widths for key columns (others get DEFAULT_COL_WIDTH)
COL_WIDTHS: dict[str, int] = {
    "id":               6,
    PRODUCT_NAME_COL:  55,
    NEWEGG_URL_COL:    50,
    OUT_COL_BB_NAME:   50,
    OUT_COL_BB_URL:    75,
    OUT_COL_BB_SNIPPET:55,
    OUT_COL_STATUS:    22,
    OUT_COL_QUERY:     50,
}
DEFAULT_COL_WIDTH = 16

# Hex fill colours per status value
STATUS_COLOURS: dict[str, str] = {
    "Matched":              "C6EFCE",   # green
    "Closest Match":        "FFEB9C",   # yellow
    "Low Confidence Match": "FFDCA0",   # orange
    "Not Found":            "FFC7CE",   # red
    "ERROR":                "D9D9D9",   # grey
}

HEADER_BG    = "1F4E79"   # dark blue
HEADER_FG    = "FFFFFF"   # white
LINK_COLOUR  = "0563C1"   # standard Excel hyperlink blue
FONT_NAME    = "Arial"
FONT_SIZE    = 10
HEADER_SIZE  = 11
