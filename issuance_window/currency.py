"""When the dollar window shuts, do EM issuers switch currency?

Implements `specs/03-does-a-shut-dollar-window-push-issuers-into-other-currencies.md`.

The one caveat that matters, and it is in the spec too: these are *international*
debt securities, so a fall in the dollar share means a switch into another
currency sold internationally, not a switch into the borrower's onshore market.
The onshore market is not in this dataset, and that is the most likely reason
for a null.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from .bis import EM_GROSS_USD, get_observations, quarterly_series
from .cross_section import TEST_END, TEST_START, shut_heavy_quarters
from .outcomes import spearman

ALL_CURRENCIES = "TO1"
#: Pre-registered: substitution means a negative correlation this big.
MIN_CORRELATION = 0.20
MIN_QUARTERS = 100


def currency_shares(**kwargs) -> pd.DataFrame:
    """Gross issues in USD and in all currencies, and the dollar share."""
    frames = {}
    for label, code in (("usd", "USD"), ("all", ALL_CURRENCIES)):
        selection = dict(EM_GROSS_USD)
        selection["ISSUE_CUR"] = code
        frames[label] = quarterly_series(get_observations(selection, **kwargs))
    frame = pd.DataFrame(frames).dropna()
    frame = frame[frame["all"] > 0]
    frame["usd_share"] = frame["usd"] / frame["all"]
    return frame


@dataclass(frozen=True)
class CurrencyResult:
    quarters: int
    correlation: float
    share_when_shut: float
    share_otherwise: float

    @property
    def gap_points(self) -> float:
        """Difference in the dollar share, in percentage points."""
        return 100.0 * (self.share_when_shut - self.share_otherwise)

    @property
    def direction(self) -> str:
        if self.correlation <= -MIN_CORRELATION:
            return "substitution"
        if self.correlation >= MIN_CORRELATION:
            return "flight to the deepest market"
        return "neither"

    @property
    def failures(self) -> list[str]:
        reasons = []
        if self.quarters < MIN_QUARTERS:
            reasons.append(
                f"only {self.quarters} quarters, fewer than the {MIN_QUARTERS} required"
            )
        if abs(self.correlation) < MIN_CORRELATION:
            reasons.append(
                f"the correlation is {self.correlation:+.3f}, inside the "
                f"±{MIN_CORRELATION:.2f} band the spec called no usable relationship"
            )
        elif self.correlation > 0:
            reasons.append(
                f"the correlation is {self.correlation:+.3f}: the dollar share *rises* "
                "when the window shuts, the opposite of the pre-registered sign. This is "
                "the named alternative, flight to the deepest market, and the spec says "
                "to report it as the hypothesis having been wrong"
            )
        return reasons

    @property
    def passed(self) -> bool:
        """True only for the pre-registered hypothesis, substitution."""
        return not self.failures


def run_currency_test(
    shares: pd.DataFrame, summary: pd.DataFrame
) -> tuple[CurrencyResult, pd.DataFrame]:
    """Grade the pre-registered currency test."""
    window = shares.loc[TEST_START:TEST_END].copy()
    window["shut_share"] = summary["shut_share"].reindex(window.index)
    window = window.dropna(subset=["shut_share", "usd_share"])
    shut = shut_heavy_quarters(summary).reindex(window.index).fillna(False)
    return (
        CurrencyResult(
            quarters=len(window),
            correlation=spearman(window["shut_share"], window["usd_share"]),
            share_when_shut=float(window.loc[shut, "usd_share"].mean()),
            share_otherwise=float(window.loc[~shut, "usd_share"].mean()),
        ),
        window,
    )
