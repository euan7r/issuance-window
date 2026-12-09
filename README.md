# Is the issuance window open?

A daily score, built from free public data, for the question a bond syndicate
desk answers every morning: **if an issuer called today, would we tell them to
go, to wait, or that the market is shut — and what is driving that call?**

Four components, equally weighted, 25 points each. No machine learning, no
fitted weights, nothing optimised against an outcome. The point is to write
down the judgement explicitly enough that someone can disagree with a specific
line of it.

```
python run.py          # fetch, score, check against history, draw the charts
```

---

## The score

| Component | What it measures | Why a desk cares |
|---|---|---|
| **Spread level** | Where the credit spread sits against its whole history up to that day | The issuer pays the level. That is an absolute question — a tight spread is a cheap deal even if last month was tighter. |
| **Spread direction** | The 5-day change in that spread, against the past year of 5-day changes | Investors will not buy today what they expect to be cheaper on Friday. A widening tape forces a bigger concession or an empty book. |
| **Volatility** | VIX against its past year | Volatility is the price of the hours between announcement and pricing. The more there is, the more an investor charges to take that risk off the issuer. |
| **Rate stability** | The size of the 5-day move in the 10y Treasury, direction ignored | A moving benchmark makes the spread conversation meaningless and forces deals to be re-struck mid-execution. |

Each is a percentile, so they sit on a common footing. Three are measured
against the trailing year, because they are questions about execution risk *in
the regime we are in*. The level is measured against all history up to that
day, because what the issuer pays is not a relative question. That split, and
the equal weighting, were fixed before any episode was looked at. The weights
are equal because this study has no deal-level outcomes to fit against — any
other weighting would be my taste dressed up as a result.

**70+ open · 40–70 selective · under 40 shut.** All four components above their
own median is 50, so 70 means most of the picture is in the better third of the
year.

---

## What it says now — 8 December 2026

| | Score | Call | Spread level | Spread direction | Volatility | Rate stability |
|---|---|---|---|---|---|---|
| EM series | **31.6** | shut | 5.8 | 7.0 | 4.0 | 14.7 |
| Long-history stand-in | **52.0** | selective | 22.5 | 10.8 | 4.0 | 14.7 |

The inputs behind it:

| | Level | 5d | 20d | Percentile vs past year |
|---|---|---|---|---|
| EM corporate OAS | 1.90% | +0.04 | +0.18 | 97th |
| EM public sector OAS | 1.46% | +0.04 | +0.12 | 96th |
| US high yield OAS | 3.60% | +0.09 | +0.30 | 97th |
| VIX | 21.8 | +2.75 | +2.37 | 84th |
| 10y Treasury | 5.01% | −0.05 | +0.03 | 87th |

![The last 24 months](output/current.png)

### What I would tell an issuer in December 2026

Conditions have deteriorated over the last month and the deterioration is
broad, not idiosyncratic. EM corporate spreads, EM sovereign spreads and US
high yield all sit in the 96th–97th percentile of their own past year, and all
three widened together over the last four weeks — by 18bp, 12bp and 30bp
respectively. When EM and US high yield widen in step, it is the asset class
being repriced rather than anything about a particular credit, so there is no
amount of good company news that fixes the entry point.

Volatility is the binding constraint, not the spread. VIX at 21.8 is in the top
sixth of the past year and up 2.75 points in a week. That is the component
costing the most points (4 of 25), and it is the one that decides whether a
book builds in the hours between announcement and pricing. The rate backdrop is
the one piece of good news: the 10y has moved 5bp in a week and is flat over
three months, so the benchmark at least will sit still while a deal executes.

So: **not a week to launch a benchmark into**, and particularly not a debut or
anything that needs a wide book. The call is not "the market is closed" — it is
that an issuer going now pays for the privilege, and the premium is being set
by volatility that has nothing to do with them. For a borrower with a real
funding need, the wait is usually short: of the 19 spells since 2024 where this
score fell below 40, the median took 5 business days to recover above 50 and
three-quarters were back within 8. The things to watch for are VIX back toward
18.5, its average over the past year, and a few sessions without spreads
widening. For a borrower with flexibility, January reopening is the better
trade.

**The honest caveat on the headline number.** The two runs disagree today, and
the disagreement is almost entirely the level component (5.8 against 22.5).
FRED only serves three years of the EM spread index, and those three years were
unusually tight, so 190bp ranks in the 77th percentile of the little the EM run
can see, while the same question asked of 36 years of US investment grade data
puts current credit at the 10th percentile — historically tight. **The EM run can
tell you conditions have got worse; it cannot tell you whether 190bp is a good
level, because it has not seen a bad one.** The honest reading of today is the
stand-in's: selective, deteriorating, and expensive in volatility rather than
in spread.

---

## Does it survive history?

