from __future__ import annotations

import re

from client_pulse.themes import Theme, load_themes, screen, totals


def test_load_themes_from_config():
    themes = load_themes("config/themes.yml")
    assert len(themes) >= 6
    assert all(theme.pattern for theme in themes)


def test_screen_counts_matches_and_keeps_examples():
    themes = [
        Theme("timelines", "Timelines", re.compile(r"timeline|deadline", re.IGNORECASE)),
        Theme("pricing", "Pricing", re.compile(r"budget|pricing", re.IGNORECASE)),
    ]
    rows = [
        {
            "wave": "2026-H1",
            "respondent": "R-1",
            "segment": "Example Retail",
            "c_overall": "The timeline slipped.",
            "c_extra": "Budget was unclear.",
        },
        {
            "wave": "2026-H1",
            "respondent": "R-2",
            "segment": "Sample Health",
            "c_overall": "No issues.",
            "c_extra": "",
        },
    ]
    results = screen(rows, themes)
    assert results[0].counts["2026-H1"] == 1
    assert results[1].counts["2026-H1"] == 1
    assert results[0].examples["2026-H1"] == ["R-1"]
    assert totals(results) == {"timelines": 1, "pricing": 1}


def test_screen_does_not_match_empty_comments():
    themes = [Theme("x", "Anything", re.compile(r".+"))]
    rows = [
        {
            "wave": "2026-H1",
            "respondent": "R-1",
            "segment": "Example Retail",
            "c_overall": "",
            "c_extra": "",
        }
    ]
    assert screen(rows, themes)[0].counts["2026-H1"] == 0
