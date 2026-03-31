"""
main.py
───────
Entry point for the BestBuy Matcher pipeline.

Run
---
    python main.py

Or with an environment-variable override:
    SERPER_API_KEY=xxx python main.py

Pipeline
--------
1.  Validate configuration (API key present, input file exists)
2.  Load the Newegg product spreadsheet
3.  Detect already-processed rows and skip them (resume support)
4.  For each unprocessed product:
        a. Build a targeted site:bestbuy.com search query
        b. Call the Serper API (with retry / rate-limit handling)
        c. Score the result and assign a MatchStatus
        d. Write result columns back to the DataFrame
5.  Checkpoint to disk every N rows
6.  Save the final formatted Excel workbook
7.  Print a summary table
"""

from __future__ import annotations

import sys
import time
from collections import Counter
from pathlib import Path

import pandas as pd
from tqdm import tqdm

import config.settings as cfg
from core import MatchStatus, SerperClient, build_query, classify
from output import save
from utils.logger import get_logger

log = get_logger()


# ── Validation ────────────────────────────────────────────────────────────────

def _validate() -> None:
    """Raise SystemExit with a clear message if configuration is invalid."""
    errors: list[str] = []

    if not cfg.SERPER_API_KEY:
        errors.append(
            "SERPER_API_KEY is not set.\n"
            "  → Copy .env.example to .env and add your key.\n"
            "  → Get a free key (2 500 searches) at https://serper.dev"
        )

    if not cfg.INPUT_FILE.exists():
        errors.append(
            f"Input file not found: {cfg.INPUT_FILE}\n"
            f"  → Set INPUT_FILE in config/settings.py to the correct path."
        )

    if errors:
        for msg in errors:
            log.error(msg)
        sys.exit(1)


# ── Data loading / resuming ───────────────────────────────────────────────────

def _load_dataframe() -> pd.DataFrame:
    """
    Load the DataFrame to process.

    If a partial output file already exists (from a previous interrupted run),
    load that instead so we can resume without re-querying completed rows.
    """
    if cfg.OUTPUT_FILE.exists():
        df = pd.read_excel(cfg.OUTPUT_FILE, dtype=str).fillna("")
        already_done = (df[cfg.OUT_COL_STATUS] != "").sum()
        if already_done:
            log.info(
                "Resuming — found %d already-processed rows in %s",
                already_done, cfg.OUTPUT_FILE.name,
            )
            return df

    df = pd.read_excel(cfg.INPUT_FILE, dtype=str).fillna("")

    # Ensure all output columns exist
    for col in (
        cfg.OUT_COL_BB_NAME,
        cfg.OUT_COL_BB_URL,
        cfg.OUT_COL_BB_SNIPPET,
        cfg.OUT_COL_STATUS,
        cfg.OUT_COL_QUERY,
    ):
        if col not in df.columns:
            df[col] = ""

    return df


# ── Progress bar description ──────────────────────────────────────────────────

def _bar_desc(status: MatchStatus) -> str:
    icons = {
        MatchStatus.MATCHED:        "✅",
        MatchStatus.CLOSEST:        "🟡",
        MatchStatus.LOW_CONFIDENCE: "🟠",
        MatchStatus.NOT_FOUND:      "❌",
        MatchStatus.ERROR:          "🔴",
    }
    return icons.get(status, "")


# ── Main pipeline ─────────────────────────────────────────────────────────────

