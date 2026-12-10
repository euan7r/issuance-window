"""Charts for the write-up. Light theme, PNG, one job per figure.

Colours: categorical slots 1-4 for series, the reserved status palette for the
three regimes. Regime bands are always labelled in words as well as shaded, so
nothing in these figures depends on colour alone.
"""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import pandas as pd

from .episodes import EPISODES
from .score import COMPONENTS

OUTPUT_DIR = Path(__file__).resolve().parent.parent / "output"

SURFACE = "#ffffff"
TEXT_PRIMARY = "#191919"
TEXT_SECONDARY = "#666666"
GRID = "#e8e8e8"
SERIES = ("#257de0", "#f47230", "#00b894", "#f2a600")
#: Reserved status colours, used only for the three regimes.
STATUS = {"open": "#0aac23", "selective": "#fbb315", "shut": "#dc3c3d"}

COMPONENT_LABELS = {
    "spread_level": "Spread level",
    "spread_direction": "Spread direction",
    "volatility": "Volatility",
    "rate_stability": "Rate stability",
}


def _style() -> None:
    plt.rcParams.update(
        {
            "figure.facecolor": SURFACE,
            "axes.facecolor": SURFACE,
            "axes.edgecolor": GRID,
            "axes.labelcolor": TEXT_SECONDARY,
            "axes.titlecolor": TEXT_PRIMARY,
            "text.color": TEXT_PRIMARY,
            "xtick.color": TEXT_SECONDARY,
            "ytick.color": TEXT_SECONDARY,
            "font.size": 9,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "savefig.facecolor": SURFACE,
            "savefig.bbox": "tight",
            "savefig.dpi": 150,
        }
    )


def _regime_bands(ax, *, label: bool = False) -> None:
    """Shade the three regimes and, when asked, name them in the margin."""
    for lo, hi, name in ((70, 100, "open"), (40, 70, "selective"), (0, 40, "shut")):
        ax.axhspan(lo, hi, color=STATUS[name], alpha=0.07, lw=0, zorder=0)
        if label:
            ax.text(
                1.01,
                (lo + hi) / 2 / 100,
                name,
                transform=ax.transAxes,
                va="center",
                ha="left",
                fontsize=8,
                color=TEXT_SECONDARY,
            )
    ax.set_ylim(0, 100)


