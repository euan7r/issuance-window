"""The FRED series this study uses, and what each one is for.

Every ID here was checked against the live FRED CSV endpoint before being
written down; `tests/test_fred.py::test_every_series_id_is_live` checks them
again on demand.

The ICE BofA option-adjusted spread indices on FRED carry a licence
restriction: the CSV endpoint only serves a rolling three-year window. That is
why the study has two input sets. The `em` set is what a desk would actually
watch; the `proxy` set is the only way to reach March 2020, 2022 and March 2023
with free daily data.
"""

from __future__ import annotations

from dataclasses import dataclass

# --- the series, with the role each plays ------------------------------------

#: ICE BofA Emerging Markets Corporate Plus Index, option-adjusted spread (%).
EM_CORP_OAS = "BAMLEMCBPIOAS"
#: ICE BofA Emerging Markets Public Sector Issuers Index, OAS (%).
EM_SOVEREIGN_OAS = "BAMLEMPBPUBSICRPIOAS"
#: ICE BofA Emerging Markets High Yield Corporate Plus Index, OAS (%).
EM_HY_OAS = "BAMLEMHBHYCRPIOAS"
#: ICE BofA US High Yield Master II, OAS (%). Global risk appetite.
US_HY_OAS = "BAMLH0A0HYM2"
#: Moody's Baa corporate yield less the 10y Treasury (%). Daily back to 1986.
BAA_SPREAD = "BAA10Y"
#: Treasury constant-maturity yields (%).
UST_2Y, UST_5Y, UST_10Y = "DGS2", "DGS5", "DGS10"
#: CBOE VIX close. The only free daily volatility series with long history.
VIX = "VIXCLS"

#: Everything the study downloads. Order is the order of the download log.
ALL_SERIES: tuple[str, ...] = (
    EM_CORP_OAS,
    EM_SOVEREIGN_OAS,
    EM_HY_OAS,
    US_HY_OAS,
    BAA_SPREAD,
    UST_2Y,
    UST_5Y,
    UST_10Y,
    VIX,
)

SERIES_LABELS: dict[str, str] = {
    EM_CORP_OAS: "EM corporate OAS",
    EM_SOVEREIGN_OAS: "EM public sector OAS",
    EM_HY_OAS: "EM high yield OAS",
    US_HY_OAS: "US high yield OAS",
    BAA_SPREAD: "Moody's Baa less 10y UST",
    UST_2Y: "2y Treasury",
    UST_5Y: "5y Treasury",
    UST_10Y: "10y Treasury",
    VIX: "VIX",
}


@dataclass(frozen=True)
class InputSet:
    """Which series fill the three roles the score needs.

    The score arithmetic is identical for both input sets; only the series
    feeding it change. That is deliberate, so the long-history run is the same
    judgement applied to a cruder credit measure, not a different score.
    """

    name: str
    credit: str  #: the spread an issuer pays, for level and direction
    volatility: str  #: the cost of the hours between announcement and pricing
    benchmark: str  #: the risk-free yield the deal is struck off
    note: str


#: What a desk would watch. Starts 2023-12-11 because of the ICE licence cap.
EM_SET = InputSet(
    name="em",
    credit=EM_CORP_OAS,
    volatility=VIX,
    benchmark=UST_10Y,
    note="EM corporate OAS. The series FRED serves only for the last three years.",
)

#: The long-history stand-in. Baa-over-Treasuries is US investment grade, not
#: EM, so it understates EM-specific stress; it is used only to reach episodes
#: the EM series cannot see.
PROXY_SET = InputSet(
    name="proxy",
    credit=BAA_SPREAD,
    volatility=VIX,
    benchmark=UST_10Y,
    note="Moody's Baa less 10y UST. Daily since 1986, so it reaches 2008, 2020, 2022, 2023.",
)

INPUT_SETS: dict[str, InputSet] = {EM_SET.name: EM_SET, PROXY_SET.name: PROXY_SET}
