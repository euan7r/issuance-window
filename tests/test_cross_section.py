"""The cross-section test, and that the code still matches its spec."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from issuance_window import cross_section as cs

SPEC = Path(__file__).resolve().parents[1] / "specs/02-does-the-window-shut-in-a-repeatable-order.md"


def quarters(start: str, periods: int) -> pd.PeriodIndex:
    return pd.period_range(start, periods=periods, freq="Q")


def test_the_candidate_list_has_no_duplicates():
    assert len(cs.CANDIDATES) == len(set(cs.CANDIDATES))


def test_silence_becomes_zero_only_after_a_country_first_issues(monkeypatch):
    # Two countries, because the panel index is the union of what each reports:
    # the late starter is the one with quarters before its own first issue.
    index = quarters("1991Q1", 8)
    early = pd.Series(100.0, index=index)
    late = pd.Series([np.nan] * 4 + [200.0, np.nan, np.nan, 50.0], index=index)
    series = {"AA": early, "BB": late.dropna()}
    monkeypatch.setattr(cs, "country_issuance", lambda code, **kw: series[code])

    column = cs.load_panel(codes=("AA", "BB"))["BB"]
    # Before its first observed issue the country had no market, not a shut one.
    assert pd.isna(column.iloc[0]) and pd.isna(column.iloc[3])
    # From the first issue onward, silence is a real zero.
    assert column.iloc[4] == 200.0
    assert column.iloc[5] == 0.0 and column.iloc[6] == 0.0
    assert column.iloc[7] == 50.0


def test_the_shut_tercile_marks_the_worst_third_of_quarters():
    index = quarters("1991Q1", 9)
    summary = pd.DataFrame({"shut_share": [0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]}, index=index)
    flags = cs.shut_heavy_quarters(summary)
    assert flags.sum() == 3
    assert flags.iloc[-1] and not flags.iloc[0]


def test_the_screen_drops_countries_without_enough_history():
    index = quarters("1991Q1", 143)
    enough = pd.Series(1.0, index=index)
    thin = pd.Series(np.nan, index=index)
    thin.iloc[:20] = 1.0                       # all in H1, nothing in H2
    panel = pd.DataFrame({"AA": enough, "BB": thin})
    assert cs.eligible(panel) == ["AA"]


def test_sensitivity_is_negative_when_a_country_issues_less_in_shut_quarters():
    index = quarters("1991Q1", 8)
    shut = pd.Series([True, True, True, True, False, False, False, False], index=index)
    issuance = pd.Series([0.0, 0.0, 0.0, 0.0, 100.0, 100.0, 100.0, 100.0], index=index)
    value = cs.sensitivity(issuance, shut, ("1991Q1", "1992Q4"))
    assert value == pytest.approx(-np.log1p(100.0))


def test_sensitivity_is_zero_for_a_country_that_never_issues():
    # The degenerate case the post-hoc diagnostic exists to identify.
    index = quarters("1991Q1", 8)
    shut = pd.Series([True] * 4 + [False] * 4, index=index)
    assert cs.sensitivity(pd.Series(0.0, index=index), shut, ("1991Q1", "1992Q4")) == 0.0


def test_a_frequent_issuer_needs_a_high_rate_in_both_halves():
    index = quarters("1991Q1", 143)
    steady = pd.Series(100.0, index=index)
    early = pd.Series(0.0, index=index)
    early.loc["1991Q1":"2008Q4"] = 100.0
    panel = pd.DataFrame({"AA": steady, "BB": early})
    assert cs.frequent_issuers(panel, ["AA", "BB"]) == ["AA"]


def test_each_null_condition_in_the_spec_can_fire():
    base = dict(shut_quarters_h1=25, shut_quarters_h2=24, worst_in_both=())

    too_few = cs.CrossSectionResult(countries=5, repeatability=0.9, **base)
    assert any("countries survived" in r for r in too_few.failures)

    reversed_ = cs.CrossSectionResult(countries=30, repeatability=-0.4, **base)
    assert any("reverses" in r for r in reversed_.failures)

    too_weak = cs.CrossSectionResult(countries=30, repeatability=0.1, **base)
    assert any("below the +0.30" in r for r in too_weak.failures)

    thin_half = cs.CrossSectionResult(
        countries=30, repeatability=0.9, **{**base, "shut_quarters_h2": 3}
    )
    assert any("shut-heavy quarters" in r for r in thin_half.failures)

    passes = cs.CrossSectionResult(countries=30, repeatability=0.55, **base)
    assert passes.passed and passes.failures == []


def test_the_constants_still_match_the_committed_spec():
    text = SPEC.read_text(encoding="utf-8")
    assert "at least 40 quarters" in text
    assert "at least 15 quarters in each half" in text
    assert "**+0.30**" in text
    assert "fewer than 12 countries" in text
    assert "fewer than 8 shut-heavy quarters" in text
    assert "1991 Q1 - 2008 Q4" in text and "2009 Q1 - 2026 Q3" in text
    assert cs.MIN_QUARTERS_IN_WINDOW == 40
    assert cs.MIN_QUARTERS_PER_HALF == 15
    assert cs.MIN_REPEATABILITY == 0.30
    assert cs.MIN_COUNTRIES == 12
    assert cs.MIN_SHUT_QUARTERS_PER_HALF == 8
    assert cs.H1 == ("1991Q1", "2008Q4") and cs.H2 == ("2009Q1", "2026Q3")


def test_the_post_hoc_threshold_is_labelled_as_post_hoc_in_both_places():
    # If this ever stops being declared, the study stops being honest.
    assert "POST HOC" in Path(cs.__file__).read_text(encoding="utf-8")
    assert "Post-hoc diagnostic, declared" in SPEC.read_text(encoding="utf-8")