def episode_panels(
    proxy: pd.DataFrame, em: pd.DataFrame, path: Path | None = None
) -> Path:
    """Small multiples: the score through each episode, one panel each.

    Each panel's window is the episode's event-dated window plus ten business
    days either side, so the run-in and the recovery are visible rather than
    cropped away.
    """
    _style()
    fig, axes = plt.subplots(2, 3, figsize=(12.5, 6.4))
    pad = pd.Timedelta(days=14)
    for ax, ep in zip(axes.flat, EPISODES):
        start, end = pd.Timestamp(ep.start) - pad, pd.Timestamp(ep.end) + pad
        window = proxy.loc[start:end]
        _regime_bands(ax)
        ax.axvspan(
            pd.Timestamp(ep.start),
            pd.Timestamp(ep.end),
            color=TEXT_SECONDARY,
            alpha=0.10,
            lw=0,
        )
        ax.plot(window.index, window["score"], color=SERIES[0], lw=2, zorder=3)
        overlay = em.loc[start:end]
        if len(overlay) > 5:
            ax.plot(
                overlay.index,
                overlay["score"],
                color=SERIES[1],
                lw=2,
                ls="--",
                zorder=3,
                label="EM series",
            )
            ax.plot([], [], color=SERIES[0], lw=2, label="stand-in")
            ax.legend(loc="lower right", frameon=False, fontsize=8, ncols=2)
        median = window.loc[ep.start : ep.end, "score"].median()
        ax.set_title(
            f"{ep.name}\nmedian in window {median:.0f}", fontsize=10, loc="left"
        )
        locator = mdates.AutoDateLocator(minticks=2, maxticks=4)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.set_axisbelow(True)
    for ax in axes[:, 0]:
        ax.set_ylabel("window score")
    axes[0, 2].text(
        1.01,
        0.85,
        "open",
        transform=axes[0, 2].transAxes,
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    axes[0, 2].text(
        1.01,
        0.55,
        "selective",
        transform=axes[0, 2].transAxes,
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    axes[0, 2].text(
        1.01,
        0.20,
        "shut",
        transform=axes[0, 2].transAxes,
        fontsize=8,
        color=TEXT_SECONDARY,
    )
    fig.suptitle(
        "The window score through six episodes. Shaded span = the event-dated window.",
        fontsize=11,
        x=0.012,
        ha="left",
    )
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    out = path or OUTPUT_DIR / "episodes.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def history_chart(proxy: pd.DataFrame, path: Path | None = None) -> Path:
    """The long-history run, with the stress episodes marked."""
    _style()
    fig, ax = plt.subplots(figsize=(12.5, 4.0))
    _regime_bands(ax, label=True)
    ax.plot(
        proxy.index,
        proxy["score"],
        color=SERIES[0],
        lw=0.5,
        alpha=0.22,
        label="daily",
    )
    smoothed = proxy["score"].rolling(21, min_periods=11).median()
    ax.plot(proxy.index, smoothed, color=SERIES[0], lw=1.4, label="21-day median")
    ax.legend(loc="lower left", frameon=False, fontsize=8, ncols=2)
    for i, ep in enumerate(e for e in EPISODES if e.expected_regime == "shut"):
        middle = pd.Timestamp(ep.start) + (
            pd.Timestamp(ep.end) - pd.Timestamp(ep.start)
        ) / 2
        trough = float(proxy.loc[ep.start : ep.end, "score"].min())
        ladder = (97, 90, 83, 76, 69)
        ax.annotate(
            ep.short,
            xy=(middle, trough),
            xytext=(middle, ladder[i % len(ladder)]),
            fontsize=8,
            color=TEXT_SECONDARY,
            ha="center",
            arrowprops={"arrowstyle": "-", "color": "#c9c9c9", "lw": 0.8},
        )
    ax.set_ylabel("window score")
    ax.set_title(
        "Long-history run on the Baa-over-Treasuries stand-in, 1991 to date. "
        "Faint line is the daily score; the bold line is its 21-day median.",
        fontsize=11,
        loc="left",
    )
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    out = path or OUTPUT_DIR / "history.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def current_chart(
    em: pd.DataFrame, proxy: pd.DataFrame, months: int = 24, path: Path | None = None
) -> Path:
    """Where we are now: both runs, and what the components contribute."""
    _style()
    start = em.index.max() - pd.DateOffset(months=months)
    em_window, proxy_window = em.loc[start:], proxy.loc[start:]

    fig, (top, bottom) = plt.subplots(
        2, 1, figsize=(12.5, 7.0), sharex=True, height_ratios=(1.15, 1)
    )

    _regime_bands(top, label=True)
    top.plot(em_window.index, em_window["score"], color=SERIES[0], lw=2, label="EM series")
    top.plot(
        proxy_window.index,
        proxy_window["score"],
        color=SERIES[1],
        lw=2,
        ls="--",
        label="Long-history stand-in",
    )
    for frame, colour, name in (
        (em_window, SERIES[0], "EM series"),
        (proxy_window, SERIES[1], "stand-in"),
    ):
        top.text(
            frame.index[-1],
            frame["score"].iloc[-1],
            f"  {name} {frame['score'].iloc[-1]:.0f}",
            color=colour,
            fontsize=8,
            va="center",
        )
    top.legend(loc="lower left", frameon=False, fontsize=8, ncols=2)
    top.set_ylabel("window score")
    top.set_title(
        f"The last {months} months. Both runs, same arithmetic, different credit input.",
        fontsize=11,
        loc="left",
    )
    top.grid(axis="y", color=GRID, lw=0.6)
    top.set_axisbelow(True)

    # Components of the EM run, stacked to the headline score. A thin surface
    # gap between bands keeps adjacent fills from reading as one block.
    bottom.stackplot(
        em_window.index,
        *[em_window[c] for c in COMPONENTS],
        labels=[COMPONENT_LABELS[c] for c in COMPONENTS],
        colors=SERIES,
        edgecolor=SURFACE,
        linewidth=0.6,
    )
    bottom.set_ylim(0, 100)
    bottom.set_ylabel("points, 25 max each")
    bottom.set_title(
        "What makes up the EM run's score. Each component is worth 25 points.",
        fontsize=11,
        loc="left",
    )
    bottom.legend(loc="upper left", frameon=False, fontsize=8, ncols=4)
    bottom.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    bottom.grid(axis="y", color=GRID, lw=0.6)
    bottom.set_axisbelow(True)

    fig.tight_layout()
    out = path or OUTPUT_DIR / "current.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out)
    plt.close(fig)
    return out


def outcome_chart(
    frame: pd.DataFrame,
    result,
    path: Path | None = None,
) -> Path:
    """The pre-registered outcome test: two scatters, side by side.

    Two panels rather than one because the finding *is* the comparison. The
    persistence measure was the hypothesis and the shut share was the control,
    and putting them next to each other at the same scale is the only honest way
    to show that the control did at least as well.

    No regression line is drawn. The test was Spearman on ranks, and a fitted
    straight line would imply a linear claim the spec never made.
    """
    _style()
    figure, axes = plt.subplots(1, 2, figsize=(11.5, 5.0), sharey=True)
    outcome = frame["yoy_log_issuance"]

    panels = (
        ("longest_shut_run", "Longest run of shut days in the quarter",
         f"Persistence (the hypothesis)\nSpearman {result.persistence_corr:+.3f}",
         SERIES[0]),
        ("shut_share", "Share of the quarter's days shut",
         f"Shut share (the control)\nSpearman {result.share_corr:+.3f}",
         SERIES[1]),
    )

    for ax, (column, xlabel, title, colour) in zip(axes, panels):
        ax.axhline(0.0, color=GRID, linewidth=1.0, zorder=1)
        ax.scatter(
            frame[column], outcome,
            s=26, facecolor=colour, edgecolor=SURFACE, linewidth=0.8,
            alpha=0.85, zorder=3,
        )
        for quarter, note in (("2020Q2", "2020 Q2"), ("2022Q3", "2022 Q3")):
            if quarter in frame.index:
                row = frame.loc[quarter]
                ax.scatter(
                    row[column], row["yoy_log_issuance"],
                    s=92, facecolor="none", edgecolor=TEXT_PRIMARY,
                    linewidth=1.4, zorder=4,
                )
                ax.annotate(
                    note,
                    (row[column], row["yoy_log_issuance"]),
                    textcoords="offset points", xytext=(9, -3),
                    fontsize=9, color=TEXT_PRIMARY, zorder=5,
                )
        ax.set_title(title, fontsize=11, color=TEXT_PRIMARY, loc="left")
        ax.set_xlabel(xlabel, fontsize=9.5, color=TEXT_SECONDARY)
        ax.grid(True, linewidth=0.6, color=GRID)

    axes[0].set_ylabel(
        "EM gross USD issuance, year-on-year change in logs",
        fontsize=9.5, color=TEXT_SECONDARY,
    )
    figure.suptitle(
        f"A shut window and what issuers did next — {result.quarters} quarters, 1991–2026",
        fontsize=13, color=TEXT_PRIMARY, x=0.012, ha="left",
    )
    figure.text(
        0.012, 0.015,
        "Both measures carry the same information: the persistence refinement was "
        "pre-registered and did not earn its keep.\n"
        "Circled: the two quarters that prompted the hypothesis. Outcome is BIS "
        "international debt securities, gross issues, developing countries.",
        fontsize=8.5, color=TEXT_SECONDARY, ha="left", va="bottom",
    )
    figure.tight_layout(rect=(0, 0.075, 1, 0.94))

    destination = OUTPUT_DIR / "outcome.png" if path is None else path
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=170)
    plt.close(figure)
    return destination


