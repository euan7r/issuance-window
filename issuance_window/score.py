"""The window score: four components, each worth 25 points, each defensible.

The question the score answers is the one a syndicate desk answers every
morning: if an issuer called today, would we tell them to go, to wait for a
better tape, or that the market is shut?

Nothing here is fitted. The four components are equally weighted because there
is no honest basis in this data for weighting them differently: the study has
no deal-level outcomes to fit against, so any weights would be my taste dressed
up as a result.

Every component is a percentile, so the four sit on a common footing without
standardising away the fat tails. They do not all use the same reference
period, and the split is the one piece of judgement in the arithmetic:

* the spread *level* is scored against every observation up to that day, because
  the level is what the issuer pays and that is an absolute question - 190bp is
  a good coupon whether or not last month was tighter;
* the other three are scored against the trailing year, because they are
  questions about execution risk in the regime we are actually in, which is how
  a desk frames them ("vol is high for this market", not "high since 1990").

That split was fixed before any episode was looked at.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .series import INPUT_SETS, InputSet

#: One trading year. The reference window for the three regime components.
LOOKBACK = 252
#: Minimum history before the expanding level percentile will produce a number.
MIN_LEVEL_HISTORY = 252
#: The horizon for "which way is it going" — a working week.
CHANGE_DAYS = 5
#: Points per component. Four components, so the score runs 0-100.
POINTS = 25.0

COMPONENTS: tuple[str, ...] = (
    "spread_level",
    "spread_direction",
    "volatility",
    "rate_stability",
)

COMPONENT_REASONS: dict[str, str] = {
    "spread_level": (
        "Where the credit spread sits against its whole history up to that day. "
        "The issuer pays the level, and that is an absolute question: a tight "
        "spread is a cheap deal even if last month was tighter still."
    ),
    "spread_direction": (
        "The five-day change in that spread. Investors will not buy today what "
        "they expect to be cheaper on Friday, so a widening tape forces a bigger "
        "concession or an empty book."
    ),
    "volatility": (
        "VIX against its trailing year. Volatility is the price of the hours "
        "between announcement and pricing; the more of it there is, the more an "
        "investor charges for taking that risk off the issuer."
    ),
    "rate_stability": (
        "The size of the five-day move in the 10y Treasury, direction ignored. A "
        "moving benchmark makes the spread conversation meaningless and forces "
        "deals to be re-struck mid-execution, which is what issuers hate most."
    ),
}

#: How the headline number reads. Chosen before the episode study was run, from
#: the arithmetic alone: all four components above their own median is 50, so a
#: score of 70 means most of the picture is in the better third of the year.
BANDS: tuple[tuple[float, str], ...] = (
    (70.0, "open"),
    (40.0, "selective"),
    (0.0, "shut"),
)


def band(value: float) -> str:
    """Name the regime a score falls in: open, selective or shut."""
    if not np.isfinite(value):
        return "no data"
    for floor, name in BANDS:
        if value >= floor:
            return name
    return "shut"


def rolling_percentile(values: pd.Series, window: int = LOOKBACK) -> pd.Series:
    """Fraction of the trailing `window` observations below today's value.

    Ties count a half each, so a flat series scores 0.5 rather than 0 or 1.
    The window includes today, and the first `window - 1` rows are NaN: no
    observation is ever scored against a reference period it cannot see.
    """
    if window < 2:
        raise ValueError("window must be at least 2")
    array = values.to_numpy(dtype=float)
    out = np.full(array.shape, np.nan)
    for i in range(window - 1, len(array)):
        current = array[i]
        if not np.isfinite(current):
            continue
        past = array[i - window + 1 : i + 1]
        past = past[np.isfinite(past)]
        if len(past) < window // 2:
            continue
        below = np.count_nonzero(past < current)
        ties = np.count_nonzero(past == current)
        out[i] = (below + 0.5 * ties) / len(past)
    return pd.Series(out, index=values.index, name=values.name)


def expanding_percentile(
    values: pd.Series, min_periods: int = MIN_LEVEL_HISTORY
) -> pd.Series:
    """Fraction of all observations up to and including today below today's.

    Causal: a date is only ever compared with history that existed by then, so
    no row is scored with knowledge of its own future. Ties count a half each.
    """
    array = values.to_numpy(dtype=float)
    out = np.full(array.shape, np.nan)
    seen: list[float] = []
    for i, current in enumerate(array):
        if np.isfinite(current):
            seen.append(current)
        if len(seen) < min_periods or not np.isfinite(current):
            continue
        past = np.asarray(seen)
        below = np.count_nonzero(past < current)
        ties = np.count_nonzero(past == current)
        out[i] = (below + 0.5 * ties) / len(past)
    return pd.Series(out, index=values.index, name=values.name)


def build_components(frame: pd.DataFrame, inputs: InputSet) -> pd.DataFrame:
    """Score the four components, 0-25 each, from an aligned daily frame.

    Every component is "25 points minus how bad today looks against the year",
    so each one reads the same way: more points is a better day to issue.
    """
    credit = frame[inputs.credit].astype(float)
    vol = frame[inputs.volatility].astype(float)
    benchmark = frame[inputs.benchmark].astype(float)

    credit_change = credit.diff(CHANGE_DAYS)
    rate_move = benchmark.diff(CHANGE_DAYS).abs()

    out = pd.DataFrame(index=frame.index)
    out["spread_level"] = POINTS * (1.0 - expanding_percentile(credit))
    out["spread_direction"] = POINTS * (1.0 - rolling_percentile(credit_change))
    out["volatility"] = POINTS * (1.0 - rolling_percentile(vol))
    out["rate_stability"] = POINTS * (1.0 - rolling_percentile(rate_move))
    return out


def build_score(frame: pd.DataFrame, inputs: InputSet | str) -> pd.DataFrame:
    """Return the components, the headline score and the regime, by date.

    Rows where any component is missing are dropped rather than part-scored: a
    three-component score is not the same measure and would quietly distort the
    history.
    """
    if isinstance(inputs, str):
        inputs = INPUT_SETS[inputs]
    components = build_components(frame, inputs)
    out = components.dropna(how="any").copy()
    out["score"] = out[list(COMPONENTS)].sum(axis=1)
    out["regime"] = [band(v) for v in out["score"]]
    out.attrs["input_set"] = inputs.name
    return out


@dataclass(frozen=True)
class Reading:
    """One day's call, with the components that produced it."""

    date: pd.Timestamp
    score: float
    regime: str
    components: dict[str, float]

    def worst_component(self) -> str:
        """The component holding the score back the most."""
        return min(self.components, key=self.components.get)

    def best_component(self) -> str:
        return max(self.components, key=self.components.get)


def latest(scored: pd.DataFrame) -> Reading:
    """The most recent complete day's reading."""
    row = scored.iloc[-1]
    return Reading(
        date=scored.index[-1],
        score=float(row["score"]),
        regime=str(row["regime"]),
        components={c: float(row[c]) for c in COMPONENTS},
    )
