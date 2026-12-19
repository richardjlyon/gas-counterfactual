"""The year's hourly curve of demand (forward-spec.md 2.7) and a case's curve (2.8 as ruling C24 replaces it).

2.7 [A]: each year's hourly curve is the CCC's "Electricity demand without electrolysis" ("Total hourly UK
electricity demand without electrolysis", hourly results workbook, sheet `Key`) for weather year 2012 ("the average
emissions weather year"), scaled to sum to the year's volume; a year between the printed ones (2025, 2030, ..., 2050)
takes the straight line between the two printed curves, hour by hour, and is then scaled. The same on weather years
1987 ("the 1-in-20 weather year (used to determine the capacity mix)") and 2010 ("the most adverse weather year (used
for stress testing)") for the peaks 2.9 needs. The CCC prints 8,760 hours for every weather year and printed year
(1987, 2010 and 2012 alike; 2012 is a leap year but its curve has 8,760 hours); a model year that is a leap year
(2028, 2032, ...) takes the same 8,760 hours, carrying the whole year's volume.

A case with a part removed, by ruling C24 (which replaces the design's 2.8 rule; put to Richard): the curve without
the things (`less_all`) is the CCC's own 2025 curve of the same weather year scaled to the case's volume; a case with
one part removed is `(1 − w)·whole(h) + w·less_all(h)`, `w` the part's share of the things' energy that year on the
volume basis (C19). No hour can go below zero and the three parts add to the things' electricity in every hour.

2.8's first rule is kept only as a check (`check_less_all_peak_design_2_8`, route a): the whole curve's peak less each
part's peak, heat and road by NESO's FES 2025 ratios (`ED1`: "Residential Heat Pumps at Peak" over "Residential Heat
Pumps"; electric vehicles at peak, residential and commercial, over their annual demand), rest by its energy share.
The FES pathway is the one whose 2050 "GBFES System Demand: Total" is nearest the CCC's 2050 final demand (the
Balanced Pathway's, 682.4 TWh: Holistic Transition). FES's year columns are taken as labelled (fiscal years).

Ruling C21: the CCC's two printed curves are joined hour by hour, then the year's curve is scaled to `V(y)`.
Route b's curves use the same CCC shape (C20).
"""
from __future__ import annotations

from functools import lru_cache

import openpyxl

from gascf import workbook_cache
from gascf.forward import demand
from gascf.forward.sources import checked

HOURLY = ("data/raw/forward/ccc_7cb/"
          "The-Seventh-Carbon-Budget-methodology-accompanying-data-electricity-supply-hourly-results.xlsx")
HOURLY_HEADER = ("Weather year", "Year", "Hour", "Electricity demand with electrolysis", "Electricity for electrolysis",
                 "Electricity demand without electrolysis")
HOURLY_HEADER_ROW = 5
DEMAND_COL = HOURLY_HEADER.index("Electricity demand without electrolysis")
HOURS = 8760
WEATHER_YEARS = {"central": 2012, "1in20": 1987, "adverse": 2010}
# C24: the shape of demand without the things is the CCC's curve of the year it starts from, its first printed year.
BASE_SHAPE_YEAR = 2025

FES = "data/raw/forward/neso_fes2025/fes-2025-data-workbook-v006.xlsx"
FES_SHEET = "ED1"
FES_TOTAL = "GBFES System Demand: Total"
FES_PEAK_ROWS = {
    "heat": (("Residential Heat Pumps at Peak",), ("Residential Heat Pumps",)),
    "road": (("Residential EVs at Peak", "Commercial EVs at Peak"),
             ("Residential Electric Vehicles Demand (EVs)", "Commercial Electric Vehicles Demand (EVs)")),
}

