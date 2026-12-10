# Pre-registered: when the dollar window shuts, do issuers switch currency?

Written 2026-12-10, before the test was run.

## Why this one is a fairer test than the last

Specs 01 and 02 are both honest but both were written after I had seen
something. This one is not: I have looked at the currency dimension only far
enough to confirm that two series exist and are long.

    ISSUE_CUR = TO1 (all currencies)   229 quarters, 1968 Q2 .. 2026 Q3
    ISSUE_CUR = USD                    229 quarters, 1968 Q2 .. 2026 Q3

Nothing about their ratio, and nothing about either against the score.

## The question

A syndicate desk's advice when the dollar market is shut is not only "wait". It
is sometimes "go in euros", or "do it in local currency". So: when the score
calls the dollar window shut, does the **dollar share of EM international
issuance fall**, because issuers route around it — or does it hold, because
everything stops together?

## The measure

For each quarter in 1991 Q1 - 2026 Q3:

    usd_share = gross issues in USD / gross issues in all currencies

both for BIS developing countries, all maturities, gross issues. Quarterly, as
before. Compared against `shut_share`, the fraction of that quarter's days the
score called shut, which is the measure that won in spec 01.

## The hypothesis and its named alternative

**Pre-registered: substitution.** The dollar share falls when the dollar window
is shut. Spearman between `shut_share` and `usd_share` is **negative**, and must
reach **-0.20** to be claimed.

That is the standard desk intuition, so it is the one being put at risk.

**The named alternative, declared now so a reversal cannot be dressed up as a
finding afterwards: flight to the deepest market.** In stress the dollar market
is the one that still functions, so the dollar share *rises* and the other
currencies disappear faster. If the correlation comes out positive and beyond
+0.20, that is the result, and it will be reported as the pre-registered
hypothesis having been wrong rather than as a success for the alternative.

**Secondary, descriptive.** Mean dollar share in the shut-heavy third of
quarters against the rest, in percentage points.

## What counts as a null result

* the correlation is between -0.20 and +0.20, i.e. no usable relationship either
  way, or
* fewer than 100 quarters survive the overlap.

## What this cannot show

These are *international* debt securities: bonds issued outside the borrower's
home market. Issuance in the domestic market, which is where a genuinely shut
hard-currency window often pushes an EM borrower, is not in this dataset at all.
So a fall in the dollar share here means a switch into euros, yen, sterling or a
local currency sold internationally — not a switch into the onshore market.
That is a real limit, it is the most likely reason for a null, and it is written
here before the answer is known.

Quarterly, so a window that shuts and reopens inside a quarter is invisible, as
in spec 01. And the ratio is noisy when total issuance is small, which it is in
the early 1990s.
