"""Tests for the score: the arithmetic, and the properties it must hold.

These are offline. They build small synthetic frames whose right answer is
known from first principles, so a change to the score that quietly reverses a
sign or loses a component fails here rather than in a chart.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from issuance_window import episodes, score
from issuance_window.series import EM_SET, PROXY_SET


def _frame(credit: list[float], vol: list[float], benchmark: list[float]) -> pd.DataFrame:
    index = pd.bdate_range("2000-01-03", periods=len(credit))
    return pd.DataFrame(
        {
            EM_SET.credit: credit,
            EM_SET.volatility: vol,
            EM_SET.benchmark: benchmark,
        },
        index=index,
    )


# --- the percentile primitives -----------------------------------------------


def test_rolling_percentile_is_zero_at_a_new_low_and_one_at_a_new_high() -> None:
    # Today is inside its own reference window and ties with itself, so a new
    # high is 9 below plus half a tie out of 10, not a flat 1.0.
    rising = pd.Series(np.arange(300.0))
    pct = score.rolling_percentile(rising, window=10)
    assert pct.iloc[-1] == pytest.approx(0.95)
    falling = pd.Series(np.arange(300.0)[::-1])
    assert score.rolling_percentile(falling, window=10).iloc[-1] == pytest.approx(0.05)


def test_rolling_percentile_gives_a_flat_series_the_midpoint_not_an_extreme() -> None:
    flat = pd.Series(np.full(300, 2.5))
    assert score.rolling_percentile(flat, window=10).iloc[-1] == pytest.approx(0.5)


def test_rolling_percentile_leaves_the_run_in_unscored() -> None:
    pct = score.rolling_percentile(pd.Series(np.arange(50.0)), window=10)
    assert pct.iloc[:9].isna().all()
    assert pct.iloc[9:].notna().all()


def test_expanding_percentile_never_looks_at_the_future() -> None:
    """A value's score must not change when later data is appended."""
    values = pd.Series(np.random.default_rng(0).normal(size=600))
    full = score.expanding_percentile(values, min_periods=50)
    truncated = score.expanding_percentile(values.iloc[:400], min_periods=50)
    pd.testing.assert_series_equal(full.iloc[:400], truncated)


# --- the components ----------------------------------------------------------


def test_widening_spreads_score_worse_than_tightening_ones() -> None:
    n = 400
    base = [2.0] * n
    widening = _frame(base[:-10] + [2.1, 2.3, 2.6, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0],
                      [15.0] * n, [4.0] * n)
    tightening = _frame(base[:-10] + [1.9, 1.8, 1.7, 1.6, 1.5, 1.4, 1.3, 1.2, 1.1, 1.0],
                        [15.0] * n, [4.0] * n)
    wide = score.build_score(widening, EM_SET).iloc[-1]
    tight = score.build_score(tightening, EM_SET).iloc[-1]
    assert wide["spread_direction"] < tight["spread_direction"]
    assert wide["spread_level"] < tight["spread_level"]
    assert wide["score"] < tight["score"]


def test_a_volatility_spike_costs_points_and_nothing_else_does() -> None:
    n = 400
    calm = _frame([2.0] * n, [15.0] * n, [4.0] * n)
    spike = _frame([2.0] * n, [15.0] * (n - 1) + [45.0], [4.0] * n)
    calm_row, spike_row = score.build_score(calm, EM_SET).iloc[-1], score.build_score(spike, EM_SET).iloc[-1]
    assert spike_row["volatility"] < calm_row["volatility"]
    assert spike_row["spread_level"] == pytest.approx(calm_row["spread_level"])
    assert spike_row["spread_direction"] == pytest.approx(calm_row["spread_direction"])


def test_rate_stability_ignores_the_direction_of_the_move() -> None:
    n = 400
    up = _frame([2.0] * n, [15.0] * n, [4.0] * (n - 5) + [4.2, 4.4, 4.6, 4.8, 5.0])
    down = _frame([2.0] * n, [15.0] * n, [4.0] * (n - 5) + [3.8, 3.6, 3.4, 3.2, 3.0])
    up_row = score.build_score(up, EM_SET).iloc[-1]
    down_row = score.build_score(down, EM_SET).iloc[-1]
    assert up_row["rate_stability"] == pytest.approx(down_row["rate_stability"])
    calm = _frame([2.0] * n, [15.0] * n, [4.0] * n)
    assert up_row["rate_stability"] < score.build_score(calm, EM_SET).iloc[-1]["rate_stability"]


