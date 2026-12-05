from __future__ import annotations

from client_pulse.metrics import (
    at_risk_respondents,
    delta,
    mean,
    nps,
    summarize,
)


def test_nps_boundaries():
    assert nps([10, 9, 8, 7, 6, 0]) == 0
    assert nps([10, 9, 8]) == 67
    assert nps([6, 5, 4]) == -100
    assert nps([]) is None


def test_mean_ignores_missing_values():
    assert mean([8, None, 6]) == 7
    assert mean([None]) is None


def test_delta_requires_both_values():
    assert delta(8.0, 6.0) == 2.0
    assert delta(8.0, None) is None


def test_summarize_sample_data():
    from client_pulse.normalize import load_responses

    rows = load_responses("data/sample/responses.csv")
    summaries = summarize(rows)
    assert [item.wave for item in summaries] == ["2025-H1", "2025-H2", "2026-H1"]
    assert summaries[-1].respondents == 6
    assert summaries[-1].nps is not None
    assert summaries[-1].at_risk == 2


def test_at_risk_uses_latest_wave_by_default():
    from client_pulse.normalize import load_responses

    rows = load_responses("data/sample/responses.csv")
    risky = at_risk_respondents(rows)
    assert {row["respondent"] for row in risky} == {"R-202", "R-206"}
    assert all(row["wave"] == "2026-H1" for row in risky)
