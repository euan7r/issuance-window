# Pre-registered: does the window shut in a repeatable order across EM countries?

Written 2026-12-10, before the test was run. As with spec 01, the point of
writing it first is that the grading rule cannot then be chosen to suit the
answer.

## What prompted it

Spec 01 found that the score tracks aggregate EM issuance but that *how* the
shut days are arranged inside a quarter adds nothing. The aggregate hides the
question a syndicate desk actually asks when the tape turns: not whether the
market is shut, but **who it is shut for**. A single-A Gulf sovereign and a
single-B frontier credit do not lose access at the same moment.

## What I had already seen

Only data availability, never an outcome. Before writing this I pulled 43 of 48
candidate countries and printed, for each, the number of quarters, the date
range and cumulative issuance. Size and coverage, nothing about the score.

## The honest translation of the question

The question as posed was whether the window *lags* for different countries —
whether some reopen later than others. Quarterly data cannot answer that. A
window that shuts in March and reopens in May is one observation, and a lag of
three weeks is invisible.

So this tests the part that quarterly data *can* answer: when the window is
shut, is the **ordering of who suffers most** stable across eras? If the same
countries are at the wrong end of that ordering in the 1990s and the 2020s, the
ordering is a property of the credits rather than of any one crisis — and a desk
can use it. If it is not stable, it is noise, and the write-up says so.

## Universe

Candidates: the 48 country codes listed in `cross_section.CANDIDATES`, chosen to
span the regions a Standard Chartered DCM desk covers plus Latin America. That
list is judgement and is fixed here; every country passing the screen below is
reported, with no exclusions afterwards.

Mechanical screen, applied to BIS gross USD issuance:

* at least 40 quarters of data inside the 1991 Q1 - 2026 Q3 test window, and
* at least 15 quarters in each half.

## Halves

* **H1: 1991 Q1 - 2008 Q4** — Asia 1997, Russia 1998, Argentina 2001, the GFC.
* **H2: 2009 Q1 - 2026 Q3** — the 2013 taper, 2015-16, 2020, 2022.

Split at the GFC because it is the obvious break and because it leaves a major
stress episode in each half. Fixed before looking.

## The measure

A quarter is **shut-heavy** if its `shut_share` is in the top third of all
quarters in the test window. One threshold, computed once over the whole window,
so both halves are labelled the same way.

For each country *c* and half *H*:

    sensitivity(c, H) = median log1p(issuance) over shut-heavy quarters in H
                      - median log1p(issuance) over the other quarters in H

`log1p` because a country with no issuance in a quarter is the signal, not a
missing value, and `log` would throw those away. Each half uses its own baseline,
so the growth in issuance over 35 years cancels. Negative means the country
issues less when the window is shut, which is the expected sign for everyone;
the question is the **ordering**, not the level.

## The test

**Primary.** Spearman rank correlation between `sensitivity(·, H1)` and
`sensitivity(·, H2)` across the surviving countries. Pre-registered sign:
**positive**. To claim the ordering repeats it must reach **+0.30**.

**Secondary, descriptive.** The countries whose sensitivity is in the worst
quartile in *both* halves, named. These are the claim, if there is one.

## What counts as a null result

Any of these, and the README says the test failed:

* the rank correlation is negative, or
* it is below +0.30, or
* fewer than 12 countries survive the screen, or
* either half contains fewer than 8 shut-heavy quarters.

A null is publishable and would be worth knowing: it would say that which EM
credits lose access in a shutdown is specific to the shutdown, and that the
intuition about a stable pecking order is wrong.

## What this cannot show

Timing, as above. Nothing about *price* — a country that keeps issuing through a
shut window may be paying dearly for it, and concession is not in this data.
Issuance is by residence of the issuer and includes corporates and banks, not
just the sovereign. And with roughly 25 countries and two halves there are few
independent observations; no p-value is claimed.

---

## Implementation note, added after the first run (2026-12-10)

Recorded here rather than fixed quietly, because it changed a number.

The first implementation left a quarter with no issuance as missing and so
dropped it from the medians. That contradicts this spec, which says in the
measure section that a quarter with no issuance "is the signal, not a missing
value" and chooses `log1p` precisely so that a zero can be kept. BIS writes an
explicit zero only 18 times in this panel and otherwise omits the quarter, so
over half the cells were being discarded.

The fix fills silence with zero, from each country's first observed issuance
onward. Both results are reported, so nobody has to take my word for which way
the correction cut:

    dropping silent quarters (the bug)   repeatability +0.119, 24 countries
    silence as zero (what the spec says) repeatability +0.074, 40 countries

Both are below the +0.30 the spec required, so the verdict is unchanged. The
correction made the result slightly worse, not better.

## Post-hoc diagnostic, declared

The pre-registered test having failed, one further cut was made to find out
whether the null was about the world or about the statistic: 20 of the 40
countries issue so rarely that their median is zero in both groups and their
sensitivity is exactly zero, which carries no information and dilutes the rank
correlation.

Restricting to the 15 countries that issued in at least half the quarters of
both halves gives **-0.338**. This is post hoc, n is 15, and no threshold for it
was fixed in advance. It is reported because it points the same way as the
pre-registered test and rules out the degenerate cases as the explanation - not
as evidence in its own right.
