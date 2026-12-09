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
