"""The currency substitution test."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from issuance_window import currency as cur

SPEC = Path(__file__).resolve().parents[1] / "specs/03-does-a-shut-dollar-window-push-issuers-into-other-currencies.md"


def result(correlation: float, quarters: int = 143) -> cur.CurrencyResult:
    return cur.CurrencyResult(
        quarters=quarters, correlation=correlation,
        share_when_shut=0.70, share_otherwise=0.71,
    )


def test_substitution_is_the_only_thing_that_passes():
    assert result(-0.45).passed
    assert result(-0.45).direction == "substitution"


def test_the_named_alternative_is_reported_as_the_hypothesis_being_wrong():
    # A positive correlation is a real finding but it is not a pass, and the
    # message has to say which it is.
    flight = result(+0.45)
    assert not flight.passed
    assert flight.direction == "flight to the deepest market"
    assert any("opposite of the pre-registered sign" in r for r in flight.failures)


def test_a_correlation_inside_the_band_is_no_relationship():
    flat = result(-0.02)
    assert not flat.passed
    assert flat.direction == "neither"
    assert any("inside the" in r for r in flat.failures)


def test_too_few_quarters_fails():
    assert any("fewer than the 100" in r for r in result(-0.5, quarters=40).failures)


def test_the_gap_is_reported_in_percentage_points():
    assert result(-0.3).gap_points == pytest.approx(-1.0)


def test_the_dollar_share_is_usd_over_all_currencies(monkeypatch):
    index = pd.period_range("2020Q1", periods=3, freq="Q")
    series = {
        "USD": pd.Series([70.0, 50.0, 0.0], index=index),
        cur.ALL_CURRENCIES: pd.Series([100.0, 100.0, 0.0], index=index),
    }
    monkeypatch.setattr(cur, "get_observations", lambda sel, **kw: sel["ISSUE_CUR"])
    monkeypatch.setattr(cur, "quarterly_series", lambda code, **kw: series[code])
    frame = cur.currency_shares()
    # The quarter with no issuance at all is dropped, not counted as a zero share.
    assert len(frame) == 2
    assert frame["usd_share"].tolist() == [0.7, 0.5]


def test_the_constants_still_match_the_committed_spec():
    text = SPEC.read_text(encoding="utf-8")
    assert "**-0.20**" in text
    assert "fewer than 100 quarters" in text
    assert "flight to the deepest market" in text
    assert cur.MIN_CORRELATION == 0.20
    assert cur.MIN_QUARTERS == 100
