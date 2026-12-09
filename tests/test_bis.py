"""The BIS client. Offline unless --run-network."""

from __future__ import annotations

from pathlib import Path

import pandas as pd
import pytest

from issuance_window import bis

MINIMAL = """<?xml version="1.0"?><message:StructureSpecificData
 xmlns:message="http://www.sdmx.org/resources/sdmxml/schemas/v2_1/message">
<message:DataSet>
<Series FREQ="Q" ISSUER_RES="4T" ISSUER_NAT="3P" ISSUER_BUS_IMM="1" ISSUER_BUS_ULT="J"
 MARKET="C" ISSUE_TYPE="A" ISSUE_CUR_GROUP="A" ISSUE_CUR="USD" ISSUE_OR_MAT="A"
 ISSUE_RE_MAT="A" ISSUE_RATE="A" ISSUE_RISK="A" ISSUE_COL="A" MEASURE="C">
<Obs TIME_PERIOD="2024-Q1" OBS_VALUE="100"/>
<Obs TIME_PERIOD="2024-Q2" OBS_VALUE="110"/>
</Series>
</message:DataSet></message:StructureSpecificData>"""


def test_the_key_has_one_field_per_dimension():
    key = bis.series_key(bis.EM_GROSS_USD)
    assert len(key.split(".")) == len(bis.KEY_DIMENSIONS) == 15


def test_unnamed_dimensions_become_wildcards_in_the_right_places():
    key = bis.series_key({"FREQ": "Q", "ISSUER_RES": "4T", "MEASURE": "C"})
    fields = key.split(".")
    assert fields[0] == "Q" and fields[1] == "4T" and fields[-1] == "C"
    assert all(f == "" for f in fields[2:-1])


def test_a_misspelled_dimension_is_refused_not_silently_dropped():
    # The failure this guards against: a typo becomes a wildcard and the query
    # quietly returns a different aggregate.
    with pytest.raises(bis.BisError, match="not dimensions"):
        bis.series_key({"ISSUER_RES": "4T", "ISSUE_CURRENCY": "USD"})


def test_an_unpinned_country_is_refused_because_the_payload_is_enormous():
    with pytest.raises(bis.BisError, match="ISSUER_RES"):
        bis.series_key({"FREQ": "Q", "MEASURE": "C"})


def test_gross_issues_is_c_and_net_is_g():
    # Decoded from a full 2024-Q1 pull: 38.6% of `G` values are negative and only
    # net issuance can be negative. The letters mislead, so this is pinned down.
    assert bis.GROSS_ISSUES == "C"
    assert bis.NET_ISSUES == "G"
    assert bis.EM_GROSS_USD["MEASURE"] == bis.GROSS_ISSUES


def test_parsing_returns_one_row_per_observation():
    frame = bis.parse_sdmx(MINIMAL)
    assert len(frame) == 2
    assert set(bis.KEY_DIMENSIONS) <= set(frame.columns)
    assert frame["value"].tolist() == [100.0, 110.0]


def test_an_error_document_raises_rather_than_parsing_to_nothing():
    error = ('<?xml version="1.0"?><message:Error xmlns:message="x" xmlns:com="y">'
             "<com:Text>No data for data query</com:Text></message:Error>")
    with pytest.raises(bis.BisError, match="refused"):
        bis.parse_sdmx(error)


def test_a_response_with_no_series_raises():
    with pytest.raises(bis.BisError, match="no series"):
        bis.parse_sdmx("<html>maintenance</html>")


def test_the_quarterly_series_is_indexed_by_quarter():
    series = bis.quarterly_series(bis.parse_sdmx(MINIMAL))
    assert isinstance(series.index, pd.PeriodIndex)
    assert str(series.index[0]) == "2024Q1"


def test_equal_length_series_that_disagree_are_refused():
    # Two aggregates of the same length is exactly how the wrong one gets picked.
    doubled = MINIMAL.replace("</message:DataSet>", """
<Series FREQ="Q" ISSUER_RES="4T" ISSUER_NAT="3P" ISSUER_BUS_IMM="1" ISSUER_BUS_ULT="J"
 MARKET="C" ISSUE_TYPE="A" ISSUE_CUR_GROUP="F" ISSUE_CUR="USD" ISSUE_OR_MAT="A"
 ISSUE_RE_MAT="A" ISSUE_RATE="A" ISSUE_RISK="A" ISSUE_COL="A" MEASURE="C">
<Obs TIME_PERIOD="2024-Q1" OBS_VALUE="999"/>
<Obs TIME_PERIOD="2024-Q2" OBS_VALUE="888"/>
</Series></message:DataSet>""")
    with pytest.raises(bis.BisError, match="disagree"):
        bis.quarterly_series(bis.parse_sdmx(doubled))


def test_the_cache_is_used_without_network(tmp_path: Path):
    key = bis.series_key(bis.EM_GROSS_USD)
    (tmp_path / f"bis_{key.replace('.', '_')}.xml").write_text(MINIMAL, encoding="utf-8")
    frame = bis.get_observations(bis.EM_GROSS_USD, cache_dir=tmp_path)
    assert len(frame) == 2


def test_the_cache_directory_is_gitignored():
    ignore = (Path(__file__).resolve().parents[1] / ".gitignore").read_text(encoding="utf-8")
    assert "cache/" in ignore


@pytest.mark.network
def test_the_em_series_is_live_and_long():
    series = bis.em_gross_issuance()
    assert len(series) >= 220
    assert str(series.index.min()) == "1968Q2"
    assert (series > 0).all()
