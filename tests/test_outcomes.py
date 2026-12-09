"""The pre-registered outcome test, and that the code still matches the spec."""

from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from issuance_window import outcomes

SPEC = Path(__file__).resolve().parents[1] / "specs/01-does-a-shut-window-reduce-issuance.md"


def daily(scores: list[float], start: str = "2000-01-03") -> pd.DataFrame:
    index = pd.bdate_range(start=start, periods=len(scores))
    return pd.DataFrame({"score": scores}, index=index)


def test_longest_run_counts_consecutive_days_only():
    assert outcomes.longest_run(pd.Series([True, True, False, True])) == 2
    assert outcomes.longest_run(pd.Series([False, False])) == 0
    assert outcomes.longest_run(pd.Series([True] * 5)) == 5


def test_spearman_is_one_for_any_increasing_relation():
    x = pd.Series([1.0, 2, 3, 4, 5])
    assert outcomes.spearman(x, x ** 3) == pytest.approx(1.0)
    assert outcomes.spearman(x, -(x ** 3)) == pytest.approx(-1.0)


def test_spearman_ignores_pairs_with_a_missing_side():
    x = pd.Series([1.0, 2, 3, 4])
    y = pd.Series([1.0, 2, 3, np.nan])
    assert outcomes.spearman(x, y) == pytest.approx(1.0)


def test_the_outcome_is_a_four_quarter_log_change():
    issuance = pd.Series(
        [100.0, 100, 100, 100, 200],
        index=pd.PeriodIndex(["2000Q1", "2000Q2", "2000Q3", "2000Q4", "2001Q1"], freq="Q"),
    )
    change = outcomes.outcome_series(issuance)
    assert change.iloc[:4].isna().all()
    assert change.iloc[4] == pytest.approx(np.log(2.0))


def test_a_quarter_is_summarised_by_share_and_longest_run():
    scores = [10.0] * 3 + [80.0] * 2 + [10.0] * 5      # 10 business days
    summary = outcomes.quarterly_summary(daily(scores))
    row = summary.iloc[0]
    assert row["days"] == 10
    assert row["shut_share"] == pytest.approx(0.8)
    assert row["longest_shut_run"] == 5


def test_short_quarters_are_dropped_so_a_run_is_not_short_by_accident():
    # A quarter with ten scored days would report longest_shut_run = 10 at most.
    scored = daily([10.0] * 10)
    issuance = pd.Series(
        [100.0] * 8,
        index=pd.period_range("1999Q1", periods=8, freq="Q"),
    )
    assert outcomes.joined(scored, issuance).empty


def test_each_null_condition_in_the_spec_can_fire():
    base = dict(share_corr=-0.10, median_corr=0.0, long_run_median=0.0,
                short_run_median=0.0, long_run_quarters=10)

    too_few = outcomes.Result(quarters=50, persistence_corr=-0.40, **base)
    assert any("usable quarters" in r for r in too_few.failures)

    wrong_sign = outcomes.Result(quarters=140, persistence_corr=+0.40, **base)
    assert any("positive" in r for r in wrong_sign.failures)

    too_weak = outcomes.Result(quarters=140, persistence_corr=-0.05,
                               **{**base, "share_corr": -0.001})
    assert any("weaker" in r for r in too_weak.failures)

    no_edge = outcomes.Result(quarters=140, persistence_corr=-0.30,
                              **{**base, "share_corr": -0.32})
    assert any("adds nothing" in r for r in no_edge.failures)

    passes = outcomes.Result(quarters=140, persistence_corr=-0.40,
                             **{**base, "share_corr": -0.20})
    assert passes.passed and passes.failures == []


def test_the_constants_still_match_the_committed_spec():
    # The spec is the contract. If someone edits a threshold in the code to make
    # the test pass, this fails and says so.
    text = SPEC.read_text(encoding="utf-8")
    assert "score < 40" in text
    assert re.search(r"\b10 business days\b", text)
    assert "fewer than 100 usable quarters" in text
    assert "within 0.05" in text
    assert "|0.15|" in text
    assert outcomes.SHUT_BELOW == 40.0
    assert outcomes.LONG_RUN_DAYS == 10
    assert outcomes.MIN_QUARTERS == 100
    assert outcomes.DISCRIMINATION_MARGIN == 0.05
    assert outcomes.MIN_CORRELATION == 0.15
    assert outcomes.YOY_LAG == 4