Six episodes. Each window is bounded by a **dated public event** and was fixed
before the score was run over it — not drawn by eye around the answer. The
expectation column is what a syndicate desk would have said at the time,
written down as the thing the score has to reproduce.

![The score through six episodes](output/episodes.png)

| Episode | Window | Median | Call | Expected | Margin |
|---|---|---|---|---|---|
| Lehman and after | 15 Sep – 31 Dec 2008 | 18.5 | shut | shut | 21.5 |
| Covid crash | 9 Mar – 9 Apr 2020 | 19.4 | shut | shut | 20.6 |
| 2022 rate selloff | 13 Sep – 21 Oct 2022 | 39.7 | shut | shut | **0.3** |
| SVB and Credit Suisse | 10 – 24 Mar 2023 | 30.1 | shut | shut | 9.9 |
| April 2025 tariffs | 3 – 30 Apr 2025 | 38.6 | shut | shut | **1.4** |
| Benign: Q1 2024 | 15 Jan – 28 Mar 2024 | 66.5 | selective | selective | 3.5 |

Six for six, but **two of those six are coin tosses** and the table says so.
"Margin" is how far the median sat from the nearest regime boundary. The 2022
selloff landed 0.3 points inside "shut"; smooth the score over three days and
it lands 0.7 points the other side. That episode should be read as *the score
could not tell*, not as a hit. The honest score is four clean calls, two
borderline, no misses.

Three things in that chart are worth more than the table:

- **SVB.** The score ran 81 on 8 March 2023, 30 on 10 March — the day the bank
  was closed — and 21 by 15 March, then back to 76 by month end. A fortnight
  shut, with the right dates, is the behaviour a desk would recognise.
- **Covid.** The trough sits in the bottom 0.05% of every day since 1991.
- **April 2025.** The only episode both input sets can see, so it is the check
  on whether the long-history stand-in behaves like the real EM series. It
  does: the two track each other through the whole month (chart panel five).

![Long-history run](output/history.png)

---

## Does a shut window actually reduce issuance?

Everything above describes conditions. It never checks whether anyone cared. So
this part tests the score against an outcome: **BIS international debt
securities, gross issues, developing countries** — free, quarterly, 1968 Q2
onward. Gross, because a syndicate desk is paid for deals priced, not for the
stock outstanding net of redemptions.

The grading rule was written and committed before the test ran, in
[`specs/01-does-a-shut-window-reduce-issuance.md`](specs/01-does-a-shut-window-reduce-issuance.md),
including the four conditions that would count as failure. It also records that
I had already seen seven quarters of the outcome data, and that those seven are
what suggested the hypothesis — so they are illustration, not evidence. It
carries a same-day correction too: my first pull of those seven quarters silently
returned a long-term-only maturity bucket, and the corrected figures are in the
spec beside the originals.

**The hypothesis.** A window that shuts and *stays* shut costs issuance. One
that shuts violently and reopens inside the quarter does not, because the
postponed supply prices in the same quarter and lands in the same bucket. So the
primary measure was the longest run of consecutive shut days, with the plain
share of shut days as the control.

**The result, over 143 quarters from 1991 Q1:**

| measure | Spearman vs year-on-year log issuance |
|---|---|
| Longest shut run in the quarter — *the hypothesis* | **−0.325** |
| Share of the quarter's days shut — *the control* | **−0.346** |
| Median score in the quarter | +0.227 |

![The outcome test](output/outcome.png)

**The hypothesis failed, and the spec says to report that rather than reframe
it.** Persistence had to beat the control by more than 0.05 to be worth
claiming. It did not beat it at all: the plain share of shut days is marginally
*better*. Knowing how the shut days were arranged within a quarter adds nothing
over knowing how many there were. The chart shows why more bluntly than the
number does — 2022 Q3 is the seventh-worst quarter of 143 for issuance, and its
longest shut run was four days.

**What did survive is the simpler claim.** The score carries real information
about what issuers went on to do: around −0.33 either way, over 143 quarters,
with the pre-registered sign. And the descriptive split is wide — the 37
quarters with a shut run of ten days or more saw median year-on-year issuance of
−0.193 in logs, about −18%, against +0.178, about +19%, for the other 106. The
split is real; it just does not need the word "run" in it, because the share of
shut days sorts the quarters the same way.

**The 2020 case is the one to understand.** March 2020 is the most shut this
score has ever been, and 2020 Q2 was the *largest* quarter of EM issuance in the
series up to that date — $131.2bn against a previous high of $108.8bn in 2017
Q2. Both are true. The window slammed shut for three weeks,
central banks reopened it, and the catch-up supply landed in the same quarterly
bucket as the freeze. A quarterly outcome cannot see a window that opens and
shuts inside one, and `FREQ=M` returns nothing for this dataflow, so there is no
monthly version to escape into.

