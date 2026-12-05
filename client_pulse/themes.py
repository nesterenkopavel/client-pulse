"""Keyword-based theme screening across interview comments.

This is a discovery aid, not a measurement instrument. A regex can match praise
("the timeline was respected") in a theme about missed deadlines, and it can
miss a theme described in unexpected words. Use counts to decide where to read,
then confirm the theme against scale dynamics and direct quotes.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .normalize import COMMENT_COLUMNS


@dataclass(frozen=True)
class Theme:
    identifier: str
    label: str
    pattern: re.Pattern[str]


@dataclass
class ThemeScreen:
    theme: Theme
    counts: dict[str, int] = field(default_factory=dict)
    examples: dict[str, list[str]] = field(default_factory=dict)


def load_themes(path: str | Path) -> list[Theme]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    entries = raw.get("themes", [])
    themes: list[Theme] = []
    for entry in entries:
        themes.append(
            Theme(
                identifier=str(entry["id"]),
                label=str(entry.get("label", entry["id"])),
                pattern=re.compile(str(entry["pattern"]), re.IGNORECASE),
            )
        )
    return themes


def screen(rows: list[dict[str, object]], themes: list[Theme]) -> list[ThemeScreen]:
    waves = sorted({str(row["wave"]) for row in rows})
    screens = [
        ThemeScreen(theme=theme, counts={wave: 0 for wave in waves}, examples={})
        for theme in themes
    ]
    for row in rows:
        text = " ".join(str(row.get(column, "")) for column in COMMENT_COLUMNS)
        if not text.strip():
            continue
        wave = str(row["wave"])
        respondent = str(row.get("respondent", "anonymous"))
        for result in screens:
            if result.theme.pattern.search(text):
                result.counts[wave] = result.counts.get(wave, 0) + 1
                examples = result.examples.setdefault(wave, [])
                if respondent not in examples:
                    examples.append(respondent)
    return screens


def totals(screens: list[ThemeScreen]) -> dict[str, int]:
    return {
        screen.theme.identifier: sum(screen.counts.values()) for screen in screens
    }
