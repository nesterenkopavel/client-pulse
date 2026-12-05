from __future__ import annotations

from client_pulse.pii import scan_text, scan_tree


def test_scan_finds_email_phone_and_handle():
    email = "alex" + "@" + "example.com"
    text = f"Contact: {email}, +1 555 010 2233, @example_handle"
    kinds = {finding.kind for finding in scan_text(text)}
    assert kinds == {"email", "phone", "handle"}


def test_scan_does_not_flag_dates_or_scores():
    text = "Wave 2026-H1: overall 8, date 2026-02-11."
    assert scan_text(text) == []


def test_scan_names_is_optional_and_whole_word():
    findings = scan_text("The Acme team met the Acmeville group.", names=["Acme"])
    assert len(findings) == 1
    assert findings[0].kind == "name"


def test_scan_tree_skips_clean_files(tmp_path):
    (tmp_path / "notes.md").write_text("No personal data here.\n", encoding="utf-8")
    assert scan_tree(tmp_path) == []


def test_scan_tree_finds_email(tmp_path):
    email = "alex" + "@" + "example.com"
    (tmp_path / "notes.md").write_text(f"Write to {email}\n", encoding="utf-8")
    findings = scan_tree(tmp_path)
    assert len(findings) == 1
    assert findings[0].kind == "email"
