"""BIS international debt securities: gross issuance, fetched and cached.

The outcome variable for `specs/01-does-a-shut-window-reduce-issuance.md`. FRED
cannot supply it: FRED's release 327 carries amounts outstanding and *net* issues
only, and its developing-countries aggregate is discontinued. So this is a second,
small client against the BIS SDMX endpoint, with the same discipline as `fred.py`
- cache to disk, validate before writing, never trust a short response.

The dataflow has fifteen dimensions and the key is positional, which is easy to
get wrong silently: a misplaced dot returns a different series rather than an
error. `KEY_DIMENSIONS` below is the order read off a live `<Series>` tag, and
`series_key` is the only thing that builds a key.

MEASURE is the trap. The codes are `I`, `C` and `G`, and the letters do not mean
what they look like. Decoded from a full 2024-Q1 pull of 130,176 series: `G` is
38.6% negative, and only net issuance can be negative, so `G` is net issues and
`C` is gross. Hence `GROSS_ISSUES = "C"`.

Responses are SDMX-ML. A regex over `<Series>` / TIME_PERIOD / OBS_VALUE is
enough and avoids a dependency; the payloads are flat and machine-generated. Size
is the thing to respect: an unfiltered query for a single quarter is 42 MB and
all history for all countries is 94 MB, so `ISSUER_RES` is always pinned.
"""

from __future__ import annotations

import re
import time
import urllib.error
import urllib.request
from pathlib import Path

import pandas as pd

CACHE_DIR = Path(__file__).resolve().parent.parent / "cache"
MAX_AGE_HOURS = 24.0 * 7  # quarterly data; a week-old cache is still current.

BASE_URL = "https://stats.bis.org/api/v1/data/WS_DEBT_SEC2_PUB/"
ACCEPT = "application/vnd.sdmx.structurespecificdata+xml;version=2.1"

#: Dimension order, read off a `<Series>` tag in a live response. Positional.
KEY_DIMENSIONS = (
    "FREQ", "ISSUER_RES", "ISSUER_NAT", "ISSUER_BUS_IMM", "ISSUER_BUS_ULT",
    "MARKET", "ISSUE_TYPE", "ISSUE_CUR_GROUP", "ISSUE_CUR", "ISSUE_OR_MAT",
    "ISSUE_RE_MAT", "ISSUE_RATE", "ISSUE_RISK", "ISSUE_COL", "MEASURE",
)

#: Gross issues. Not `G` - see the module docstring.
GROSS_ISSUES = "C"
NET_ISSUES = "G"
AMOUNTS_OUTSTANDING = "I"

#: BIS aggregate for emerging markets. Its FRED mirror is titled
#: "Residence of Issuer in Developing countries", which is how this was confirmed.
DEVELOPING_COUNTRIES = "4T"
ALL_COUNTRIES = "3P"

#: The headline EM series: USD, all maturities, nationality not restricted.
#: `ISSUE_CUR_GROUP` has to be pinned too, or two equal-length series come back and
#: the aggregate is picked by accident. `A` is all currency groups and `F` is foreign
#: currency only; with `ISSUE_CUR` already pinned to USD the group should not filter
#: again, so `A`. They differ by about 1%, which is USD issued by the dollarised
#: economies, domestic currency for them and foreign for everyone else.
EM_GROSS_USD = {
    "FREQ": "Q",
    "ISSUER_RES": DEVELOPING_COUNTRIES,
    "ISSUER_NAT": ALL_COUNTRIES,
    "ISSUE_CUR_GROUP": "A",
    "ISSUE_CUR": "USD",
    "ISSUE_OR_MAT": "A",
    "ISSUE_RE_MAT": "A",
    "MEASURE": GROSS_ISSUES,
}


class BisError(RuntimeError):
    """A BIS response that cannot be trusted."""


def series_key(selection: dict[str, str]) -> str:
    """Build the positional SDMX key. Unnamed dimensions are wildcards.

    Raises on an unknown dimension name, because a typo would otherwise become a
    silent wildcard and return the wrong series.
    """
    unknown = set(selection) - set(KEY_DIMENSIONS)
    if unknown:
        raise BisError(f"not dimensions of this dataflow: {sorted(unknown)}")
    if not selection.get("ISSUER_RES"):
        raise BisError("ISSUER_RES must be pinned: the unfiltered query is ~94 MB")
    return ".".join(selection.get(dim, "") for dim in KEY_DIMENSIONS)


