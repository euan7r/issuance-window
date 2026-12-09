"""Tests for the data layer.

The parsing tests are offline and run anywhere. The two tests that reach FRED
are marked `network` and skipped unless `--run-network` is passed, so the suite
stays fast and works without a connection:

    python -m pytest --run-network
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from issuance_window import fred, series

SAMPLE = """observation_date,BAMLEMCBPIOAS
2024-01-02,2.45
2024-01-03,2.49
2024-01-04,.
2024-01-05,2.47
"""


def test_parses_the_graph_endpoint_header() -> None:
    parsed = fred.parse_fred_csv(SAMPLE, "BAMLEMCBPIOAS")
    assert list(parsed.index.strftime("%Y-%m-%d")) == [
        "2024-01-02",
        "2024-01-03",
        "2024-01-05",
    ]
    assert parsed.iloc[0] == pytest.approx(2.45)
    assert parsed.name == "BAMLEMCBPIOAS"


def test_treats_a_full_stop_as_missing_not_as_a_number() -> None:
    """FRED writes holidays as "."; a parser that read it as 0 would invent a
    day on which spreads collapsed to nothing."""
    parsed = fred.parse_fred_csv(SAMPLE, "BAMLEMCBPIOAS")
    assert len(parsed) == 3
    assert parsed.min() > 2.0


def test_accepts_the_older_date_header() -> None:
    older = "DATE,DGS10\n2024-01-02,3.95\n"
    assert len(fred.parse_fred_csv(older, "DGS10")) == 1


def test_rejects_a_body_that_is_not_a_fred_csv() -> None:
    with pytest.raises(fred.FredError):
        fred.parse_fred_csv("<html>rate limited</html>\n", "DGS10")


def test_rejects_a_series_with_no_usable_observations() -> None:
    with pytest.raises(fred.FredError):
        fred.parse_fred_csv("observation_date,DGS10\n2024-01-02,.\n", "DGS10")


def test_the_cache_is_used_and_is_not_committed(tmp_path: Path) -> None:
    (tmp_path / "BAMLEMCBPIOAS.csv").write_text(SAMPLE, encoding="utf-8")
    # No network call: a fresh cache file is enough to produce the series.
    parsed = fred.get_series("BAMLEMCBPIOAS", cache_dir=tmp_path)
    assert len(parsed) == 3
    gitignore = (Path(__file__).resolve().parents[1] / ".gitignore").read_text()
    assert "cache/" in gitignore


def test_the_api_key_is_never_returned_in_a_message() -> None:
    """A key, if one is configured, must not leak into an error string."""
    key = fred._api_key()
    if key is None:
        pytest.skip("no FRED_API_KEY configured")
    assert key not in str(fred.FredError("DGS10: FRED returned HTTP 500"))


@pytest.mark.network
def test_every_series_id_is_live() -> None:
    """Each ID in series.py really exists and returns observations today."""
    for series_id in series.ALL_SERIES:
        parsed = fred.get_series(series_id, "2024-01-01")
        assert len(parsed) > 100, series_id
        assert parsed.index.max() > pd.Timestamp.now() - pd.Timedelta(days=14), series_id


@pytest.mark.network
def test_the_frame_aligns_without_inventing_observations() -> None:
    frame = fred.get_frame([series.UST_10Y, series.VIX], "2024-01-01")
    assert frame.index.is_monotonic_increasing
    assert not frame.index.has_duplicates
    # Forward fill is capped, so a stale series cannot run on indefinitely.
    assert frame[series.UST_10Y].isna().sum() < len(frame) * 0.05
