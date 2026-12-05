# Data contract

## Wave labels

Waves are sorted as text. Use a zero-padded, sortable format:

* `2025-H1`, `2025-H2`, `2026-H1` - half-year cadence;
* `2025-Q1` ... `2025-Q4` - quarterly cadence;
* `2025-01` ... `2025-12` - monthly cadence.

Do not mix cadences in one file unless the comparison is intentional, because
the dashboard treats adjacent rows as comparable periods.

## Score semantics

The numeric columns are satisfaction scales from 0 to 10. The loader does not
interpret labels such as "would recommend" or "not sure"; it only accepts
numbers. Keep the original export immutable and let this pipeline produce the
normalized view.

## Comment columns

Comments are free text. They are joined per respondent for screening and shown
verbatim (HTML-escaped) in the report. Strip names and contact details at the
source; the PII guard is a second line of defense, not the first.

## Extending the pipeline

* **New score scale:** add the column to `SCORE_COLUMNS` and `SCALES`, then add
  it to the dashboard table.
* **New survey format:** write an adapter that returns the normalized row shape
  from `normalize.py`. Keep the metrics and dashboard unchanged.
* **New report format:** consume the JSON summary written next to the HTML
  report. It contains one object per wave with counts, NPS, means, and at-risk
  totals.
* **Different risk rule:** pass `--threshold` to the report command or call
  `at_risk_respondents` directly. The rule is intentionally simple and explicit.

## Publication checklist

1. Run `client-pulse check-pii .`.
2. Review every finding manually.
3. Confirm that segment labels are anonymized or approved for publication.
4. Regenerate the report from the reviewed export.
5. Keep raw exports and name dictionaries outside the repository.