def cross_section_chart(table, result, path: Path | None = None) -> Path:
    """Sensitivity in the first era against the second. One point per country.

    A null result needs a chart that makes the absence legible, so the diagonal
    a repeatable ordering would have produced is drawn as a reference and the
    points are left to miss it. Countries where the measure is degenerate are
    drawn hollow, because including them without saying so would overstate how
    much the panel actually knows.
    """
    _style()
    figure, ax = plt.subplots(figsize=(8.6, 7.0))

    frequent = set(result.frequent)
    for code, row in table.iterrows():
        dense = code in frequent
        ax.scatter(
            row["h1"], row["h2"],
            s=78 if dense else 54,
            facecolor=SERIES[0] if dense else "none",
            edgecolor=SERIES[0] if dense else TEXT_SECONDARY,
            linewidth=1.0, alpha=0.9 if dense else 0.6, zorder=3,
        )
        if dense:
            ax.annotate(
                code, (row["h1"], row["h2"]),
                textcoords="offset points", xytext=(7, 3),
                fontsize=8.5, color=TEXT_PRIMARY, zorder=4,
            )

    low = float(min(table["h1"].min(), table["h2"].min())) - 0.6
    high = float(max(table["h1"].max(), table["h2"].max())) + 0.6
    ax.plot([low, high], [low, high], color=GRID, linewidth=1.4, zorder=1)
    ax.annotate(
        "where a repeatable ordering would sit",
        (high, high), textcoords="offset points", xytext=(-8, -16),
        fontsize=8.5, color=TEXT_SECONDARY, ha="right", zorder=2,
    )
    ax.axhline(0, color=GRID, linewidth=0.8, zorder=1)
    ax.axvline(0, color=GRID, linewidth=0.8, zorder=1)
    ax.set_xlim(low, high)
    ax.set_ylim(low, high)

    ax.set_xlabel("Sensitivity to a shut window, 1991–2008", fontsize=9.5, color=TEXT_SECONDARY)
    ax.set_ylabel("Sensitivity to a shut window, 2009–2026", fontsize=9.5, color=TEXT_SECONDARY)
    ax.set_title(
        "Which EM credits lose access when the window shuts — and whether it repeats",
        fontsize=12.5, color=TEXT_PRIMARY, loc="left",
    )
    ax.grid(True, linewidth=0.6, color=GRID)

    figure.text(
        0.012, 0.015,
        f"Pre-registered test: Spearman {result.repeatability:+.3f} across all "
        f"{result.countries} countries, against the +0.30 required. No stable ordering.\n"
        f"Filled and labelled: the {len(result.frequent)} countries that issued in at least "
        f"half of both eras, where the measure is meaningful ({result.repeatability_frequent:+.3f}, "
        "post hoc). Hollow: the rest.",
        fontsize=8.5, color=TEXT_SECONDARY, ha="left", va="bottom",
    )
    figure.tight_layout(rect=(0, 0.085, 1, 1))

    destination = OUTPUT_DIR / "cross_section.png" if path is None else path
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=170)
    plt.close(figure)
    return destination


