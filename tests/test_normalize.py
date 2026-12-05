from __future__ import annotations

from client_pulse.normalize import load_responses, normalize_row, parse_score


def test_parse_score_accepts_numbers_and_commas():
    assert parse_score("8") == 8
    assert parse_score("7,5") == 7.5
    assert parse_score(10) == 10


def test_parse_score_rejects_junk_and_out_of_range():
    assert parse_score("not sure") is None
    assert parse_score("") is None
    assert parse_score("11") is None
    assert parse_score("-1") is None


def test_normalize_row_drops_rows_without_scores():
    assert normalize_row({"wave": "2026-H1", "overall": "n/a"}) is None
    assert normalize_row({"respondent": "R-1", "overall": "8"}) is None


def test_normalize_row_cleans_text_and_keeps_scores():
    row = normalize_row(
        {
            "wave": " 2026-H1 ",
            "respondent": "R-001",
            "segment": "Example Retail",
            "overall": "8",
            "c_extra": "  line one\nline two  ",
        }
    )
    assert row["wave"] == "2026-H1"
    assert row["overall"] == 8.0
    assert row["c_extra"] == "line one line two"
    assert row["recommend"] is None


def test_load_sample_export():
    rows = load_responses("data/sample/responses.csv")
    assert len(rows) == 16
    assert {row["wave"] for row in rows} == {"2025-H1", "2025-H2", "2026-H1"}
