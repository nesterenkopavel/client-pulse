"""Build a single-file static dashboard from normalized survey rows.

The output has no external assets, no tracking, and no JavaScript beyond a tiny
print helper. It is designed to be opened from disk or attached to an internal
report without a server.
"""

from __future__ import annotations

import html
from typing import Optional

from .metrics import SCALES, WaveSummary, at_risk_respondents, delta, summarize
from .normalize import COMMENT_COLUMNS
from .themes import ThemeScreen

INK = "#111111"
MUTED = "#6b6b6b"
LINE = "#dddddd"
ACCENT = "#4f46e5"


def _escape(value: object) -> str:
    return html.escape(str(value or ""))


def _format(value: Optional[float], digits: int = 1) -> str:
    if value is None:
        return "-"
    return f"{value:.{digits}f}"


def _chart(summaries: list[WaveSummary]) -> str:
    points = [item for item in summaries if item.nps is not None]
    if len(points) < 2:
        return '<p class="muted">At least two waves with scores are needed for a trend.</p>'

    width, height = 860, 250
    left, right, top, bottom = 48, 20, 24, 44
    plot_width = width - left - right
    plot_height = height - top - bottom
    low, high = -60.0, 100.0
    step = plot_width / (len(points) - 1)

    def y(value: float) -> float:
        return top + plot_height - (value - low) / (high - low) * plot_height

    def x(index: int) -> float:
        return left + step * index

    zero = y(0)
    polyline = " ".join(
        f"{x(index):.1f},{y(item.nps):.1f}" for index, item in enumerate(points)
    )
    area = f"{left},{zero:.1f} {polyline} {left + plot_width:.1f},{zero:.1f}"

    parts = [
        f'<svg viewBox="0 0 {width} {height}" role="img" aria-label="NPS trend">',
        f'<line x1="{left}" y1="{zero:.1f}" x2="{left + plot_width}" '
        f'y2="{zero:.1f}" stroke="{INK}" stroke-width="1"/>',
        f'<polygon points="{area}" fill="{ACCENT}" opacity="0.08"/>',
        f'<polyline points="{polyline}" fill="none" stroke="{ACCENT}" stroke-width="3"/>',
    ]
    for index, item in enumerate(points):
        parts.append(
            f'<circle cx="{x(index):.1f}" cy="{y(item.nps):.1f}" r="4" fill="{ACCENT}"/>'
        )
        parts.append(
            f'<text x="{x(index):.1f}" y="{height - 16}" font-size="12" '
            f'text-anchor="middle" fill="{MUTED}">{_escape(item.wave)}</text>'
        )
        parts.append(
            f'<text x="{x(index):.1f}" y="{y(item.nps) - 12:.1f}" font-size="12" '
            f'text-anchor="middle" fill="{INK}">{item.nps}</text>'
        )
    parts.append(
        f'<text x="{left - 10}" y="{zero + 4:.1f}" font-size="11" '
        f'text-anchor="end" fill="{MUTED}">0</text>'
    )
    parts.append("</svg>")
    return "".join(parts)


def _scale_rows(summaries: list[WaveSummary]) -> str:
    latest = summaries[-1]
    previous = summaries[-2] if len(summaries) > 1 else None
    rows = []
    for key, label in SCALES.items():
        current_value = latest.scales.get(key)
        previous_value = previous.scales.get(key) if previous else None
        change = delta(current_value, previous_value)
        change_text = "-" if change is None else f"{change:+.2f}"
        rows.append(
            "<tr>"
            f"<th>{_escape(label)}</th>"
            f"<td>{_format(current_value, 2)}</td>"
            f"<td>{change_text}</td>"
            "</tr>"
        )
    return "".join(rows)


def _theme_table(screens: list[ThemeScreen], waves: list[str]) -> str:
    if not screens:
        return '<p class="muted">No theme file configured.</p>'
    header = "".join(f"<th>{_escape(wave)}</th>" for wave in waves)
    rows = []
    for item in screens:
        cells = "".join(
            f"<td>{item.counts.get(wave, 0) or '-'}</td>" for wave in waves
        )
        total = sum(item.counts.values())
        rows.append(
            f"<tr><th>{_escape(item.theme.label)}</th>{cells}<td>{total}</td></tr>"
        )
    return (
        "<table><thead><tr><th>Theme</th>"
        f"{header}<th>Total</th></tr></thead><tbody>"
        + "".join(rows)
        + "</tbody></table>"
    )


def _risk_table(rows: list[dict[str, object]], threshold: float) -> str:
    risky = at_risk_respondents(rows, threshold=threshold)
    if not risky:
        return '<p class="muted">No respondents at or below the threshold in the latest wave.</p>'
    items = []
    for row in risky:
        comment = " ".join(
            str(row.get(column, ""))
            for column in COMMENT_COLUMNS
            if str(row.get(column, "")).strip()
        )
        items.append(
            "<tr>"
            f"<td>{_escape(row.get('respondent'))}</td>"
            f"<td>{_escape(row.get('segment'))}</td>"
            f"<td>{_format(float(row['overall']))}</td>"
            f"<td>{_escape(comment[:220])}</td>"
            "</tr>"
        )
    return (
        "<table><thead><tr><th>Respondent</th><th>Segment</th>"
        "<th>Overall</th><th>Comment</th></tr></thead><tbody>"
        + "".join(items)
        + "</tbody></table>"
    )