def run() -> None:
    log.info("══════════════════════════════════════════")
    log.info("  BestBuy Matcher — starting")
    log.info("  Input  : %s", cfg.INPUT_FILE)
    log.info("  Output : %s", cfg.OUTPUT_FILE)
    log.info("══════════════════════════════════════════")

    _validate()

    df      = _load_dataframe()
    total   = len(df)
    counts: Counter[str] = Counter()

    log.info("Loaded %d products.", total)

    with SerperClient() as client:
        # tqdm gives a live progress bar in the terminal
        pbar = tqdm(
            df.iterrows(),
            total=total,
            unit="product",
            desc="Matching",
            ncols=100,
            bar_format="{l_bar}{bar}| {n_fmt}/{total_fmt} [{elapsed}<{remaining}]",
        )

        for idx, row in pbar:

            # ── Skip already-processed rows ──────────────────────────────────
            if row[cfg.OUT_COL_STATUS]:
                counts[row[cfg.OUT_COL_STATUS]] += 1
                continue

            product_name: str = str(row[cfg.PRODUCT_NAME_COL])

            # ── Build query ──────────────────────────────────────────────────
            query = build_query(product_name)
            log.debug("[%d/%d] Query: %s", idx + 1, total, query)

            # ── Search ───────────────────────────────────────────────────────
            try:
                search_result = client.search(query)
                match_result  = classify(product_name, search_result)
            except Exception as exc:           # pragma: no cover — safety net
                log.exception("Unexpected error on row %d: %s", idx, exc)
                match_result_status = MatchStatus.ERROR
                df.at[idx, cfg.OUT_COL_STATUS]     = MatchStatus.ERROR.value
                df.at[idx, cfg.OUT_COL_QUERY]      = query
                counts[MatchStatus.ERROR.value] += 1
                pbar.set_postfix_str(f"{_bar_desc(MatchStatus.ERROR)} ERROR")
                time.sleep(cfg.DELAY_BETWEEN_REQUESTS)
                continue

            # ── Write results back to DataFrame ──────────────────────────────
            df.at[idx, cfg.OUT_COL_BB_NAME]    = match_result.bb_title
            df.at[idx, cfg.OUT_COL_BB_URL]     = match_result.bb_url
            df.at[idx, cfg.OUT_COL_BB_SNIPPET] = match_result.bb_snippet
            df.at[idx, cfg.OUT_COL_STATUS]     = match_result.status.value
            df.at[idx, cfg.OUT_COL_QUERY]      = match_result.query

            counts[match_result.status.value] += 1
            pbar.set_postfix_str(
                f"{_bar_desc(match_result.status)}  {match_result.status.value}"
            )
            log.debug(
                "[%d/%d] %s → %s",
                idx + 1, total, product_name[:50], match_result.status.value,
            )

            # ── Checkpoint ───────────────────────────────────────────────────
            if (idx + 1) % cfg.CHECKPOINT_EVERY == 0:
                df.to_excel(cfg.OUTPUT_FILE, index=False)
                log.info("Checkpoint saved (%d/%d rows done)", idx + 1, total)

            time.sleep(cfg.DELAY_BETWEEN_REQUESTS)

    # ── Final save with full formatting ──────────────────────────────────────
    save(df, cfg.OUTPUT_FILE)

    # ── Summary ───────────────────────────────────────────────────────────────
    found = counts.get(MatchStatus.MATCHED.value, 0) \
          + counts.get(MatchStatus.CLOSEST.value, 0) \
          + counts.get(MatchStatus.LOW_CONFIDENCE.value, 0)

    log.info("")
    log.info("══════════════════════════════════════════")
    log.info("  RESULTS SUMMARY")
    log.info("══════════════════════════════════════════")
    log.info("  Total products          : %d", total)
    log.info("  ✅ Matched              : %d", counts.get(MatchStatus.MATCHED.value, 0))
    log.info("  🟡 Closest Match        : %d", counts.get(MatchStatus.CLOSEST.value, 0))
    log.info("  🟠 Low Confidence       : %d", counts.get(MatchStatus.LOW_CONFIDENCE.value, 0))
    log.info("  ❌ Not Found on BB      : %d", counts.get(MatchStatus.NOT_FOUND.value, 0))
    log.info("  🔴 Errors               : %d", counts.get(MatchStatus.ERROR.value, 0))
    log.info("  ─────────────────────────────────────")
    log.info("  Found (any confidence)  : %d  (%.1f%%)", found, found / total * 100)
    log.info("══════════════════════════════════════════")
    log.info("  Output saved to: %s", cfg.OUTPUT_FILE)
    log.info("══════════════════════════════════════════")


if __name__ == "__main__":
    run()
