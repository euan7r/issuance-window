"""Fetch daily series from FRED, with a local cache.

No API key is needed: `fredgraph.csv` serves every series this study uses. If a
`FRED_API_KEY` is present in the repository's `.env` it is used instead, which
only buys slightly cleaner JSON. The key itself is never printed or logged.

The cache is one CSV per series under `cache/`, gitignored. A cached file is
reused until it is older than `MAX_AGE_HOURS`; `refresh=True` ignores the age.
"""

from __future__ import annotations

import io
import os
import time
from pathlib import Path

import pandas as pd
import requests

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
MAX_AGE_HOURS = 12.0
GRAPH_URL = "https://fred.stlouisfed.org/graph/fredgraph.csv"
API_URL = "https://api.stlouisfed.org/fred/series/observations"
TIMEOUT = 30
#: FRED writes missing observations (holidays, non-trading days) as a full stop.
MISSING = "."


class FredError(RuntimeError):
    """A series could not be fetched, or came back without usable observations."""


def _api_key() -> str | None:
    """Read FRED_API_KEY from the environment or the repo `.env`, quietly.

    Returns the key or None. The value is never written to stdout.
    """
    key = os.environ.get("FRED_API_KEY")
    if key:
        return key.strip() or None
    env = Path(__file__).resolve().parents[1] / ".env"
    if not env.is_file():
        return None
    for raw in env.read_text(encoding="utf-8", errors="replace").splitlines():
        line = raw.strip()
        if line.startswith("FRED_API_KEY"):
            _, _, value = line.partition("=")
            return value.strip().strip("'\"") or None
    return None


def _cache_path(series_id: str) -> Path:
    return CACHE_DIR / f"{series_id}.csv"


def _is_fresh(path: Path, max_age_hours: float) -> bool:
    if not path.is_file() or path.stat().st_size == 0:
        return False
    return (time.time() - path.stat().st_mtime) < max_age_hours * 3600


def _download(series_id: str, start: str) -> str:
    """Return raw CSV text (observation_date,<series_id>) for one series."""
    key = _api_key()
    if key:
        params = {
            "series_id": series_id,
            "api_key": key,
            "file_type": "csv",
            "observation_start": start,
        }
        response = requests.get(API_URL, params=params, timeout=TIMEOUT)
        if response.ok and "DATE" in response.text[:200].upper():
            return response.text
        # Fall through to the open endpoint rather than surfacing key problems.
    response = requests.get(
        GRAPH_URL, params={"id": series_id, "cosd": start}, timeout=TIMEOUT
    )
    if not response.ok:
        raise FredError(f"{series_id}: FRED returned HTTP {response.status_code}")
    return response.text


def parse_fred_csv(text: str, series_id: str) -> pd.Series:
    """Parse FRED CSV text into a float Series indexed by date, gaps dropped.

    Accepts either the `observation_date` header the graph endpoint uses or the
    older `DATE` header, and treats "." as missing.
    """
    frame = pd.read_csv(io.StringIO(text))
    if frame.shape[1] < 2:
        raise FredError(f"{series_id}: CSV had {frame.shape[1]} column(s)")
    date_col = frame.columns[0]
    value_col = frame.columns[1]
    if date_col.strip().lower() not in {"observation_date", "date"}:
        raise FredError(f"{series_id}: unexpected first column {date_col!r}")
    values = pd.to_numeric(
        frame[value_col].astype(str).str.strip().replace(MISSING, None),
        errors="coerce",
    )
    out = pd.Series(
        values.to_numpy(),
        index=pd.to_datetime(frame[date_col], errors="coerce"),
        name=series_id,
    )
    out = out[out.index.notna()].dropna().sort_index()
    if out.empty:
        raise FredError(f"{series_id}: no usable observations")
    return out


def get_series(
    series_id: str,
    start: str = "1990-01-01",
    *,
    refresh: bool = False,
    max_age_hours: float = MAX_AGE_HOURS,
    cache_dir: Path | None = None,
) -> pd.Series:
    """Return one daily FRED series, from the cache when it is fresh enough."""
    directory = CACHE_DIR if cache_dir is None else cache_dir
    path = directory / f"{series_id}.csv"
    if refresh or not _is_fresh(path, max_age_hours):
        text = _download(series_id, start)
        parse_fred_csv(text, series_id)  # validate before we keep it
        directory.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return parse_fred_csv(path.read_text(encoding="utf-8"), series_id)


def get_frame(
    series_ids: list[str] | tuple[str, ...],
    start: str = "1990-01-01",
    *,
    refresh: bool = False,
    cache_dir: Path | None = None,
) -> pd.DataFrame:
    """Download several series and align them on a business-day index.

    Each series is forward-filled by at most five business days, so a national
    holiday in one market does not blank a row, but a genuinely stale series
    cannot masquerade as live data.
    """
    columns = {
        sid: get_series(sid, start, refresh=refresh, cache_dir=cache_dir)
        for sid in series_ids
    }
    frame = pd.DataFrame(columns)
    index = pd.bdate_range(frame.index.min(), frame.index.max())
    return frame.reindex(index).ffill(limit=5)