QUANTITIES = {
    "peak_gw": {"unit": "GW", "basis": "modelled",
                "label": "The highest hour of the year's demand, on the CCC's average weather year (2012), its hourly "
                         "curve scaled to the year's volume"},
    "peak_1in20_gw": {"unit": "GW", "basis": "modelled",
                      "label": "The highest hour of the year's demand on the CCC's 1-in-20 cold weather year (1987), "
                               "scaled the same way"},
    "check.less_all_peak_design_2_8": {
        "unit": "GW", "basis": "modelled",
        "label": "The highest hour of route a's demand without the things by the design's first rule (the year's curve "
                 "with each thing's peak taken off by NESO's FES 2025 peak ratios): printed beside as a check, not "
                 "used; the curve without the things is the CCC's own 2025 shape, since the first rule could not be "
                 "applied"},
    "peak_w2010_gw": {"unit": "GW", "basis": "modelled",
                      "label": "The highest hour of the year's demand on the CCC's most adverse weather year (2010), "
                               "scaled the same way"},
}


@lru_cache(maxsize=None)
def _hourly() -> dict[tuple[int, int], tuple[float, ...]]:
    """{(weather year, year): 8,760 GW}, column "Electricity demand without electrolysis"."""
    wb = openpyxl.load_workbook(checked(HOURLY), read_only=True, data_only=True)
    try:
        ws = wb["Data"]
        out: dict = {}
        for i, r in enumerate(ws.iter_rows(min_row=HOURLY_HEADER_ROW, max_col=len(HOURLY_HEADER), values_only=True)):
            if i == 0:
                if tuple(r) != HOURLY_HEADER:
                    raise ValueError(f"{HOURLY} Data row {HOURLY_HEADER_ROW}: header {r!r}")
                continue
            if r[0] is None:
                continue
            key = (int(r[0]), int(r[1]))
            hours = out.setdefault(key, [])
            if r[2] != len(hours) + 1:
                raise ValueError(f"{HOURLY}: {key} hour {r[2]} out of order")
            hours.append(float(r[DEMAND_COL]))
    finally:
        wb.close()
    for key, hours in out.items():
        if len(hours) != HOURS:
            raise ValueError(f"{HOURLY}: {key} has {len(hours)} hours, not {HOURS}")
    return {k: tuple(v) for k, v in out.items()}


def printed_years(weather_year: int) -> list[int]:
    return sorted(y for (w, y) in _hourly() if w == weather_year)


def ccc_curve_gw(weather_year: int, year: int) -> list[float]:
    """The CCC's curve for `year`: as printed, or the straight line hour by hour between the printed years either side
    (KeyError for a weather year it does not print or a year outside its printed years)."""
    h = _hourly()
    if (weather_year, year) in h:
        return list(h[(weather_year, year)])
    ys = printed_years(weather_year)
    lo = [y for y in ys if y < year]
    hi = [y for y in ys if y > year]
    if not lo or not hi:
        raise KeyError((weather_year, year))
    y0, y1 = lo[-1], hi[0]
    w = (year - y0) / (y1 - y0)
    return [(1 - w) * a + w * b for a, b in zip(h[(weather_year, y0)], h[(weather_year, y1)])]


def scaled_curve_gw(weather_year: int, year: int, volume_twh: float) -> list[float]:
    """The CCC's curve for `year` scaled to sum to `volume_twh` (GW in each hour; the sum of the hours is GWh)."""
    c = ccc_curve_gw(weather_year, year)
    k = volume_twh * 1e3 / sum(c)
    return [k * x for x in c]


def case_curve_gw(route: str, year: int, case: str, weather_year: int, *, reading: demand.Reading) -> list[float]:
    """The case's hourly curve, GW (ruling C24, with C19's volumes). `whole`: the CCC's curve for `year` on the route's
    whole volume. `less_all`: the CCC's own printed 2025 curve of the same weather year, scaled to the case's volume
    (without the things, demand keeps today's shape). One part removed: `(1 − w)·whole(h) + w·less_all(h)`, `w` the
    part's share of the things' energy that year, on the volume basis. So in every hour the three parts add to
    `whole(h) − less_all(h)`. Each curve's sum is checked against the case's volume."""
    removed = demand.CASES[case]
    if not removed:
        curve = scaled_curve_gw(weather_year, year, demand.volume_case_twh(route, year, "whole", reading=reading))
    else:
        less_all = scaled_curve_gw(weather_year, BASE_SHAPE_YEAR,
                                   demand.volume_case_twh(route, year, "less_all", reading=reading))
        if len(removed) == len(demand.PARTS):
            curve = less_all
        else:
            (part,) = removed
            whole = case_curve_gw(route, year, "whole", weather_year, reading=reading)
            p = demand.parts_volume_twh(route, year, reading=reading)
            w = p[part] / demand.things_volume_twh(route, year, reading=reading)
            curve = [(1 - w) * x + w * y for x, y in zip(whole, less_all)]
    if min(curve) < 0:
        raise ValueError(f"route {route} {case} {year} weather {weather_year}: the curve goes below nothing "
                         f"({min(curve)} GW) in hour {curve.index(min(curve)) + 1}")
    want = demand.volume_case_twh(route, year, case, reading=reading) * 1e3
    if abs(sum(curve) - want) > 1e-9 * want:
        raise ValueError(f"route {route} {case} {year} weather {weather_year}: curve sum {sum(curve)} GWh is not "
                         f"the case's volume {want} GWh")
    return curve


