"""Normalize survey exports into a predictable, analysis-friendly shape.

Survey tools export scores as text, use localized decimal separators, and leave
non-numeric answers such as "not sure" in numeric columns. This module turns
those exports into one long-format list of dictionaries and never guesses a
score: unparseable or out-of-range values become ``None``.
"""

from __future__ import annotations

import csv
import re
from pathlib import Path
from typing import Any, Optional

SCORE_COLUMNS = (
    "overall",
    "recommend",
    "management",
    "strategy",
    "creative",
    "design",
)

COMMENT_COLUMNS = (
    "c_overall",
    "c_management",
    "c_strategy",
    "c_creative",
    "c_design",
    "c_recommend",
    "c_extra",
)

EMPTY_VALUES = {"", "-", "n/a", "na", "none", "null", "nan"}


def parse_score(value: Any) -> Optional[float]:
    """Return a 0-10 score or ``None`` for blanks and non-numeric answers."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        number = float(value)
        return number if 0 <= number <= 10 else None
    text = str(value).strip().replace(",", ".")
    if text.lower() in EMPTY_VALUES:
        return None
    if not re.fullmatch(r"\d+(?:\.\d+)?", text):
        return None
    number = float(text)
    return number if 0 <= number <= 10 else None


def clean_text(value: Any) -> str:
    """Collapse source line breaks while preserving the words."""
    if value is None:
        return ""
    return re.sub(r"\s+", " ", str(value)).strip()


def normalize_row(row: dict[str, Any]) -> Optional[dict[str, Any]]:
    """Normalize one CSV row. Rows without a wave or any score are dropped."""
    wave = clean_text(row.get("wave"))
    if not wave:
        return None

    normalized: dict[str, Any] = {
        "wave": wave,
        "respondent": clean_text(row.get("respondent")) or "anonymous",
        "segment": clean_text(row.get("segment")) or "unspecified",
    }
    for column in SCORE_COLUMNS:
        normalized[column] = parse_score(row.get(column))
    if all(normalized[column] is None for column in SCORE_COLUMNS):
        return None
    for column in COMMENT_COLUMNS:
        normalized[column] = clean_text(row.get(column))
    return normalized


def load_responses(path: str | Path) -> list[dict[str, Any]]:
    """Load a CSV export and return only rows that contain usable scores."""
    rows: list[dict[str, Any]] = []
    with Path(path).open("r", encoding="utf-8-sig", newline="") as handle:
        for raw in csv.DictReader(handle):
            normalized = normalize_row(raw)
            if normalized is not None:
                rows.append(normalized)
    return rows


def latest_wave(rows: list[dict[str, Any]]) -> Optional[str]:
    waves = sorted({row["wave"] for row in rows})
    return waves[-1] if waves else None
