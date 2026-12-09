"""Episodes to check the score against, and the rule for choosing them.

Each window is bounded by a dated public event, fixed before the score was run
over it. That rule matters: the first pass at this study bounded the March 2023
window by eye, which quietly folded in three calm pre-SVB sessions and the
late-March reopening, and made the score look wrong when it was not. Windows
chosen to flatter a score are worth nothing, and so are windows redrawn once
the answer is known - so the dates below are events, and they stay put.

`expectation` is what a syndicate desk would have said at the time, written
down as the thing the score has to reproduce.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Episode:
    name: str
    #: A two-word form, for chart annotations where the full name will not fit.
    short: str
    start: str
    end: str
    #: The dated events that fix the window.
    bounded_by: str
    #: What a desk would have said. The claim the score is checked against.
    expectation: str
    #: "shut", "selective" or "open" - the regime the median day should be in.
    expected_regime: str


EPISODES: tuple[Episode, ...] = (
    Episode(
        name="Lehman and after",
        short="Lehman",
        start="2008-09-15",
        end="2008-12-31",
        bounded_by="Lehman's bankruptcy filing on 15 September 2008 to year end.",
        expectation="Shut, and for months rather than days.",
        expected_regime="shut",
    ),
    Episode(
        name="Covid crash",
        short="Covid",
        start="2020-03-09",
        end="2020-04-09",
        bounded_by=(
            "The 9 March 2020 oil shock and first limit-down session, to the "
            "9 April expansion of the Fed's credit facilities."
        ),
        expectation="Shut, then abruptly repaired once the Fed backstopped credit.",
        expected_regime="shut",
    ),
    Episode(
        name="2022 rate selloff",
        short="2022 rates",
        start="2022-09-13",
        end="2022-10-21",
        bounded_by=(
            "The 13 September 2022 upside CPI surprise to the 21 October peak in "
            "the 10y Treasury yield."
        ),
        expectation=(
            "Shut to barely selective, and for a reason that was rates rather "
            "than credit: issuers could not hold a spread while the benchmark moved."
        ),
        expected_regime="shut",
    ),
    Episode(
        name="SVB and Credit Suisse",
        short="SVB / CS",
        start="2023-03-10",
        end="2023-03-24",
        bounded_by=(
            "The 10 March 2023 closure of Silicon Valley Bank to the week after "
            "the 19 March UBS takeover of Credit Suisse."
        ),
        expectation="Shut for roughly a fortnight, then reopening into month end.",
        expected_regime="shut",
    ),
    Episode(
        name="April 2025 tariffs",
        short="Apr 2025 tariffs",
        start="2025-04-03",
        end="2025-04-30",
        bounded_by="The day after the 2 April 2025 tariff announcement, to month end.",
        expectation=(
            "Shut, then selective. The one episode both input sets can see, so it "
            "is also the check on whether the long-history stand-in behaves like "
            "the EM series."
        ),
        expected_regime="shut",
    ),
    Episode(
        name="Benign: Q1 2024",
        short="Q1 2024",
        start="2024-01-15",
        end="2024-03-28",
        bounded_by=(
            "The January 2024 new-year supply window to the Thursday before Easter."
        ),
        expectation=(
            "Open to comfortably selective. A quarter with no stress event in it: "
            "the control case, and the one that catches a score that cries wolf."
        ),
        expected_regime="selective",
    ),
)


def summarise(scored: pd.DataFrame, episode: Episode) -> dict[str, object] | None:
    """Score one episode, or None if the input set cannot reach those dates."""
    window = scored.loc[episode.start : episode.end]
    if window.empty:
        return None
    counts = window["regime"].value_counts()
    median = float(window["score"].median())
    from .score import BANDS, band

    # How far the median sits from the nearest regime boundary. A small margin
    # means the episode "matched" only just, and should be read as borderline
    # rather than as a hit.
    edges = [floor for floor, _ in BANDS if 0.0 < floor < 100.0]
    margin = min(abs(median - edge) for edge in edges)

    return {
        "episode": episode.name,
        "days": int(len(window)),
        "min": float(window["score"].min()),
        "median": median,
        "max": float(window["score"].max()),
        "median_regime": band(median),
        "shut": int(counts.get("shut", 0)),
        "selective": int(counts.get("selective", 0)),
        "open": int(counts.get("open", 0)),
        "expected_regime": episode.expected_regime,
        "matches": band(median) == episode.expected_regime,
        "margin": round(margin, 1),
        "trough_date": window["score"].idxmin().date().isoformat(),
    }


def episode_table(scored: pd.DataFrame) -> pd.DataFrame:
    """One row per episode the input set can reach."""
    rows = [r for e in EPISODES if (r := summarise(scored, e)) is not None]
    return pd.DataFrame(rows)
