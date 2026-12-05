"""Wave-level metrics for relationship surveys.

The metric set is intentionally small and explicit:

* NPS - promoters (9-10) minus detractors (0-6), as a percentage;
* mean score per scale;
* respondent counts and at-risk respondents in the latest wave.

Nothing here infers statistical significance. With small samples, treat deltas
as a prompt to read the interviews, not as proof of change.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

SCALES = {
    "overall": "Overall satisfaction",
    "recommend": "Likelihood to recommend",
    "management": "Account management",
    "strategy": "Strategy",
    "creative": "Creative",
    "design": "Design",
}


def nps(scores: list[float]) -> Optional[int]:
    """Net Promoter Score as an integer percentage, or ``None`` when empty."""
    values = [score for score in scores if score is not None]
    if not values:
        return None
    promoters = sum(1 for score in values if score >= 9)
    detractors = sum(1 for score in values if score <= 6)
    return round(100 * (promoters - detractors) / len(values))


def mean(scores: list[float]) -> Optional[float]:
    values = [score for score in scores if score is not None]
    if not values:
        return None
    return round(sum(values) / len(values), 2)


@dataclass
class WaveSummary:
    wave: str
    respondents: int
    nps: Optional[int]
    recommend_nps: Optional[int]
    overall: Optional[float]
    scales: dict[str, Optional[float]] = field(default_factory=dict)
    at_risk: int = 0

    def as_dict(self) -> dict[str, object]:
        return {
            "wave": self.wave,
            "respondents": self.respondents,
            "nps": self.nps,
            "recommend_nps": self.recommend_nps,
            "overall": self.overall,
            "scales": self.scales,
            "at_risk": self.at_risk,
        }


def summarize_wave(rows: list[dict[str, object]], wave: str) -> WaveSummary:
    wave_rows = [row for row in rows if row["wave"] == wave]
    overall = [row["overall"] for row in wave_rows if row["overall"] is not None]
    recommend = [row["recommend"] for row in wave_rows if row["recommend"] is not None]
    scales = {
        key: mean([row[key] for row in wave_rows if row[key] is not None])
        for key in SCALES
    }
    return WaveSummary(
        wave=wave,
        respondents=len(wave_rows),
        nps=nps(overall),
        recommend_nps=nps(recommend),
        overall=mean(overall),
        scales=scales,
        at_risk=sum(1 for value in overall if value <= 6),
    )


def summarize(rows: list[dict[str, object]]) -> list[WaveSummary]:
    waves = sorted({str(row["wave"]) for row in rows})
    return [summarize_wave(rows, wave) for wave in waves]


def delta(current: Optional[float], previous: Optional[float]) -> Optional[float]:
    if current is None or previous is None:
        return None
    return round(current - previous, 2)


def at_risk_respondents(
    rows: list[dict[str, object]],
    threshold: float = 6,
    wave: Optional[str] = None,
) -> list[dict[str, object]]:
    """Respondents at or below the threshold in the latest or given wave."""
    if not rows:
        return []
    target = wave or sorted({str(row["wave"]) for row in rows})[-1]
    return [
        row
        for row in rows
        if row["wave"] == target
        and row["overall"] is not None
        and float(row["overall"]) <= threshold
    ]
