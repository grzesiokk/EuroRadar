"""Public Eurostat JSON-stat source, with no external Python dependencies."""
import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import HTTPRedirectHandler, Request, build_opener

GEOS = "AT BE BG HR CY CZ DK EE FI FR DE EL HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE EU27_2020".split()
ARCHIVE_GEOS = ("PL", "EU27_2020")
ARCHIVE_METRICS = ("hicp", "unemployment")
SPECS = {
    "hicp": ("prc_hicp_minr", dict(freq="M", unit="RCH_A", coicop18="TOTAL")),
    "unemployment": ("une_rt_m", dict(freq="M", s_adj="SA", sex="T", age="TOTAL", unit="PC_ACT")),
    "gdp": ("namq_10_gdp", dict(freq="Q", unit="CLV_PCH_PRE", s_adj="SCA", na_item="B1GQ")),
    "wages": ("lc_lci_r2_q", dict(freq="Q", unit="PCH_SM", s_adj="CA", nace_r2="B-S", lcstruct="D11")),
}
BASE = "https://ec.europa.eu/eurostat/api/dissemination/statistics/1.0/data/"
MAX_BYTES = 900_000


def utc_now():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def metric_url(metric):
    code, filters = SPECS[metric]
    args = dict(lang="EN", lastTimePeriod=24, **filters, geo=GEOS)
    return BASE + code + "?" + urlencode(args, doseq=True)


def parse_cube(doc, frequency):
    dimensions, sizes = doc["id"], doc["size"]
    if (len(dimensions) != len(sizes) or len(set(dimensions)) != len(dimensions)
            or not {"geo", "time"} <= set(dimensions)):
        raise ValueError("Nieprawidłowe wymiary Eurostatu")
    index = {}
    for key, size in zip(dimensions, sizes):
        raw = doc["dimension"][key]["category"]["index"]
        entries = dict(zip(raw, range(len(raw)))) if isinstance(raw, list) else raw
        if sorted(entries.values()) != list(range(size)) or (key not in {"geo", "time"} and size != 1):
            raise ValueError("Nieoczekiwany zakres wymiaru Eurostatu")
        index[key] = entries
    pattern = r"\d{4}-Q[1-4]" if frequency == "Q" else r"\d{4}-(0[1-9]|1[0-2])"
    periods = [p for p in index["time"] if re.fullmatch(pattern, p)]
    if not 20 <= len(periods) <= 24 or not set(GEOS) <= set(index["geo"]):
        raise ValueError("Niepełny zakres okresów lub państw")
    raw_values, raw_status = doc.get("value", {}), doc.get("status", {})

    def at(series, pos):
        if isinstance(series, dict):
            return series.get(str(pos))
        return series[pos] if isinstance(series, list) and pos < len(series) else None

    values = {}
    for geo in GEOS:
        rows = {}
        for period in periods:
            pos = 0
            for key, size in zip(dimensions, sizes):
                item = geo if key == "geo" else period
                pos = pos * size + (index[key][item] if key in {"geo", "time"} else 0)
            value, flag = at(raw_values, pos), at(raw_status, pos)
            if type(value) in (float, int) and math.isfinite(value):
                rows[period] = [value, flag if isinstance(flag, str) and re.fullmatch(r"[a-zA-Z0-9 -]{1,30}", flag) else None]
        if len(rows) < 18:
            raise ValueError(f"Zbyt mało obserwacji dla {geo}")
        values[geo] = rows
    return values


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def fetch_metric(metric):
    url = metric_url(metric)
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "EuroRadar-local/1"})
    with build_opener(NoRedirect()).open(request, timeout=9) as response:
        body = response.read(MAX_BYTES + 1)
    if len(body) > MAX_BYTES:
        raise ValueError("Odpowiedź Eurostatu zbyt duża")
    doc = json.loads(body)
    return {
        "values": parse_cube(doc, SPECS[metric][1]["freq"]),
        "updated": doc.get("updated") if isinstance(doc.get("updated"), str) else None,
        "url": url,
        "retrieved": utc_now(),
    }


def fetch_all(fetch=fetch_metric):
    """Report each series independently, so a failed series never erases saved data."""
    fresh, errors = {}, {}
    with ThreadPoolExecutor(max_workers=4) as pool:
        futures = {metric: pool.submit(fetch, metric) for metric in SPECS}
        for metric, future in futures.items():
            try:
                fresh[metric] = future.result()
            except (OSError, ValueError, KeyError, TypeError) as error:
                errors[metric] = str(error)
    return fresh, errors


def reject_lost_periods(old, new):
    before, after = set(old), set(new)
    if not after or max(after) < max(before) or any(
        min(after) <= p <= max(after) for p in before - after
    ):
        raise ValueError("Nowszy odczyt utracił ciągłość szeregu")
