"""Does the window shut in a repeatable order across EM countries?

Implements `specs/02-does-the-window-shut-in-a-repeatable-order.md`. Every
number the spec fixes is a constant here so the two can be checked against each
other, and `tests/test_cross_section.py` fails if they drift apart.

The question as posed was about *timing* — whether some countries reopen later.
Quarterly data cannot see that, so this tests what it can: whether the ordering
of who suffers most is stable between eras. The spec says so in full.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .bis import EM_GROSS_USD, BisError, get_observations, quarterly_series
from .outcomes import spearman

#: Candidate countries, spanning the regions a Standard Chartered DCM desk
#: covers plus Latin America. Judgement, fixed in the spec, reported in full.
CANDIDATES: tuple[str, ...] = (
    "BR", "MX", "AR", "CL", "CO", "PE", "VE", "DO", "UY", "PA",
    "CN", "IN", "ID", "MY", "PH", "TH", "VN", "PK", "LK", "MN",
    "TR", "RU", "PL", "HU", "RO", "UA", "KZ", "RS", "BG", "HR",
    "ZA", "NG", "EG", "GH", "KE", "MA", "TN", "CI", "AO", "ZM",
    "SA", "AE", "QA", "KW", "OM", "BH", "JO", "LB",
)

TEST_START, TEST_END = "1991Q1", "2026Q3"
H1 = ("1991Q1", "2008Q4")
H2 = ("2009Q1", "2026Q3")

#: A quarter is shut-heavy if its shut share is in the top third of the window.
SHUT_TERCILE = 2.0 / 3.0
MIN_QUARTERS_IN_WINDOW = 40
MIN_QUARTERS_PER_HALF = 15
MIN_COUNTRIES = 12
MIN_SHUT_QUARTERS_PER_HALF = 8
MIN_REPEATABILITY = 0.30
#: The worst quartile in both halves is the claim, if there is one.
WORST_QUANTILE = 0.25
#: POST HOC, declared as such. A country that issues in only a handful of
#: quarters has a median of zero in both groups, so its sensitivity is exactly
#: zero and carries no information. This threshold identifies the countries for
#: which the pre-registered measure is meaningful at all. It was added after the
#: pre-registered test had already failed, to find out whether the null was
#: about the world or about the statistic. It is not part of the test.
FREQUENT_ISSUER_RATE = 0.5


def country_issuance(code: str, **kwargs) -> pd.Series:
    """Gross USD issuance for one country, quarterly."""
    selection = dict(EM_GROSS_USD)
    selection["ISSUER_RES"] = code
    return quarterly_series(get_observations(selection, **kwargs))


def load_panel(codes=CANDIDATES, **kwargs) -> pd.DataFrame:
    """One column per country that returns data, with silence read as zero.

    BIS writes an explicit zero only 18 times in this panel and otherwise simply
    omits a quarter in which a country did not issue - over half the cells. That
    absence is the thing the study is about, so it is filled with zero, which is
    what the spec means by "a country with no issuance in a quarter is the
    signal, not a missing value".

    The fill runs from each country's **first observed issuance** onward only.
    Before that it is left missing, because a country that first came to the
    dollar market in 2010 did not have a shut window in 1994; it had no market.
    """
    columns: dict[str, pd.Series] = {}
    for code in codes:
        try:
            columns[code] = country_issuance(code, **kwargs)
        except BisError:
            continue
    if not columns:
        raise BisError("no country returned data")
    panel = pd.DataFrame(columns).sort_index()

    for code in panel.columns:
        observed = panel[code].dropna()
        if observed.empty:
            continue
        active = panel.index >= observed.index.min()
        panel.loc[active, code] = panel.loc[active, code].fillna(0.0)
    return panel


def shut_heavy_quarters(summary: pd.DataFrame) -> pd.Series:
    """Boolean per quarter: is this in the top third for shut days?

    One threshold over the whole window, so both halves are labelled alike.
    """
    window = summary.loc[TEST_START:TEST_END, "shut_share"]
    cutoff = window.quantile(SHUT_TERCILE)
    return window >= cutoff


def eligible(panel: pd.DataFrame) -> list[str]:
    """Countries passing the spec's mechanical screen."""
    window = panel.loc[TEST_START:TEST_END]
    keep = []
    for code in window.columns:
        column = window[code].dropna()
        if len(column) < MIN_QUARTERS_IN_WINDOW:
            continue
        if len(column.loc[H1[0]:H1[1]]) < MIN_QUARTERS_PER_HALF:
            continue
        if len(column.loc[H2[0]:H2[1]]) < MIN_QUARTERS_PER_HALF:
            continue
        keep.append(code)
    return keep


