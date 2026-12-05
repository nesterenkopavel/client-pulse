# client-pulse

A privacy-first pipeline that turns a raw customer-feedback export into a
readable wave report: NPS, scale dynamics, theme screening, at-risk accounts,
and a single-file dashboard.

It is built for small research and client-service teams that run relationship
surveys on a regular cadence and need the analysis to be reproducible. There is
no SaaS dependency, no tracking script, and no automatic upload. The input is a
CSV export; the output is a static HTML file and a JSON summary.

## Why this exists

Feedback programs usually fail in the handoff between collection and action:

* each wave is analyzed differently, so the trend is not comparable;
* free-text comments are either ignored or read selectively;
* client names and personal data leak into files that get shared;
* the dashboard is a black box that nobody can regenerate.

`client-pulse` makes the analysis explicit and repeatable. The normalization
rules are visible, the theme registry is a versioned config file, and the PII
guard runs over the output before it leaves a private folder.

## Pipeline

```text
 survey export (CSV)
          │
          ▼
 ┌──────────────────┐     ┌──────────────────┐
 │ normalize.py     │────▶│ metrics.py       │──▶ NPS / means / at-risk
 │ scores, comments │     │ wave summaries   │
 └────────┬─────────┘     └────────┬─────────┘
          │                        │
          │                        ▼
          │               ┌──────────────────┐
          │               │ dashboard.py     │──▶ dashboard.html
          │               │ inline SVG + CSS │──▶ summary.json
          │               └──────────────────┘
          │
          ├──────▶ themes.py ──▶ counts by wave (screening aid)
          │
          └──────▶ pii.py ─────▶ publish gate (emails, phones, handles, names)
```

## Quick start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

client-pulse report \
  --data data/sample/responses.csv \
  --themes config/themes.yml \
  --out reports/dashboard.html

client-pulse screen \
  --data data/sample/responses.csv \
  --themes config/themes.yml

client-pulse check-pii .
pytest -q
```

Open `reports/dashboard.html` in a browser. It has no external assets and works
from disk.

## Input contract

The loader accepts a CSV with one row per respondent per wave.

| Column | Required | Meaning |
| --- | --- | --- |
| `wave` | yes | Reporting period, for example `2026-H1`. Sorted as text. |
| `respondent` | no | Opaque identifier. Defaults to `anonymous`. |
| `segment` | no | Client, industry, or account group. Defaults to `unspecified`. |
| `overall` | one score required | Overall satisfaction, 0-10. |
| `recommend` | no | Likelihood to recommend, 0-10. |
| `management` | no | Account management, 0-10. |
| `strategy` | no | Strategy, 0-10. |
| `creative` | no | Creative, 0-10. |
| `design` | no | Design and craft, 0-10. |
| `c_overall` ... `c_extra` | no | Free-text comments. |

Scores are parsed defensively:

* `"8"` and `"7,5"` are accepted;
* blanks, `n/a`, `none`, and out-of-range values become missing;
* a row with no wave or no usable score is dropped.

This matters because survey exports often contain answers such as "not sure"
in numeric columns, and silently treating them as zero destroys the trend.

## Metrics

| Metric | Definition |
| --- | --- |
| NPS | Promoters (9-10) minus detractors (0-6), as a percentage of valid answers. |
| Mean | Arithmetic mean of valid answers, rounded to two decimals. |
| At risk | Respondents in the latest wave with `overall <= threshold` (default 6). |
| Delta | Current wave minus previous wave; not shown when either side is missing. |

NPS is only computed when at least one valid score exists. The dashboard shows
`-` instead of inventing a value.

Small samples are noisy. The report deliberately avoids significance claims and
keeps the raw comments next to the numbers so a human can interpret the signal.

## Theme screening

`config/themes.yml` contains a versioned list of themes and regular expressions.
Screening answers one question: **where should we read first?** It does not
classify sentiment and it cannot prove that a theme is severe. A phrase such as
"the timeline was respected" can match a timeline theme, and a real complaint
can use words that no pattern contains.

Use the counts as a reading queue, then confirm each theme against the scale
trend and the direct quotes. Add a theme by appending an entry:

```yaml
themes:
  - id: handover
    label: Handover quality
    pattern: "handover|transition|new team|documentation"
```

## PII guard

`client-pulse check-pii` scans text files for email addresses, phone-like
sequences, social handles, and an optional name dictionary.

```bash
# Scan the repository before publishing a report.
client-pulse check-pii .

# Add a private name list that is not committed.
client-pulse check-pii . --names ../private/names.txt

# Use it as a CI gate.
client-pulse check-pii . || exit 1
```

The scanner is intentionally conservative. It reports a finding and lets a
human decide; it never edits or redacts files. The sample dataset is fully
fictional.

## Dashboard

The generated page includes:

* four headline cards: latest NPS, respondent count, mean overall score, at-risk
  count;
* a zero-baseline SVG trend chart;
* a scale table with change versus the previous wave;
* theme counts by wave;
* at-risk respondents and their comments;
* every interview comment, escaped before rendering.

No JavaScript framework, web font, or remote image is used. The page prints
cleanly and can be attached to an internal review.

## Project layout

```text
client_pulse/
  normalize.py   CSV loading and defensive score parsing
  metrics.py     NPS, means, wave summaries, at-risk logic
  themes.py      versioned regex screening
  pii.py         publication guard
  dashboard.py   static HTML report
  cli.py         report / screen / check-pii commands
config/themes.yml
data/sample/     fictional sample export
tests/
```

## Design decisions

* **CSV, not a database.** The input is an export that a researcher already has.
  Keeping the pipeline file-based makes it easy to audit and rerun.
* **Missing is not zero.** All metrics ignore missing answers and report `-`
  when no valid values exist.
* **Themes are configuration.** Changing the taxonomy does not require a code
  change, and the diff shows exactly what was added.
* **The guard is separate from the report.** A report can be regenerated, but a
  leaked file cannot be unshared. The scan is a distinct, explicit step.

## Limitations

* CSV only. Add an adapter for your survey platform rather than teaching the
  core loader about every export format.
* Theme screening is lexical and language-specific. Provide localized patterns
  if the interviews are not in English.
* The dashboard is a static snapshot, not a live service. Regenerate it when a
  wave closes.
* The PII guard is a safety net, not a compliance system. Review findings and
  keep raw exports outside the public repository.

See `docs/data-contract.md` for column-level details and extension notes.

## License

MIT. See `LICENSE`.