# --- the headline ------------------------------------------------------------


def test_the_score_is_the_sum_of_four_components_and_is_bounded() -> None:
    n = 400
    rng = np.random.default_rng(1)
    frame = _frame(
        list(2.0 + rng.normal(0, 0.2, n)),
        list(18.0 + rng.normal(0, 3, n).clip(-10, 30)),
        list(4.0 + rng.normal(0, 0.1, n)),
    )
    scored = score.build_score(frame, EM_SET)
    assert len(score.COMPONENTS) == 4
    assert (scored["score"] >= 0).all() and (scored["score"] <= 100).all()
    np.testing.assert_allclose(
        scored["score"], scored[list(score.COMPONENTS)].sum(axis=1)
    )
    for component in score.COMPONENTS:
        assert (scored[component] >= 0).all() and (scored[component] <= 25).all()


def test_every_component_is_weighted_equally() -> None:
    assert score.POINTS * len(score.COMPONENTS) == 100.0


def test_part_scored_days_are_dropped_rather_than_part_counted() -> None:
    n = 400
    frame = _frame([2.0] * n, [15.0] * n, [4.0] * n)
    frame.iloc[-1, frame.columns.get_loc(EM_SET.volatility)] = np.nan
    scored = score.build_score(frame, EM_SET)
    assert frame.index[-1] not in scored.index


def test_the_bands_name_the_regimes_at_their_edges() -> None:
    assert score.band(100) == "open"
    assert score.band(70) == "open"
    assert score.band(69.9) == "selective"
    assert score.band(40) == "selective"
    assert score.band(39.9) == "shut"
    assert score.band(0) == "shut"
    assert score.band(float("nan")) == "no data"


def test_both_input_sets_run_the_same_arithmetic() -> None:
    """The long-history run must differ only in which series feed it."""
    assert EM_SET.volatility == PROXY_SET.volatility
    assert EM_SET.benchmark == PROXY_SET.benchmark
    assert EM_SET.credit != PROXY_SET.credit


def test_a_reading_names_its_weakest_component() -> None:
    reading = score.Reading(
        date=pd.Timestamp("2026-01-02"),
        score=40.0,
        regime="selective",
        components={"spread_level": 20.0, "spread_direction": 5.0,
                    "volatility": 10.0, "rate_stability": 5.0},
    )
    assert reading.worst_component() in {"spread_direction", "rate_stability"}
    assert reading.best_component() == "spread_level"


# --- the episode check -------------------------------------------------------


def test_every_episode_window_is_well_formed_and_fixed() -> None:
    for episode in episodes.EPISODES:
        start, end = pd.Timestamp(episode.start), pd.Timestamp(episode.end)
        assert start < end, episode.name
        assert episode.expected_regime in {"shut", "selective", "open"}
        assert episode.bounded_by.strip(), episode.name
        assert episode.expectation.strip(), episode.name


def test_the_episode_summary_reports_how_close_the_call_was() -> None:
    n = 900
    frame = _frame([2.0] * n, [15.0] * n, [4.0] * n)
    scored = score.build_score(frame, EM_SET)
    window = episodes.Episode(
        name="synthetic", short="synth",
        start=scored.index[10].strftime("%Y-%m-%d"),
        end=scored.index[40].strftime("%Y-%m-%d"),
        bounded_by="test", expectation="test", expected_regime="selective",
    )
    summary = episodes.summarise(scored, window)
    assert summary is not None
    assert summary["days"] == 31
    assert "margin" in summary and summary["margin"] >= 0


def test_an_episode_outside_the_data_returns_nothing_rather_than_a_blank_row() -> None:
    n = 400
    scored = score.build_score(_frame([2.0] * n, [15.0] * n, [4.0] * n), EM_SET)
    far_past = episodes.Episode(
        name="before the data", short="before", start="1970-01-01", end="1970-02-01",
        bounded_by="test", expectation="test", expected_regime="shut",
    )
    assert episodes.summarise(scored, far_past) is None