def _interviews(rows: list[dict[str, object]]) -> str:
    items = []
    for row in rows:
        comments = [
            str(row.get(column, ""))
            for column in COMMENT_COLUMNS
            if str(row.get(column, "")).strip()
        ]
        if not comments:
            continue
        items.append(
            "<article class=\"interview\">"
            f"<h3>{_escape(row.get('respondent'))} "
            f"<span class=\"muted\">{_escape(row.get('wave'))} / "
            f"{_escape(row.get('segment'))}</span></h3>"
            f"<p>{_escape(' '.join(comments))}</p>"
            "</article>"
        )
    return "".join(items) or '<p class="muted">No comments in this export.</p>'


def build_dashboard(
    rows: list[dict[str, object]],
    screens: list[ThemeScreen],
    *,
    title: str = "Client Pulse",
    at_risk_threshold: float = 6,
) -> str:
    summaries = summarize(rows)
    if not summaries:
        raise ValueError("No usable rows to build a dashboard")
    latest = summaries[-1]
    previous = summaries[-2] if len(summaries) > 1 else None
    waves = [item.wave for item in summaries]

    nps_change = delta(
        float(latest.nps) if latest.nps is not None else None,
        float(previous.nps) if previous and previous.nps is not None else None,
    )
    change_text = "-" if nps_change is None else f"{nps_change:+.0f} vs previous wave"

    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{_escape(title)}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #f6f6f4; color: {INK};
         font: 15px/1.55 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }}
  main {{ max-width: 1100px; margin: 0 auto; padding: 48px 24px 96px; }}
  h1 {{ font-size: 34px; letter-spacing: -0.02em; margin: 0 0 8px; }}
  h2 {{ font-size: 20px; margin: 40px 0 14px; }}
  .muted {{ color: {MUTED}; font-weight: 400; }}
  .kpis {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-top: 28px; }}
  .card {{ background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: 18px; }}
  .card .value {{ font-size: 32px; font-weight: 650; letter-spacing: -0.02em; }}
  .card .label {{ color: {MUTED}; font-size: 12px; text-transform: uppercase; letter-spacing: 0.06em; }}
  .panel {{ background: #fff; border: 1px solid {LINE}; border-radius: 10px; padding: 18px; margin-top: 12px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 14px; }}
  th, td {{ text-align: left; padding: 8px 10px; border-bottom: 1px solid #eeeeee; vertical-align: top; }}
  thead th {{ color: {MUTED}; font-size: 12px; text-transform: uppercase; letter-spacing: 0.05em; }}
  tbody th {{ font-weight: 550; }}
  .interview {{ border-top: 1px solid {LINE}; padding: 14px 0; }}
  .interview h3 {{ font-size: 15px; margin: 0 0 4px; }}
  .interview p {{ margin: 0; }}
  svg {{ width: 100%; height: auto; }}
  @media (max-width: 760px) {{ .kpis {{ grid-template-columns: 1fr 1fr; }} }}
  @media print {{ body {{ background: #fff; }} .panel, .card {{ break-inside: avoid; }} }}
</style>
</head>
<body>
<main>
  <h1>{_escape(title)}</h1>
  <p class="muted">Latest wave: {_escape(latest.wave)}. Generated from a normalized CSV export.</p>

  <section class="kpis">
    <div class="card"><div class="label">NPS</div><div class="value">{latest.nps if latest.nps is not None else "-"}</div><div class="muted">{change_text}</div></div>
    <div class="card"><div class="label">Respondents</div><div class="value">{latest.respondents}</div><div class="muted">latest wave</div></div>
    <div class="card"><div class="label">Overall</div><div class="value">{_format(latest.overall)}</div><div class="muted">mean, 0-10</div></div>
    <div class="card"><div class="label">At risk</div><div class="value">{latest.at_risk}</div><div class="muted">score at or below {_format(at_risk_threshold)}</div></div>
  </section>

  <h2>NPS trend</h2>
  <div class="panel">{_chart(summaries)}</div>

  <h2>Scales</h2>
  <div class="panel"><table><thead><tr><th>Scale</th><th>{_escape(latest.wave)}</th><th>Change</th></tr></thead>
  <tbody>{_scale_rows(summaries)}</tbody></table></div>

  <h2>Theme screening</h2>
  <div class="panel">{_theme_table(screens, waves)}</div>
  <p class="muted">Screening only: counts show where to read, not how severe a theme is.</p>

  <h2>Respondents at risk</h2>
  <div class="panel">{_risk_table(rows, at_risk_threshold)}</div>

  <h2>Interview comments</h2>
  <div class="panel">{_interviews(rows)}</div>
</main>
</body>
</html>
"""
