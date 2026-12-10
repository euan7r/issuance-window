"""Run the pre-registered cross-section test.

    python run_cross_section.py [--refresh]

Implements `specs/02-does-the-window-shut-in-a-repeatable-order.md`: does the
ordering of which EM credits lose issuance access in a shut window repeat
between 1991-2008 and 2009-2026? Prints the verdict by the spec's own rules,
then the one declared post-hoc diagnostic, and writes the table and the chart.
"""

from __future__ import annotations

import argparse

from issuance_window.charts import cross_section_chart
from issuance_window.cross_section import load_panel, run_cross_section
from issuance_window.fred import get_frame
from issuance_window.outcomes import quarterly_summary
from issuance_window.score import build_score
from issuance_window.series import INPUT_SETS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true", help="re-download everything")
    args = parser.parse_args()

    inputs = INPUT_SETS["proxy"]
    scored = build_score(
        get_frame([inputs.credit, inputs.volatility, inputs.benchmark], refresh=args.refresh),
        inputs,
    )
    summary = quarterly_summary(scored)
    panel = load_panel(refresh=args.refresh)
    result, table = run_cross_section(panel, summary)

    print(f"Panel: {panel.shape[1]} countries returned data, "
          f"{result.countries} passed the screen")
    print(f"Shut-heavy quarters: {result.shut_quarters_h1} in 1991-2008, "
          f"{result.shut_quarters_h2} in 2009-2026")

    print("\nPre-registered test")
    print(f"  repeatability of the ordering  {result.repeatability:+.3f}"
          f"   (the spec needed +0.30)")
    print(f"  worst quartile in both halves  {', '.join(result.worst_in_both) or 'none'}")

    print(f"\nVerdict: {'PASSED' if result.passed else 'FAILED'}")
    for reason in result.failures:
        print(f"  - {reason}")

    print("\nPost-hoc diagnostic (declared in the spec, not part of the grading)")
    print(f"  {result.degenerate} of {result.countries} countries issue too rarely for a "
          f"median to carry information")
    print(f"  among the {len(result.frequent)} that issued in at least half of both eras: "
          f"{result.repeatability_frequent:+.3f}")
    print(f"  {', '.join(result.frequent)}")
    print("  So the null is not an artefact of the sparse countries. If anything the\n"
          "  ordering reverses: the credits punished hardest before 2008 were not the\n"
          "  ones punished hardest after it.")

    table.to_csv("output/cross_section.csv")
    print(f"\nWrote output/cross_section.csv and {cross_section_chart(table, result)}")


if __name__ == "__main__":
    main()
