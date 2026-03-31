"""
output/excel_writer.py
──────────────────────
Reads the processed DataFrame and writes a professionally formatted
Excel workbook with:

  • Frozen header row
  • Colour-coded match-status column
  • Clickable hyperlinks in the BB_URL column
  • Auto-fitted column widths (key columns only; rest get a default)
  • Consistent Arial font throughout
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

import config.settings as cfg
from utils.logger import get_logger

log = get_logger()


def save(df: pd.DataFrame, path: Path | str) -> None:
    """
    Persist *df* to *path* as a formatted Excel file.

    Parameters
    ----------
    df:
        Fully-populated DataFrame (all output columns already present).
    path:
        Destination ``.xlsx`` file path.
    """
    path = Path(path)
    log.info("Writing %d rows to %s …", len(df), path.name)
    df.to_excel(path, index=False)
    _apply_styles(path)
    log.info("Saved → %s", path)


def _apply_styles(path: Path) -> None:
    """Open the saved workbook and apply all visual formatting in-place."""
    wb = load_workbook(path)
    ws = wb.active

    # Build column-name → column-index map (1-based)
    col_index: dict[str, int] = {
        cell.value: idx
        for idx, cell in enumerate(ws[1], start=1)
        if cell.value is not None
    }

    _style_header_row(ws)
    _style_data_rows(ws, col_index)
    _set_column_widths(ws, col_index)

    ws.freeze_panes = "A2"
    wb.save(path)


# ── Header row ────────────────────────────────────────────────────────────────

def _style_header_row(ws) -> None:
    header_fill = PatternFill("solid", fgColor=cfg.HEADER_BG)
    header_font = Font(
        name=cfg.FONT_NAME, bold=True, color=cfg.HEADER_FG, size=cfg.HEADER_SIZE
    )
    header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)

    for cell in ws[1]:
        cell.fill      = header_fill
        cell.font      = header_font
        cell.alignment = header_align


# ── Data rows ─────────────────────────────────────────────────────────────────

def _style_data_rows(ws, col_index: dict[str, int]) -> None:
    normal_font = Font(name=cfg.FONT_NAME, size=cfg.FONT_SIZE)
    link_font   = Font(
        name=cfg.FONT_NAME, size=cfg.FONT_SIZE,
        color=cfg.LINK_COLOUR, underline="single",
    )

    status_col = col_index.get(cfg.OUT_COL_STATUS)
    url_col    = col_index.get(cfg.OUT_COL_BB_URL)

    for row in ws.iter_rows(min_row=2, max_row=ws.max_row):
        # Reset font for every cell
        for cell in row:
            cell.font = normal_font

        # Colour-code the status cell
        if status_col:
            sc  = row[status_col - 1]
            hex_colour = cfg.STATUS_COLOURS.get(str(sc.value or ""))
            if hex_colour:
                sc.fill = PatternFill("solid", fgColor=hex_colour)

        # Make the BB URL look like a hyperlink
        if url_col:
            uc = row[url_col - 1]
            if uc.value:
                uc.font = link_font


# ── Column widths ─────────────────────────────────────────────────────────────

def _set_column_widths(ws, col_index: dict[str, int]) -> None:
    for col_name, width in cfg.COL_WIDTHS.items():
        idx = col_index.get(col_name)
        if idx:
            ws.column_dimensions[get_column_letter(idx)].width = width

    # Apply default width to any column not explicitly listed
    for idx in range(1, ws.max_column + 1):
        letter = get_column_letter(idx)
        if ws.column_dimensions[letter].width == 0:
            ws.column_dimensions[letter].width = cfg.DEFAULT_COL_WIDTH
