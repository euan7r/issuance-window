"""Does a shut window actually reduce issuance?

Implements `specs/01-does-a-shut-window-reduce-issuance.md` exactly. Every number
the spec fixes is a constant here, so a reader can check the two against each
other: `SHUT_BELOW`, `YOY_LAG`, `LONG_RUN_DAYS`, `MIN_QUARTERS`,
`DISCRIMINATION_MARGIN`, `MIN_CORRELATION`.

Nothing in this module chooses anything. The transform, the three quarterly
summaries, the primary regressor and the four null conditions were all written
down before the first run.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

#: A day is shut below this score. The band edge from `score.BANDS`.
SHUT_BELOW = 40.0
#: Year-on-year: four quarters, which also removes primary-market seasonality.
YOY_LAG = 4
#: "Stopped waiting for the tape" - two working weeks. Fixed in the spec.
LONG_RUN_DAYS = 10
#: Below this many usable quarters the test is declared unusable.
MIN_QUARTERS = 100
#: Persistence must beat share by more than this to be worth claiming.
DISCRIMINATION_MARGIN = 0.05
#: Weaker than this and the primary test has failed.
MIN_CORRELATION = 0.15


def spearman(left: pd.Series, right: pd.Series) -> float:
    """Spearman rank correlation, as Pearson on average ranks.

    Written out rather than imported so the project does not take a scipy
    dependency for one number, and so the tie handling is visible: average ranks,
    which matters here because `longest_shut_run` is a small integer and ties are
    the common case.
    """
    pair = pd.concat([left, right], axis=1).dropna()
    if len(pair) < 3:
        return float("nan")
    ranks = pair.rank(method="average")
    return float(ranks.iloc[:, 0].corr(ranks.iloc[:, 1]))


def longest_run(flags: pd.Series) -> int:
    """Longest run of consecutive True values."""
    best = current = 0
    for flag in flags:
        current = current + 1 if flag else 0
        best = max(best, current)
    return best


def quarterly_summary(scored: pd.DataFrame) -> pd.DataFrame:
    """The three per-quarter summaries the spec fixes.

    `scored` is the daily frame from `score.build_score`, indexed by date.
    """
    shut = scored["score"] < SHUT_BELOW
    quarters = scored.index.to_period("Q")
    out = pd.DataFrame(
        {
            "days": scored["score"].groupby(quarters).size(),
            "shut_share": shut.groupby(quarters).mean(),
            "longest_shut_run": shut.groupby(quarters).apply(longest_run),
            "median_score": scored["score"].groupby(quarters).median(),
        }
    )
    out.index.name = "quarter"
    return out


def outcome_series(issuance: pd.Series) -> pd.Series:
    """Year-on-year change in log gross issuance. The spec's transform."""
    logged = np.log(issuance.astype(float))
    change = logged.diff(YOY_LAG)
    change.name = "yoy_log_issuance"
    return change


def joined(scored: pd.DataFrame, issuance: pd.Series) -> pd.DataFrame:
    """Quarterly summaries beside the outcome, on the overlap only.

    Partial quarters are dropped: a quarter with few scored days would give a
    `longest_shut_run` that is short only because the data runs out.
    """
    summary = quarterly_summary(scored)
    full = summary["days"] >= 55          # ~62 business days in a quarter
    frame = summary.loc[full].join(outcome_series(issuance), how="inner")
    return frame.dropna()


@dataclass(frozen=True)
class Result:
    """The pre-registered test, graded by its own rules."""

    quarters: int
    persistence_corr: float
    share_corr: float
    median_corr: float
    long_run_median: float
    short_run_median: float
    long_run_quarters: int

    @property
    def discrimination(self) -> float:
        """How much more negative the persistence measure is. Positive = better."""
        return self.share_corr - self.persistence_corr

    @property
    def failures(self) -> list[str]:
        """Every null condition from the spec that has triggered."""
        reasons = []
        if self.quarters < MIN_QUARTERS:
            reasons.append(
                f"only {self.quarters} usable quarters, fewer than the {MIN_QUARTERS} required"
            )
        if self.persistence_corr > 0:
            reasons.append(
                f"the primary correlation is positive ({self.persistence_corr:+.3f}), "
                "the opposite of the pre-registered sign"
            )
        elif abs(self.persistence_corr) < MIN_CORRELATION:
            reasons.append(
                f"the primary correlation is {self.persistence_corr:+.3f}, weaker than "
                f"the |{MIN_CORRELATION}| the spec required"
            )
        if self.discrimination <= DISCRIMINATION_MARGIN:
            reasons.append(
                f"persistence beats shut share by only {self.discrimination:+.3f}, "
                f"inside the {DISCRIMINATION_MARGIN} margin, so it adds nothing over "
                '"the quarter was bad"'
            )
        return reasons

    @property
    def passed(self) -> bool:
        return not self.failures


def run_test(scored: pd.DataFrame, issuance: pd.Series) -> tuple[Result, pd.DataFrame]:
    """Grade the pre-registered test. Spearman, as the spec says."""
    frame = joined(scored, issuance)
    outcome = frame["yoy_log_issuance"]
    long_run = frame["longest_shut_run"] >= LONG_RUN_DAYS
    return (
        Result(
            quarters=len(frame),
            persistence_corr=spearman(frame["longest_shut_run"], outcome),
            share_corr=spearman(frame["shut_share"], outcome),
            median_corr=spearman(frame["median_score"], outcome),
            long_run_median=float(outcome[long_run].median()) if long_run.any() else float("nan"),
            short_run_median=float(outcome[~long_run].median()),
            long_run_quarters=int(long_run.sum()),
        ),
        frame,
    )
