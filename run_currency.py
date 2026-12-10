"""Run the pre-registered currency substitution test.

    python run_currency.py [--refresh]
"""

from __future__ import annotations

import argparse

from issuance_window.charts import currency_chart
from issuance_window.currency import currency_shares, run_currency_test
from issuance_window.fred import get_frame
from issuance_window.outcomes import quarterly_summary
from issuance_window.score import build_score
from issuance_window.series import INPUT_SETS


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    inputs = INPUT_SETS["proxy"]
    scored = build_score(
        get_frame([inputs.credit, inputs.volatility, inputs.benchmark], refresh=args.refresh),
        inputs,
    )
    summary = quarterly_summary(scored)
    result, window = run_currency_test(currency_shares(refresh=args.refresh), summary)

    print("Pre-registered test: does a shut dollar window push issuers into other currencies?")
    print(f"  quarters                     {result.quarters}"
          f"  ({window.index.min()} .. {window.index.max()})")
    print(f"  Spearman, shut share vs USD share  {result.correlation:+.3f}"
          f"   (substitution needed −0.20)")
    print(f"  mean dollar share, shut-heavy quarters  {100*result.share_when_shut:.1f}%")
    print(f"  mean dollar share, the rest             {100*result.share_otherwise:.1f}%")
    print(f"  gap                                     {result.gap_points:+.1f} points")
    print(f"  reading                                 {result.direction}")

    print(f"\nVerdict: {'PASSED' if result.passed else 'FAILED'}")
    for reason in result.failures:
        print(f"  - {reason}")

    window.to_csv("output/currency.csv")
    print(f"\nWrote output/currency.csv and {currency_chart(window, result)}")


if __name__ == "__main__":
    main()