def parse_sdmx(text: str) -> pd.DataFrame:
    """Every observation in an SDMX-ML response, one row per series per period.

    Returns columns for each dimension plus `period` and `value`.
    """
    if "<message:Error" in text or "ErrorMessage" in text:
        message = re.search(r"<com:Text>(.*?)</com:Text>", text, re.S)
        raise BisError(f"BIS refused the query: {(message.group(1).strip()[:200]) if message else '?'}")
    if "<Series " not in text:
        raise BisError("no series in the response")

    rows: list[dict[str, object]] = []
    for head, body in re.findall(r"<Series ([^>]*?)>(.*?)</Series>", text, re.S):
        attributes = dict(re.findall(r'(\w+)="([^"]*)"', head))
        key = {dim: attributes.get(dim, "") for dim in KEY_DIMENSIONS}
        for period, value in re.findall(
            r'TIME_PERIOD="([^"]+)" OBS_VALUE="([^"]+)"', body
        ):
            try:
                number = float(value)
            except ValueError:
                continue
            rows.append({**key, "period": period, "value": number})
    if not rows:
        raise BisError("series present but no observations parsed")
    return pd.DataFrame(rows)


def _fetch(url: str, *, timeout: float) -> str:
    request = urllib.request.Request(url, headers={"Accept": ACCEPT})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as error:
        body = error.read().decode("utf-8", "replace")
        message = re.search(r"<com:Text>(.*?)</com:Text>", body, re.S)
        detail = message.group(1).strip()[:200] if message else ""
        raise BisError(f"HTTP {error.code} from BIS: {detail}") from error


def get_observations(
    selection: dict[str, str],
    *,
    refresh: bool = False,
    max_age_hours: float = MAX_AGE_HOURS,
    cache_dir: Path | None = None,
    timeout: float = 180.0,
) -> pd.DataFrame:
    """All observations for a key, from the cache when it is fresh enough."""
    key = series_key(selection)
    directory = CACHE_DIR if cache_dir is None else cache_dir
    cached = directory / f"bis_{key.replace('.', '_')}.xml"

    if not refresh and cached.is_file():
        age_hours = (time.time() - cached.stat().st_mtime) / 3600.0
        if age_hours <= max_age_hours:
            return parse_sdmx(cached.read_text(encoding="utf-8"))

    text = _fetch(f"{BASE_URL}{key}?detail=full", timeout=timeout)
    frame = parse_sdmx(text)          # validate before writing the cache
    directory.mkdir(parents=True, exist_ok=True)
    cached.write_text(text, encoding="utf-8")
    return frame


def quarterly_series(frame: pd.DataFrame) -> pd.Series:
    """Collapse to one quarterly series, taking the longest-running match.

    A pinned key still returns several series, because the dimensions left as
    wildcards (issuer sector, rate type, collateral) each split the aggregate.
    The longest is the least restricted and so the headline. Ties are refused
    rather than guessed at, because picking one silently is how the wrong
    aggregate ends up in a chart.
    """
    lengths = frame.groupby(list(KEY_DIMENSIONS), dropna=False).size()
    longest = lengths.max()
    winners = lengths[lengths == longest]
    if len(winners) > 1:
        values = {}
        for key in winners.index:
            mask = pd.Series(True, index=frame.index)
            for dim, code in zip(KEY_DIMENSIONS, key):
                mask &= frame[dim] == code
            values[key] = frame.loc[mask].set_index("period")["value"].sort_index()
        first = next(iter(values.values()))
        if not all(other.equals(first) for other in values.values()):
            raise BisError(
                f"{len(winners)} series of equal length and they disagree; pin more dimensions"
            )
        chosen = first
    else:
        key = winners.index[0]
        mask = pd.Series(True, index=frame.index)
        for dim, code in zip(KEY_DIMENSIONS, key):
            mask &= frame[dim] == code
        chosen = frame.loc[mask].set_index("period")["value"].sort_index()

    chosen.index = pd.PeriodIndex(chosen.index, freq="Q")
    chosen.name = "gross_issues_usd_mn"
    return chosen.sort_index()


def em_gross_issuance(**kwargs) -> pd.Series:
    """EM gross USD bond issuance, quarterly, USD millions."""
    return quarterly_series(get_observations(EM_GROSS_USD, **kwargs))
