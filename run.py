"""One command reproduces the whole study.

    python run.py            # use the cache if it is less than 12 hours old
    python run.py --refresh  # re-download every series from FRED

Writes to output/: the two daily score series as CSV, the episode table as CSV,
and the three charts the README uses. Prints today's call.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from issuance_window import charts, episodes, fred, score, series

OUTPUT = Path(__file__).resolve().parent / "output"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--refresh", action="store_true", help="ignore the cache and re-download"
    )
    parser.add_argument(
        "--start", default="1990-01-01", help="earliest observation to request"
    )
    args = parser.parse_args(argv)

    print("Fetching from FRED" + (" (forced refresh)" if args.refresh else ""))
    frame = fred.get_frame(series.ALL_SERIES, args.start, refresh=args.refresh)
    for sid in series.ALL_SERIES:
        column = frame[sid].dropna()
        print(
            f"  {sid:<22} {series.SERIES_LABELS[sid]:<26} "
            f"{column.index.min().date()} to {column.index.max().date()} "
            f"({len(column)} obs)"
        )

    OUTPUT.mkdir(parents=True, exist_ok=True)
    scored = {name: score.build_score(frame, name) for name in series.INPUT_SETS}
    for name, table in scored.items():
        table.to_csv(OUTPUT / f"score_{name}.csv")

    print("\nEpisode check (median day of each event-dated window)")
    tables = []
    for name, table in scored.items():
        episode_table = episodes.episode_table(table)
        if episode_table.empty:
            continue
        episode_table.insert(0, "input_set", name)
        tables.append(episode_table)
    all_episodes = pd.concat(tables, ignore_index=True)
    all_episodes.to_csv(OUTPUT / "episodes.csv", index=False)
    print(all_episodes.round(1).to_string(index=False))
    misses = all_episodes.loc[~all_episodes["matches"], "episode"].tolist()
    print(
        "  every episode landed in the regime a desk would have called"
        if not misses
        else f"  MISSES: {', '.join(misses)}"
    )
    # A match with a small margin is a coin toss, not a result. Say so here
    # rather than leaving it to be read off the table.
    borderline = all_episodes.loc[all_episodes["margin"] < 2.0]
    for _, row in borderline.iterrows():
        print(
            f"  BORDERLINE: {row['episode']} ({row['input_set']}) sits {row['margin']} "
            f"points from the {row['median_regime']} boundary - read it as a coin toss"
        )

    print("\nCharts")
    for path in (
        charts.episode_panels(scored["proxy"], scored["em"]),
        charts.history_chart(scored["proxy"]),
        charts.current_chart(scored["em"], scored["proxy"]),
    ):
        print(f"  {path.relative_to(path.parents[1])}")

    print("\nToday's call")
    for name, table in scored.items():
        reading = score.latest(table)
        parts = ", ".join(
            f"{charts.COMPONENT_LABELS[c]} {v:.0f}"
            for c, v in reading.components.items()
        )
        print(
            f"  {name:<6} {reading.date.date()}  score {reading.score:5.1f}  "
            f"{reading.regime.upper():<10} ({parts})"
        )
        print(f"         held back most by: {score.COMPONENT_REASONS[reading.worst_component()]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