Treat the correlations as weak evidence, not a result: the four-quarter
transform overlaps, so 143 quarters contain far fewer independent observations
than the count suggests. No p-value is claimed, and none should be.

---

## What this is not

The main risk in a project like this is a score that looks clever and is really
a repackaged spread chart. Measured, over the periods each run covers:

- **It is not just the spread.** The score correlates −0.62 with the EM spread
  level and −0.41 with the Baa spread level. The spread explains under 40% of
  its variance in the EM run and under 20% in the long one. All four components
  contribute (each correlates 0.47–0.75 with the total), and in the long run
  they are near-independent of each other (max pairwise |r| 0.15).
- **The two runs agree on direction, not always on the call.** Over their
  531-day overlap they correlate 0.858 and give the same regime on 79% of days.
  One day in five they disagree, as they do today.
- **The daily score whipsaws.** The regime changes on 25% of days in the EM run,
  with a median run length of three days. No desk changes its view that often.
  Smoothing over five days cuts the flip rate to 11% — but it also loses the
  2022 call, and in March 2023 it fell below 40 two sessions after the daily
  score did. The
  daily number is the right one for *today*; read a multi-day median before
  making a statement about the *regime*.
- **It measures whether you can execute, not whether you should borrow.** The
  10y is at 5.01%. An issuer's all-in coupon is the thing that actually hurts,
  and the score says nothing about it.
- **It has never been checked against a single deal.** The outcome test above
  reaches issuance *volume*, which is real but coarse. New issue premium, books,
  pulled deals and postponed mandates live in Bloomberg, IFR and Dealogic, none
  of which is free. Concession is the variable a syndicate desk actually
  optimises, and nothing here touches it. That gap is the honest limit of what
  free data buys.
- **The outcome is quarterly and the score is daily.** 2020 Q2 is the proof that
  this matters: a three-week freeze and a record quarter sit in the same bucket.
  The BIS dataflow has no monthly frequency, so this is a limit of the data, not
  a choice.
- **The EM input set is three years long.** The ICE BofA indices on FRED are
  capped at a rolling three-year window by licence. That is why there are two
  runs at all, and why the long one uses Moody's Baa-over-Treasuries, which is
  US investment grade rather than EM and understates EM-specific stress.
- **Nothing here is EM-idiosyncratic.** Local currency, country risk premia, an
  election, a sovereign downgrade, an Eid or Lunar New Year calendar — none of
  it is in the data. A real desk's call is this plus all of that.

---

## Reproducing it

```
pip install -r requirements.txt
python run.py                 # uses the cache if it is under 12 hours old
python run.py --refresh       # re-download everything from FRED
python run_outcome.py         # the pre-registered outcome test, graded
python -m pytest tests                   # offline tests
python -m pytest tests --run-network     # also verifies every series ID is live
```

`run.py` writes `output/score_em.csv`, `output/score_proxy.csv`,
`output/episodes.csv` and the three charts, and prints today's call.

**Data.** Nine daily series from FRED, no API key needed (`fredgraph.csv`; an
optional `FRED_API_KEY` is read from `.env` if present and never printed).
Downloads are cached under `cache/`, which is gitignored. Every series ID was
verified against the live endpoint before being used, and
`tests/test_fred.py::test_every_series_id_is_live` re-verifies them on demand.

| ID | Series | Role |
|---|---|---|
| `BAMLEMCBPIOAS` | ICE BofA EM Corporate Plus OAS | credit, EM run |
| `BAMLEMPBPUBSICRPIOAS` | ICE BofA EM Public Sector Issuers OAS | context |
| `BAMLEMHBHYCRPIOAS` | ICE BofA EM High Yield Corporate Plus OAS | context |
| `BAMLH0A0HYM2` | ICE BofA US High Yield Master II OAS | risk appetite, context |
| `BAA10Y` | Moody's Baa less 10y Treasury | credit, long-history run |
| `DGS2` `DGS5` `DGS10` | Treasury constant maturity yields | benchmark |
| `VIXCLS` | CBOE VIX | volatility |

US high yield is reported but not scored. Its 5-day moves correlate 0.75 with
EM corporate spreads over the overlap, so it would largely double-count the
spread components, and no free series with long history behaves like it — the
Baa-minus-Aaa quality spread, the obvious candidate, correlates only 0.14 with
it — so adding it would have made the two runs incomparable.

**Layout.** `issuance_window/fred.py` fetch and cache · `series.py` the series
and what each is for · `score.py` the components · `episodes.py` the episode
windows and the rule for choosing them · `charts.py` the figures ·
`bis.py` the BIS issuance client · `outcomes.py` the pre-registered outcome test · `run.py` and `run_outcome.py` the two entry points · `specs/` the grading rules, committed before each test ran · `tests/` the data layers, the score and the outcome test.