def check_less_all_peak_design_2_8(year: int, weather_year: int = 2012, *, reading: demand.Reading) -> float:
    """A check only (C24): route a's `less_all` peak by the design's first rule (2.8): the whole curve's peak less
    each part's peak, heat and road by FES 2025's ratios on the volume-basis energy, rest by its energy share."""
    whole = case_curve_gw("a", year, "whole", weather_year, reading=reading)
    p = demand.parts_volume_twh("a", year, reading=reading)
    return max(whole) - sum(part_peak_gw(x, p[x], year, whole) for x in demand.PARTS)


@lru_cache(maxsize=None)
def _fes() -> tuple[tuple, dict]:
    rows = workbook_cache.sheet_rows(checked(FES), FES_SHEET)
    head = [i for i, r in enumerate(rows) if "Data item" in r and "Pathway" in r]
    if len(head) != 1:
        raise ValueError(f"{FES} {FES_SHEET}: header row found {len(head)} times")
    h = rows[head[0]]
    col = {name: h.index(name) for name in ("Data item", "Unit", "Pathway", "Peak/ Annual/ Minimum")}
    years = {c: v for c, v in enumerate(h) if isinstance(v, int)}
    out: dict = {}
    for r in rows[head[0] + 1:]:
        item, path = r[col["Data item"]], r[col["Pathway"]]
        if item is None or path is None:
            continue
        key = (item, path)
        if key in out:
            raise ValueError(f"{FES} {FES_SHEET}: {key} printed twice")
        out[key] = {"unit": r[col["Unit"]], **{y: r[c] for c, y in years.items()}}
    return h, out


def fes_pathway() -> str:
    """The FES 2025 pathway whose 2050 "GBFES System Demand: Total" is nearest the CCC's 2050 final demand."""
    _, rows = _fes()
    target = demand.ccc_final_twh(2050, demand.PATHWAY) * 1e3                      # GWh
    cands = {p: v[2050] for (item, p), v in rows.items() if item == FES_TOTAL and v.get(2050) is not None}
    if any(rows[(FES_TOTAL, p)]["unit"] != "GWh" for p in cands):
        raise ValueError(f"{FES_TOTAL}: unit not GWh")
    return min(cands, key=lambda p: abs(cands[p] - target))


def fes_peak_ratio(part: str, year: int) -> float:
    """GW at peak per GWh a year, FES 2025, the chosen pathway, for heat or road."""
    _, rows = _fes()
    p = fes_pathway()
    peaks, energies = FES_PEAK_ROWS[part]
    for item in peaks + energies:
        unit = rows[(item, p)]["unit"]
        if unit != ("GW" if item in peaks else "GWh"):
            raise ValueError(f"{item}: unit {unit!r}")
    return sum(rows[(i, p)][year] for i in peaks) / sum(rows[(i, p)][year] for i in energies)


def part_peak_gw(part: str, energy_twh: float, year: int, curve_gw: list[float] | None = None) -> float:
    """The part's peak (2.8): its energy times FES's ratio for heat and road; for rest, its energy's share of the
    curve's energy times the curve's peak (`curve_gw` required)."""
    if part == "rest":
        if curve_gw is None:
            raise ValueError("rest's peak needs the curve it is taken from")
        return max(curve_gw) * energy_twh * 1e3 / sum(curve_gw)
    return energy_twh * 1e3 * fes_peak_ratio(part, year)