def sensitivity(issuance: pd.Series, shut: pd.Series, half: tuple[str, str]) -> float:
    """Median log1p issuance in shut-heavy quarters, less the other quarters.

    Each half uses its own baseline, so 35 years of growth cancels out.
    """
    values = np.log1p(issuance.loc[half[0]:half[1]].astype(float))
    flag = shut.reindex(values.index)
    hit, miss = values[flag.fillna(False)], values[~flag.fillna(False)]
    if hit.dropna().empty or miss.dropna().empty:
        return float("nan")
    return float(hit.median() - miss.median())


def sensitivity_table(panel: pd.DataFrame, summary: pd.DataFrame) -> pd.DataFrame:
    """Per-country sensitivity in each half, for the countries that qualify."""
    shut = shut_heavy_quarters(summary)
    rows = {
        code: {
            "h1": sensitivity(panel[code], shut, H1),
            "h2": sensitivity(panel[code], shut, H2),
        }
        for code in eligible(panel)
    }
    table = pd.DataFrame(rows).T.sort_index()
    table.index.name = "country"
    return table.dropna()


def issuance_rate(panel: pd.DataFrame, code: str, half: tuple[str, str]) -> float:
    """Share of a country's active quarters in a half with any issuance."""
    column = panel.loc[TEST_START:TEST_END, code].loc[half[0]:half[1]].dropna()
    return float((column > 0).mean()) if len(column) else 0.0


def frequent_issuers(panel: pd.DataFrame, codes) -> list[str]:
    """POST HOC. Countries whose sensitivity is not degenerate - see the constant."""
    return [
        code for code in codes
        if issuance_rate(panel, code, H1) >= FREQUENT_ISSUER_RATE
        and issuance_rate(panel, code, H2) >= FREQUENT_ISSUER_RATE
    ]


@dataclass(frozen=True)
class CrossSectionResult:
    countries: int
    repeatability: float
    shut_quarters_h1: int
    shut_quarters_h2: int
    worst_in_both: tuple[str, ...]
    #: POST HOC diagnostic, not part of the grading.
    frequent: tuple[str, ...] = ()
    repeatability_frequent: float = float("nan")
    degenerate: int = 0

    @property
    def failures(self) -> list[str]:
        reasons = []
        if self.countries < MIN_COUNTRIES:
            reasons.append(
                f"only {self.countries} countries survived the screen, "
                f"fewer than the {MIN_COUNTRIES} required"
            )
        for label, count in (("H1", self.shut_quarters_h1), ("H2", self.shut_quarters_h2)):
            if count < MIN_SHUT_QUARTERS_PER_HALF:
                reasons.append(
                    f"{label} has only {count} shut-heavy quarters, "
                    f"fewer than the {MIN_SHUT_QUARTERS_PER_HALF} required"
                )
        if self.repeatability < 0:
            reasons.append(
                f"the ordering reverses between halves ({self.repeatability:+.3f}), "
                "the opposite of the pre-registered sign"
            )
        elif self.repeatability < MIN_REPEATABILITY:
            reasons.append(
                f"repeatability is {self.repeatability:+.3f}, below the "
                f"+{MIN_REPEATABILITY:.2f} the spec required to claim a stable ordering"
            )
        return reasons

    @property
    def passed(self) -> bool:
        return not self.failures


def run_cross_section(
    panel: pd.DataFrame, summary: pd.DataFrame
) -> tuple[CrossSectionResult, pd.DataFrame]:
    """Grade the pre-registered cross-section test."""
    table = sensitivity_table(panel, summary)
    shut = shut_heavy_quarters(summary)
    worst_h1 = table["h1"] <= table["h1"].quantile(WORST_QUANTILE)
    worst_h2 = table["h2"] <= table["h2"].quantile(WORST_QUANTILE)
    dense = frequent_issuers(panel, table.index)
    return (
        CrossSectionResult(
            countries=len(table),
            repeatability=spearman(table["h1"], table["h2"]),
            shut_quarters_h1=int(shut.loc[H1[0]:H1[1]].sum()),
            shut_quarters_h2=int(shut.loc[H2[0]:H2[1]].sum()),
            worst_in_both=tuple(table.index[worst_h1 & worst_h2]),
            frequent=tuple(dense),
            repeatability_frequent=spearman(
                table.loc[dense, "h1"], table.loc[dense, "h2"]
            ),
            degenerate=int((table == 0).any(axis=1).sum()),
        ),
        table,
    )
