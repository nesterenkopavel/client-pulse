from __future__ import annotations

from client_pulse.dashboard import build_dashboard
from client_pulse.normalize import load_responses
from client_pulse.themes import load_themes, screen


def test_dashboard_contains_core_sections():
    rows = load_responses("data/sample/responses.csv")
    screens = screen(rows, load_themes("config/themes.yml"))
    page = build_dashboard(rows, screens, title="Example Feedback Review")
    assert page.startswith("<!doctype html>")
    assert "Example Feedback Review" in page
    assert "NPS trend" in page
    assert "Theme screening" in page
    assert "R-202" in page


def test_dashboard_escapes_comment_markup():
    rows = load_responses("data/sample/responses.csv")
    rows[0]["c_extra"] = "<script>alert('x')</script>"
    page = build_dashboard(rows, [], title="Safe")
    assert "<script>alert" not in page
    assert "&lt;script&gt;" in page