def currency_chart(window, result, path: Path | None = None) -> Path:
    """The dollar share through every shut window since 1991.

    A flat line is the finding, so the chart's job is to make the flatness
    legible against the shaded quarters where the window was most shut. The
    mean in each group is drawn as a rule, because a one-point gap is easier to
    disbelieve when you can see the two rules almost touching.
    """
    _style()
    figure, ax = plt.subplots(figsize=(11.5, 5.2))

    index = window.index.to_timestamp()
    shut = window["shut_share"] >= window["shut_share"].quantile(2.0 / 3.0)

    first = True
    for period, is_shut in zip(window.index, shut):
        if not is_shut:
            continue
        start = period.to_timestamp()
        end = (period + 1).to_timestamp()
        ax.axvspan(
            start, end, color=STATUS["shut"], alpha=0.13, linewidth=0,
            label="quarters the score called most shut" if first else None,
        )
        first = False

    ax.plot(index, 100 * window["usd_share"], color=SERIES[0], linewidth=1.8,
            label="dollar share of EM international issuance", zorder=3)
    ax.axhline(100 * result.share_when_shut, color=STATUS["shut"], linewidth=1.3,
               linestyle="--", zorder=2,
               label=f"mean when shut, {100*result.share_when_shut:.1f}%")
    ax.axhline(100 * result.share_otherwise, color=TEXT_SECONDARY, linewidth=1.3,
               linestyle=":", zorder=2,
               label=f"mean otherwise, {100*result.share_otherwise:.1f}%")

    ax.set_ylabel("Dollar share of gross issuance, %", fontsize=9.5, color=TEXT_SECONDARY)
    ax.set_ylim(0, 100)
    ax.xaxis.set_major_formatter(mdates.ConciseDateFormatter(ax.xaxis.get_major_locator()))
    ax.grid(True, linewidth=0.6, color=GRID)
    ax.set_title(
        "Issuers do not switch currency when the dollar window shuts",
        fontsize=12.5, color=TEXT_PRIMARY, loc="left",
    )
    ax.legend(frameon=False, fontsize=8.5, loc="lower left", ncol=2)

    figure.text(
        0.012, 0.015,
        f"Spearman {result.correlation:+.3f} over {result.quarters} quarters against the "
        f"−0.20 the spec required: no usable relationship either way.\n"
        "International issuance only — a switch into the borrower's onshore market would "
        "not appear here, and that is the most likely reason for the null.",
        fontsize=8.5, color=TEXT_SECONDARY, ha="left", va="bottom",
    )
    figure.tight_layout(rect=(0, 0.085, 1, 1))

    destination = OUTPUT_DIR / "currency.png" if path is None else path
    destination.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(destination, dpi=170)
    plt.close(figure)
    return destination
