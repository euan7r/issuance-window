"""Run the pre-registered outcome test. One command, graded by its own spec.

    python run_outcome.py [--refresh]

Prints the verdict the way `specs/01-does-a-shut-window-reduce-issuance.md`
defines it, writes `output/outcome.csv` and `output/outcome.png`, and says which
null conditions fired. It reports a failure as a failure.
"""

from __future__ import annotations

import argparse

from issuance_window.bis import em_gross_issuance
from issuance_window.charts import outcome_chart
from issuance_window.fred import get_frame
from issuance_window.outcomes import LONG_RUN_DAYS, run_test
from issuance_window.score import build_score
from issuance_window.series import INPUT_SETS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="re-download everything")
    args = parser.parse_args()

    inputs = INPUT_SETS["proxy"]      # the only run that reaches back far enough
    frame = get_frame(
        [inputs.credit, inputs.volatility, inputs.benchmark], refresh=args.refresh
    )
    scored = build_score(frame, inputs)
    issuance = em_gross_issuance(refresh=args.refresh)

    print("Inputs")
    print(f"  score    {scored.index.min():%Y-%m-%d} .. {scored.index.max():%Y-%m-%d}"
          f"  ({len(scored):,} days, {inputs.name} run)")
    print(f"  issuance {issuance.index.min()} .. {issuance.index.max()}"
          f"  ({len(issuance)} quarters, BIS gross issues, developing countries)")

    result, joined = run_test(scored, issuance)

    print("\nPre-registered test")
    print(f"  quarters on the overlap        {result.quarters}"
          f"  ({joined.index.min()} .. {joined.index.max()})")
    print(f"  persistence (longest shut run) {result.persistence_corr:+.3f}   <- the hypothesis")
    print(f"  shut share                     {result.share_corr:+.3f}   <- the control")
    print(f"  median score                   {result.median_corr:+.3f}")
    print(f"  discrimination                 {result.discrimination:+.3f}"
          f"   (the spec needed more than +0.050)")

    print("\nDescriptive split")
    print(f"  quarters with a shut run of {LONG_RUN_DAYS}+ days: "
          f"{result.long_run_quarters} of {result.quarters}")
    print(f"    median year-on-year issuance, those quarters: {result.long_run_median:+.3f}")
    print(f"    median year-on-year issuance, the rest:       {result.short_run_median:+.3f}")

    print(f"\nVerdict: {'PASSED' if result.passed else 'FAILED'}")
    for reason in result.failures:
        print(f"  - {reason}")
    if not result.passed:
        print("  The spec says to report this as a failure, not to reframe it.")

    joined.to_csv("output/outcome.csv")
    print(f"\nWrote output/outcome.csv and {outcome_chart(joined, result)}")


if __name__ == "__main__":
    main()
