# Pre-registered: does a shut window actually reduce issuance?

Written 2026-12-09, before any test was run. The point of writing it first is
that the grading rule cannot then be chosen to suit the answer.

## What I had already seen when I wrote this

Honesty first, because it weakens what follows and pretending otherwise would be
worse. While checking whether a free issuance record existed at all, I printed
seven quarters of the outcome series:

    2019-Q4  85,434    2022-Q2  47,209
    2020-Q1  94,151    2022-Q3  33,436
    2020-Q2 126,792    2022-Q4  41,752
                       2023-Q1  67,304

**Correction, same day.** Those figures are wrong, and the error is worth recording
rather than quietly fixing. They came from an exploratory pull that left the maturity
dimension unpinned and happened to return the long-term-only bucket
(`ISSUE_OR_MAT=K`). The series this study actually uses is all maturities
(`ISSUE_OR_MAT=A`), where the same quarters read:

    2019-Q4  89,636    2022-Q2  52,285
    2020-Q1  98,103    2022-Q3  40,521
    2020-Q2 131,216    2022-Q4  48,596
                       2023-Q1  73,938

The pattern that prompted the hypothesis survives unchanged - 2020-Q2 is still a
high, 2022-Q3 is still the trough - so the spec below stands as written. But the
numbers quoted above were a different aggregate from the one being tested, and
anyone reading this should know I made that mistake before trusting the rest.

The range of the last two years was also seen (roughly 110,000-153,000 on the
corrected basis). Nothing else: no
value before 2019, no year-on-year change, and no comparison of any kind against
the score.

Those seven numbers are what prompted the hypothesis below. 2020-Q2 being the
largest quarter in the series while the score called March 2020 the most shut it
has ever been is the whole reason this spec is about *persistence* rather than
about depth. So the persistence hypothesis is **not** independent of the data —
it was suggested by seven observations out of about 160. Treat the 2020 and 2022
quarters as illustration, and the other ~150 as the actual test.

## The outcome variable

BIS international debt securities, **gross issues**, quarterly.

    FREQ=Q  ISSUER_RES=4T (Developing countries)  ISSUER_NAT=3P
    ISSUE_CUR=USD  all maturities  MEASURE=C
    1968-Q2 onwards, USD millions

Gross, not net, because a syndicate desk is paid for deals priced, not for the
stock outstanding net of redemptions.

Issuance grows by orders of magnitude over 58 years, so the level is untestable.
The transform, fixed here: **year-on-year change in log gross issuance**, i.e.
`log(Q) - log(Q-4)`. Four quarters, so it also removes the seasonality in primary
markets (January and September are heavy, August and December are not). No fitted
parameters, nothing estimated from the sample.

## The score, aggregated to quarterly

The score is daily; the outcome is quarterly. Three summaries per quarter, all
computed from the `proxy` run, because only it reaches back far enough:

1. `shut_share` — fraction of business days in the quarter with score < 40.
2. `longest_shut_run` — the most consecutive shut days inside the quarter.
3. `median_score` — the quarter's median daily score.

`longest_shut_run` is the persistence measure and the primary regressor.

## The hypothesis

A window that shuts and stays shut costs issuance. A window that shuts violently
and reopens inside the quarter does not, because the supply that was postponed
prices in the same quarter and lands in the same bucket.

**Primary test.** Spearman rank correlation between `longest_shut_run` and the
year-on-year log change in gross issuance. Pre-registered sign: **negative**.

**The discriminating test.** The same correlation for `shut_share`. The claim
that persistence is what matters requires

    corr(longest_shut_run, outcome)  <  corr(shut_share, outcome)

i.e. the persistence measure must be *more* negative. If the two are within 0.05
of each other, the persistence story adds nothing over "the quarter was bad", and
I will say so and drop it.

**Secondary, descriptive.** Split quarters into those whose longest shut run is
10 business days or more and the rest, and report median outcome in each. Ten
days is two working weeks — the point at which a desk stops waiting for the tape
and starts rescheduling a mandate. Fixed now, not tuned.

## What counts as a null result

Any of these, and the README says the test failed rather than quietly reframing:

* the primary correlation is positive, or
* it is weaker than |0.15|, or
* `shut_share` does as well or better (within 0.05), or
* fewer than 100 usable quarters survive the overlap.

A null result is publishable here. The score would then be a description of
conditions with no demonstrated link to what issuers did, and that is a sentence
the README can carry honestly.

## What this cannot show

Quarterly buckets cannot see a window that opens and shuts inside one. Gross
issuance is supply; it says nothing about the concession paid to get it away,
which is the variable a syndicate desk actually optimises and which needs
Bloomberg or IFR. Developing-countries issuance is a BIS residence aggregate, not
the EM index the score's credit input tracks. And correlation over 160 quarters
with a 4-quarter overlapping transform leaves far fewer independent observations
than the count suggests; no p-value is claimed.
