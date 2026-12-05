"""Command-line interface for the feedback pipeline."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .dashboard import build_dashboard
from .metrics import summarize
from .normalize import load_responses
from .pii import scan_tree
from .themes import load_themes, screen, totals


def _load(args: argparse.Namespace):
    rows = load_responses(args.data)
    themes = load_themes(args.themes) if Path(args.themes).exists() else []
    return rows, themes


def _report(args: argparse.Namespace) -> int:
    rows, themes = _load(args)
    if not rows:
        print("No usable rows found.", file=sys.stderr)
        return 2
    screens = screen(rows, themes)
    output = build_dashboard(
        rows,
        screens,
        title=args.title,
        at_risk_threshold=args.threshold,
    )
    destination = Path(args.out)
    destination.parent.mkdir(parents=True, exist_ok=True)
    destination.write_text(output, encoding="utf-8")

    summary_path = destination.with_suffix(".json")
    summary_path.write_text(
        json.dumps(
            [item.as_dict() for item in summarize(rows)],
            indent=2,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    print(f"Dashboard: {destination}")
    print(f"Summary:   {summary_path}")
    return 0


def _screen(args: argparse.Namespace) -> int:
    rows, themes = _load(args)
    if not themes:
        print("No themes configured.", file=sys.stderr)
        return 2
    results = screen(rows, themes)
    waves = sorted({str(row["wave"]) for row in rows})
    header = f"{'Theme':36}" + "".join(f"{wave:>10}" for wave in waves) + f"{'Total':>8}"
    print(header)
    print("-" * len(header))
    for item in results:
        cells = "".join(
            f"{item.counts.get(wave, 0) or '-':>10}" for wave in waves
        )
        print(f"{item.theme.label[:35]:36}{cells}{sum(item.counts.values()):>8}")
    print("\nScreening only: confirm themes against scales and direct quotes.")
    return 0


def _check_pii(args: argparse.Namespace) -> int:
    names = []
    if args.names:
        names = [
            line.strip()
            for line in Path(args.names).read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")
        ]
    findings = scan_tree(args.path, names=names)
    if not findings:
        print(f"No PII patterns found in {args.path}")
        return 0
    for finding in findings:
        print(finding)
    print(f"\n{len(findings)} finding(s). Review each one before publishing.")
    return 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="client-pulse",
        description="Privacy-first customer feedback analytics.",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    report = subparsers.add_parser("report", help="Build a static HTML dashboard")
    report.add_argument("--data", default="data/sample/responses.csv")
    report.add_argument("--themes", default="config/themes.yml")
    report.add_argument("--out", default="reports/dashboard.html")
    report.add_argument("--title", default="Client Pulse")
    report.add_argument("--threshold", type=float, default=6.0)
    report.set_defaults(func=_report)

    screen_parser = subparsers.add_parser(
        "screen", help="Print theme counts by wave"
    )
    screen_parser.add_argument("--data", default="data/sample/responses.csv")
    screen_parser.add_argument("--themes", default="config/themes.yml")
    screen_parser.set_defaults(func=_screen)

    pii = subparsers.add_parser("check-pii", help="Scan text files for PII patterns")
    pii.add_argument("path", nargs="?", default=".")
    pii.add_argument("--names", help="Optional newline-separated name dictionary")
    pii.set_defaults(func=_check_pii)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
