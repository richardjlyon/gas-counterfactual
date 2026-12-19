"""The route's demand for electricity, its parts and the cases (forward-spec.md 2.1 to 2.6; rulings C3, C7).

Route `a` (the route in law). Its demand in year y is the CCC baseline's final demand (full dataset, sheet
`Economy-wide data`, "Energy: final demand electricity", scenario "Baseline") plus the parts policy adds (2.2). The
parts (2.4) are the Balanced Pathway less the Baseline, subsector by subsector, on "Energy: gross demand electricity"
(sheet `Subsector-level data`, the only electricity demand printed below sector level); only a subsector above its
baseline in a year adds to a part [A]. The provisional table of 2.4:

- heat: Residential buildings | Heat in existing homes, Heat in new homes;
- road: Surface transport | Car, Van, HGV, Bus, Motorcycle;
- rest: every other subsector with a positive difference.

The plan's scaling (2.2) as ruling C3 has it: the CCC prints no count of new homes with heat pumps by year (its
method: "Heat in new homes is modelled using a top-down approach"; `M11` holds existing homes only; chart 7.2.4
"shows the share of existing homes that are heated by a heat pump"; the full dataset's only "Heat in new build"
variables are emissions, electricity, gas and capital cost). So there is no matching quantity and the heat part stays
the CCC's (`HEAT_PUMP_SCALING = None`); the plan's Table 8 figures are printed beside as a check (`plan_table_8`).
The road part stays the CCC's by 2.2 itself. So no part is scaled.

Five cases per route (2.5): `whole`, `less_heat`, `less_road`, `less_rest`, `less_all`; `D_case = D − parts removed`.

Case b (2.6; rulings C20, C7): `D_b(y)` is the straight line from the CCC Balanced Pathway's 2025 final demand (C20)
to FIRES's 2050 figure (`fires_2050_twh`, 580); its things' electricity is `D_b(y)` less the CCC baseline's final
demand, split in the proportions of FIRES's Figure 1.14 over its seven uses, distribution losses left out
(`fires_shares`, C7). Its five cases as route a's.

Volume (2.3), by the things' starting point, a named input with no default (C43): `whole_2025` (C19),
`V_case(y) = V_2025 × D_case(y) / D(2025)`, `D(2025)` the route's **whole** demand in 2025 in every case, so a part on
the volume basis is its TWh times `V_2025 / D(2025)`; `as_written` (2.3 to the letter), `V_case(y) = V_2025 ×
D_case(y) / D_case(2025)`, each case over its own 2025 demand, a part on the volume basis then the whole case's volume
less the case without it (2.8's "the year's energy falls by the part's energy"). The UK's growth is applied to Great
Britain [A].
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

from gascf import workbook_cache
from gascf.forward import run_s43
from gascf.forward.sources import ROOT, checked

CCC_DATASET = "data/raw/forward/ccc_7cb/The-Seventh-Carbon-Budget-full-dataset.xlsx"
PLAN_TEXT = "data/raw/forward/desnz_cbgdp/desnz-2025-10-carbon-budget-growth-delivery-plan.txt"
FIRES_TEXT = "data/raw/forward/ukfires/ukfires-2019-11-absolute-zero.txt"
FIRES_FIGURE = ROOT / "reference/forward/fires_figure_1_14.json"

BASELINE, PATHWAY, UK = "Baseline", "Balanced Pathway", "United Kingdom"
FINAL = "Energy: final demand electricity"
GROSS = "Energy: gross demand electricity"
ECONOMY_HEADER = ("scenario", "country", "variable", "variable_unit", "year", "value")
SUBSECTOR_HEADER = ("scenario", "country", "sector", "subsector", "variable", "variable_unit", "year", "value")

PART_SUBSECTORS = {
    "heat": {("Residential buildings", "Heat in existing homes"), ("Residential buildings", "Heat in new homes")},
    "road": {("Surface transport", s) for s in ("Car", "Van", "HGV", "Bus", "Motorcycle")},
}
PARTS = ("heat", "road", "rest")
CASES = {"whole": (), "less_heat": ("heat",), "less_road": ("road",), "less_rest": ("rest",),
         "less_all": ("heat", "road", "rest")}

# Ruling C3: no matching quantity, so no part is scaled by the plan (`Reading.heat_plan` "off"; C44 builds "on").
HEAT_PUMP_SCALING = None

# The three open readings of the demand (rulings C43, C44, C45), each a named input of every run with no default.
THINGS_STARTS = ("whole_2025", "as_written")             # C43: C19's volume rule, or 2.3 to the letter
HEAT_PLANS = ("off", "on")                                # C44: the heat part the CCC's (C3), or scaled by 2.2
ROUTE_DEMANDS = ("increases_only", "route_at_pathway", "net")   # C45


@dataclass(frozen=True)
class Reading:
    """How the demand is read: the things' starting point (C43), the plan's scaling of heat (C44) and the route's
    demand (C45). No default for any."""
    things_start: str
    heat_plan: str
    route_demand: str

    def __post_init__(self):
        for name, allowed in (("things_start", THINGS_STARTS), ("heat_plan", HEAT_PLANS),
                              ("route_demand", ROUTE_DEMANDS)):
            if getattr(self, name) not in allowed:
                raise ValueError(f"{name} {getattr(self, name)!r}: one of {allowed}, no default")

    def as_dict(self) -> dict:
        return {"things_start": self.things_start, "heat_plan": self.heat_plan, "route_demand": self.route_demand}


# What the figures file will need for each quantity (stage 4 writes the keys; lessons log 49: printed words are
# checked like numbers). Units, plain-words labels, and basis.
QUANTITIES = {
    "demand_twh": {"unit": "TWh", "basis": "modelled",                 # its label by the reading in force: `labels`
                   "label": "Electricity used in the year across the UK, by the case's route, less any part the case "
                            "removes"},
    "part.heat_twh": {"unit": "TWh", "basis": "modelled",
                      "label": "Electricity the route adds for heating homes, existing and new (all electric heat, "
                               "not heat pumps alone): the CCC's Balanced Pathway less its baseline, where above it"},
    "part.road_twh": {"unit": "TWh", "basis": "modelled",
                      "label": "Electricity the route adds for cars, vans, lorries, buses and motorcycles: the CCC's "
                               "Balanced Pathway less its baseline, where above it"},
    "part.rest_twh": {"unit": "TWh", "basis": "modelled",
                      "label": "Electricity the route adds for every other use (industry, offices and public "
                               "buildings, rail, shipping, flying, removals and fuel supply): the CCC's Balanced "
                               "Pathway less its baseline, subsector by subsector, where above it"},
    "check.plan_heat_pumps": {"unit": "million installations", "basis": "measured",
                              "label": "The government's plan, cumulative heat pumps installed in homes (its Table 8, "
                                       "'illustrative and should not be interpreted as government targets'), printed "
                                       "beside; whether it scales the heat part is said in the words for the reading "
                                       "in force"},
    "check.plan_generation": {"unit": "TWh", "basis": "measured",
                              "label": "The government's plan, electricity generation (its Table 8, net of imports, "
                                       "exports and storage), printed beside as a check, not used"},
    "check.gross_final_gap": {"unit": "TWh", "basis": "measured",
                              "label": "The CCC's Balanced Pathway gross demand for electricity less its final demand: "
                                       "the parts are counted on gross demand, the route's total on final demand"},
    "check.decreases_twh": {"unit": "TWh", "basis": "measured",
                            "label": "The electricity the CCC's Balanced Pathway uses below its baseline, summed over "
                                     "every subsector where it is below (a negative figure, UK): left out of the "
                                     "things, which are the increases"},
    "check.route_demand": {"unit": "TWh", "basis": "modelled",
                           "label": "Route a's whole demand for electricity beside the CCC Balanced Pathway's own "
                                    "final and gross demand for the same year (UK)"},
    "b.demand_2050_twh": {"unit": "TWh", "basis": "measured",
                          "label": "UK FIRES's 2050 figure: 'the UK can be expected to generate around 580 TWh of "
                                   "electricity without emissions'"},
    "b.share": {"unit": "share", "basis": "estimated",
                "label": "Case b's split of its things' electricity, in the proportions of UK FIRES's Figure 1.14 "
                         "over its seven uses, distribution losses left out (each use carries its share of them); "
                         "FIRES's 'Electric motor' is all motion, not road alone"},
}


def _check_header(rows, want, sheet):
    if tuple(rows[0][:len(want)]) != want:
        raise ValueError(f"{CCC_DATASET} {sheet}: header {rows[0]!r}, expected {want!r}")


@lru_cache(maxsize=None)
def _economy() -> dict:
    rows = workbook_cache.sheet_rows(checked(CCC_DATASET), "Economy-wide data")
    _check_header(rows, ECONOMY_HEADER, "Economy-wide data")
    out: dict = {}
    for sc, country, var, unit, year, value in (r[:6] for r in rows[1:]):
        if country == UK and var in (FINAL, GROSS):
            if unit != "TWh":
                raise ValueError(f"{var}: unit {unit!r}")
            out.setdefault((sc, var), {})[year] = value
    return out


@lru_cache(maxsize=None)
def _subsectors() -> dict:
    rows = workbook_cache.sheet_rows(checked(CCC_DATASET), "Subsector-level data")
    _check_header(rows, SUBSECTOR_HEADER, "Subsector-level data")
    out: dict = {}
    for sc, country, sector, sub, var, unit, year, value in (r[:8] for r in rows[1:]):
        if country == UK and var == GROSS and sc in (BASELINE, PATHWAY):
            if unit != "TWh":
                raise ValueError(f"{var}: unit {unit!r}")
            out.setdefault((sector, sub), {}).setdefault(sc, {})[year] = value
    return out


def ccc_final_twh(year: int, scenario: str = BASELINE) -> float:
    """The CCC's "Energy: final demand electricity", UK, TWh (KeyError for a year it does not print)."""
    return _economy()[(scenario, FINAL)][year]


def _part_of(key) -> str:
    for part, subs in PART_SUBSECTORS.items():
        if key in subs:
            return part
    return "rest"


def _differences(year: int) -> list[float]:
    return [sc.get(PATHWAY, {}).get(year, 0.0) - sc.get(BASELINE, {}).get(year, 0.0) for sc in _subsectors().values()]


def parts_twh(year: int) -> dict[str, float]:
    """{heat, road, rest}: the positive differences (Balanced Pathway less Baseline) by subsector, TWh (2.4)."""
    out = {p: 0.0 for p in PARTS}
    for key, sc in _subsectors().items():
        diff = sc.get(PATHWAY, {}).get(year, 0.0) - sc.get(BASELINE, {}).get(year, 0.0)
        if diff > 0:
            out[_part_of(key)] += diff
    return out


def decreases_twh(year: int) -> float:
    """The decreases: the differences (Balanced Pathway less Baseline) of every subsector below its baseline, summed,
    UK TWh (a negative figure). 2.4 leaves them out of the parts (C45)."""
    return sum(d for d in _differences(year) if d < 0)


M11_FILE = "data/raw/forward/ccc_7cb/The-Seventh-Carbon-Budget-methodology-accompanying-data-v2-2025.xlsx"
M11_HEADER_ROW = 5
HEAT_PUMP_WORDS = ("ASHP", "GSHP")          # measures naming a heat pump: ASHP, GSHP, the hybrids, communal ASHP
PLAN_LAST_YEAR = 2037                       # "our plans to the end of Carbon Budget 6 in 2037" (2.2)


@lru_cache(maxsize=None)
def ccc_heat_pumps_cumulative() -> dict[int, float]:
    """2.2's matching quantity: the sum of `M11`'s "Cumulative deployment" rows whose measure names a heat pump and whose
    "Baseline emissions source" (the existing heating) is not one, four nations, by year."""
    rows = workbook_cache.sheet_rows(checked(M11_FILE), "M11")
    h = list(rows[M11_HEADER_ROW - 1])
    want = ("Measure", "Baseline emissions source", "Variable", "Country")
    if any(w not in h for w in want):
        raise ValueError(f"{M11_FILE} M11 row {M11_HEADER_ROW}: header {h!r}")
    col = {w: h.index(w) for w in want}
    years = {c: y for c, y in enumerate(h) if isinstance(y, int)}
    out = {y: 0.0 for y in years.values()}
    for r in rows[M11_HEADER_ROW:]:
        m, base = r[col["Measure"]], r[col["Baseline emissions source"]]
        if r[col["Variable"]] != "Cumulative deployment" or m is None:
            continue
        if any(w in m for w in HEAT_PUMP_WORDS) and base not in HEAT_PUMP_WORDS:
            for c, y in years.items():
                out[y] += r[c] or 0
    return out


def plan_heat_pumps_million(year: int) -> float:
    """The plan's Table 8 count, its printed years joined by straight lines (2.2)."""
    pts = sorted(plan_table_8()["heat_pumps_million"].items())
    for (y0, v0), (y1, v1) in zip(pts, pts[1:]):
        if y0 <= year <= y1:
            return v0 + (v1 - v0) * (year - y0) / (y1 - y0)
    raise KeyError(year)


def heat_plan_ratio(year: int) -> float:
    """C44, design 2.2 as written: the ratio of heat pumps added since 2025, the plan's over the CCC's,
    `(plan(y) − plan(2025)) / (CCC(y) − CCC(2025))`, the plan's printed years (2025, 2030, 2035) joined by straight
    lines and the CCC's own count each year; the last printed year's ratio held to 2037; from 2038 the CCC's (1). In
    2025 nothing is added on either side and the heat part is the CCC's (1). 2026 to 2029, where both additions are
    small, take the same rule (the plainest reading: the plan's line over the CCC's own yearly count)."""
    if year <= 2025 or year > PLAN_LAST_YEAR:
        return 1.0
    last = max(plan_table_8()["heat_pumps_million"])
    y = min(year, last)
    ccc = ccc_heat_pumps_cumulative()
    return ((plan_heat_pumps_million(y) - plan_heat_pumps_million(2025))
            / ((ccc[y] - ccc[2025]) / 1e6))


def route_a_parts_twh(year: int, *, reading: "Reading") -> dict[str, float]:
    """Route a's parts, UK TWh: the increases by subsector (2.4), under every reading of the route's demand (C45);
    under the plan's scaling of heat `on` (C44), the heat part times `heat_plan_ratio`."""
    p = parts_twh(year)
    if reading.heat_plan == "on":
        p["heat"] *= heat_plan_ratio(year)
    return p


def route_a_demand_twh(year: int, case: str, *, reading: "Reading") -> float:
    """Route a's demand in `year` for `case`, UK TWh, by the route's demand (C45):
    - `increases_only` (the design's 2.2 and 2.4): whole = the baseline's final demand + the increases; a case less
      the parts it removes; without the things, the baseline;
    - `route_at_pathway`: whole = the baseline + the increases + the decreases (the pathway's own); a case less the
      parts it removes, so without the things = the whole less the increases;
    - `net`: whole as `route_at_pathway`; a case with one part removed less that part; without the things, the
      baseline (the things are then the increases less the decreases)."""
    removed = CASES[case]
    base = ccc_final_twh(year, BASELINE)
    parts = route_a_parts_twh(year, reading=reading)
    if reading.route_demand == "increases_only":
        return base + sum(v for p, v in parts.items() if p not in removed)
    if reading.route_demand == "net" and len(removed) == len(PARTS):
        return base
    return base + decreases_twh(year) + sum(v for p, v in parts.items() if p not in removed)


def route_demand_against_ccc(year: int, *, reading: "Reading") -> dict[str, float]:
    """A check (C45): route a's whole demand beside the CCC Balanced Pathway's own final and gross demand, UK TWh."""
    e = _economy()
    return {"route_a_twh": route_a_demand_twh(year, "whole", reading=reading),
            "ccc_final_twh": e[(PATHWAY, FINAL)][year], "ccc_gross_twh": e[(PATHWAY, GROSS)][year]}


def gross_final_gap_twh(year: int) -> float:
    """The CCC Balanced Pathway's gross less final demand for electricity, TWh (weak point 11; a check)."""
    e = _economy()
    return e[(PATHWAY, GROSS)][year] - e[(PATHWAY, FINAL)][year]


def volume_twh(year: int, demand_twh: float, demand_2025_twh: float) -> float:
    """2.3: `V(y) = V_2025 × D(y) / D(2025)`, V_2025 v4-s43's 2025 volume (GB), given the year's demand and the
    route's whole 2025 demand (C19)."""
    return run_s43.volume_2025_twh() * demand_twh / demand_2025_twh


def route_a_volume_whole_twh(year: int, *, reading: "Reading") -> float:
    """Route a's `whole` volume by 2.3; joins v4-s43's 2025 exactly."""
    return volume_twh(year, route_a_demand_twh(year, "whole", reading=reading),
                      route_a_demand_twh(2025, "whole", reading=reading))


# -- the plan's Table 8 (2.2; C3): check quantities

_NUM = r"(\d+(?:\.\d+)?)"


@lru_cache(maxsize=None)
def plan_table_8() -> dict[str, dict[int, float]]:
    """Table 8's "Electricity generation" (TWh) and "Cumulative heat pumps installed domestically" (million
    installations), by printed year, read from the delivery plan's text copy."""
    lines = checked(PLAN_TEXT).read_text(encoding="utf-8").splitlines()
    t8 = [i for i, ln in enumerate(lines) if ln.strip() == "Table 8: Sector deployment assumptions"]
    if len(t8) != 1:
        raise ValueError(f"{PLAN_TEXT}: 'Table 8: Sector deployment assumptions' found {len(t8)} times")
    body = lines[t8[0]:t8[0] + 60]
    head = [ln for ln in body if "Deployment assumption" in ln and "Unit" in ln]
    years = [int(y) for y in re.findall(r"\b(20\d\d)\b", head[0])]

    def row(i: int) -> list[float]:
        m = re.search(r"\s".join([_NUM] * len(years)) + r"\s*$", re.sub(r"\s+", " ", body[i]).strip())
        if not m:
            raise ValueError(f"{PLAN_TEXT}: no {len(years)} numbers on {body[i]!r}")
        return [float(v) for v in m.groups()]

    gen = [i for i, ln in enumerate(body) if re.search(r"\bElectricity generation a\b", ln) and "TWh" in ln]
    hp = [i for i, ln in enumerate(body) if "Cumulative heat pumps installed" in ln]
    if len(gen) != 1 or len(hp) != 1 or "domestically" not in body[hp[0] + 2] \
            or "installations" not in body[hp[0] + 2]:
        raise ValueError(f"{PLAN_TEXT}: Table 8's rows are not where they were (layout moved)")
    return {"generation_twh": dict(zip(years, row(gen[0]))), "heat_pumps_million": dict(zip(years, row(hp[0] + 1)))}


# -- case b: FIRES (2.6; C7)

@lru_cache(maxsize=None)
def _fires_lines() -> tuple[str, ...]:
    return tuple(checked(FIRES_TEXT).read_text(encoding="utf-8").splitlines())


def fires_2050_twh() -> int:
    """"by 2050, the UK can be expected to generate around 580 TWh of electricity without emissions" (printed p. 11)."""
    lines = _fires_lines()
    hits = [i for i, ln in enumerate(lines) if re.search(r"the UK can be expected to generate around (\d+)\s*$", ln)]
    if len(hits) != 1 or not lines[hits[0] + 1].rstrip().endswith("TWh of electricity without emissions. This is the figure"):
        raise ValueError(f"{FIRES_TEXT}: the 2050 supply sentence is not where it was")
    return int(re.search(r"around (\d+)\s*$", lines[hits[0]]).group(1))


@lru_cache(maxsize=None)
def fires_figure_1_14() -> dict[str, int]:
    """Figure 1.14's flows, TWh, from `reference/forward/fires_figure_1_14.json`, each number checked against the
    text copy's figure block, the four large flows against their label on the same line, and the sum against the
    text's "960 TWh"."""
    fig = json.loads(FIRES_FIGURE.read_text(encoding="utf-8"))
    flows = fig["flows_twh"]
    lines = _fires_lines()
    start = [i for i, ln in enumerate(lines) if "Figure 1.14: UK requirement to electrify today" in ln]
    if len(start) != 1:
        raise ValueError(f"{FIRES_TEXT}: Figure 1.14's title found {len(start)} times")
    block = lines[start[0]:start[0] + 25]
    text = "\n".join(block)
    for label, v in flows.items():
        if not re.search(rf"\b{v} TWh\b", text) or label not in text:
            raise ValueError(f"Figure 1.14: {v} TWh or {label!r} not in the text's figure block")
    for label in fig["tied_in_text"]:
        if not any(re.search(rf"\b{flows[label]} TWh\s+{re.escape(label)}\b", ln) for ln in block):
            raise ValueError(f"Figure 1.14: {flows[label]} TWh is not on {label!r}'s line")
    total = sum(flows.values())
    if not any(f"need {total} TWh" in ln for ln in lines):
        raise ValueError(f"Figure 1.14: the flows add to {total}, not the text's figure")
    return dict(flows)


def fires_shares(losses_in_rest: bool = False) -> dict[str, float]:
    """C7: heat, road and rest as shares of FIRES's seven uses (883 TWh), distribution losses left out; with
    `losses_in_rest`, the reading with losses in rest (over 960 TWh), printed beside."""
    fig = json.loads(FIRES_FIGURE.read_text(encoding="utf-8"))
    flows, parts = fires_figure_1_14(), fig["parts"]
    sums = {p: sum(flows[f] for f in parts[p]) for p in PARTS}
    if losses_in_rest:
        sums["rest"] += sum(flows[f] for f in parts["not_a_use"])
    total = sum(sums.values())
    return {p: sums[p] / total for p in PARTS}


# -- every route through one door (C19, C20)

ROUTES = ("a", "b")


def case_b_whole_twh(year: int) -> float:
    """C20: the straight line from the Balanced Pathway's 2025 final demand to FIRES's 580 TWh in 2050."""
    start, end = ccc_final_twh(2025, PATHWAY), fires_2050_twh()
    if year == 2050:
        return float(end) if end == int(end) else end
    if not 2025 <= year <= 2050:
        raise KeyError(year)
    return start + (end - start) * (year - 2025) / (2050 - 2025)


def parts_twh_route(route: str, year: int, *, reading: Reading) -> dict[str, float]:
    """The route's parts, UK TWh: route a by 2.4; route b its things (the line less the CCC baseline's final demand)
    split by C7's shares."""
    if route == "a":
        return route_a_parts_twh(year, reading=reading)
    if route == "b":
        things = case_b_whole_twh(year) - ccc_final_twh(year, BASELINE)
        return {p: things * s for p, s in fires_shares().items()}
    raise KeyError(route)


def demand_twh(route: str, year: int, case: str, *, reading: Reading) -> float:
    """The route's demand for `case`, UK TWh: the whole less the parts the case removes (2.5)."""
    removed = CASES[case]
    if route == "a":
        return route_a_demand_twh(year, case, reading=reading)
    whole = case_b_whole_twh(year)
    if not removed:
        return whole
    p = parts_twh_route(route, year, reading=reading)
    return whole - sum(p[x] for x in removed)


def volume_factor(route: str, *, reading: Reading) -> float:
    """C19: `V_2025 / D(2025)`, the route's whole 2025 demand."""
    return run_s43.volume_2025_twh() / demand_twh(route, 2025, "whole", reading=reading)


def volume_case_twh(route: str, year: int, case: str, *, reading: Reading) -> float:
    """A case's volume, Great Britain, TWh. The things' starting point (C43): `whole_2025` (C19),
    `V_case(y) = V_2025 × D_case(y) / D(2025)` with `D(2025)` the route's whole 2025 demand in every case; `as_written`
    (design 2.3 to the letter), `V_case(y) = V_2025 × D_case(y) / D_case(2025)`, each case over its own 2025 demand,
    so every case's 2025 volume is v4-s43's."""
    if year == 2025 and (case == "whole" or reading.things_start == "as_written"):
        return run_s43.volume_2025_twh()                 # the join, exact (not V/D x D to the last digit)
    if reading.things_start == "whole_2025":
        v = volume_factor(route, reading=reading) * demand_twh(route, year, case, reading=reading)
    else:
        v = (run_s43.volume_2025_twh() * demand_twh(route, year, case, reading=reading)
             / demand_twh(route, 2025, case, reading=reading))
    if v < 0:
        raise ValueError(f"route {route} {case} {year}: volume {v} TWh below zero")
    return v


def parts_volume_twh(route: str, year: int, *, reading: Reading) -> dict[str, float]:
    """The route's parts on the volume basis. Under `whole_2025` (C19) each part's TWh × `V_2025 / D(2025)`. Under
    `as_written` no one factor turns a part's UK TWh into Great Britain's volume, so a part is measured as design 2.8
    measures it, "the year's energy falls by the part's energy": the whole case's volume less the case without it.
    (The two agree under `whole_2025`, to the last digits.)"""
    if reading.things_start == "whole_2025":
        k = volume_factor(route, reading=reading)
        return {p: v * k for p, v in parts_twh_route(route, year, reading=reading).items()}
    whole = volume_case_twh(route, year, "whole", reading=reading)
    return {p: whole - volume_case_twh(route, year, f"less_{p}", reading=reading) for p in PARTS}


def things_volume_twh(route: str, year: int, *, reading: Reading) -> float:
    """The things' electricity on the volume basis: the whole case's volume less `less_all`'s (for C24's `w`). Under
    `whole_2025` with the parts adding to it, the three parts summed (the figure as built, to the last digit)."""
    if reading.things_start == "whole_2025" and (route == "b" or reading.route_demand != "net"):
        return sum(parts_volume_twh(route, year, reading=reading).values())
    return (volume_case_twh(route, year, "whole", reading=reading)
            - volume_case_twh(route, year, "less_all", reading=reading))


def case_b_start_words(*, reading: Reading) -> str:
    """C20: the words for where case b's line starts, with the three candidates and their sizes, from the values read."""
    bp, base = ccc_final_twh(2025, PATHWAY), ccc_final_twh(2025, BASELINE)
    ra = route_a_demand_twh(2025, "whole", reading=reading)
    start = (f"Case b's demand runs in a straight line from the CCC Balanced Pathway's final demand for 2025, "
             f"{bp:.1f} TWh, to UK FIRES's {fires_2050_twh()} TWh in 2050. ")
    if reading.route_demand == "increases_only":
        other = (f"The other figures it could start from: the CCC baseline's final demand for 2025, {base:.1f} TWh, "
                 f"and route a's own 2025 demand, {ra:.1f} TWh (the baseline's final demand plus the parts on gross "
                 f"demand, not a final demand the CCC prints); 2050 is {fires_2050_twh()} TWh under each. ")
    else:                       # the route at the Pathway's own demand: route a's 2025 is the Pathway's, case b's start
        other = (f"The other figure it could start from: the CCC baseline's final demand for 2025, {base:.1f} TWh; "
                 f"route a's own 2025 demand is the Balanced Pathway's, the same {ra:.1f} TWh; 2050 is "
                 f"{fires_2050_twh()} TWh under each. ")
    return start + other + "The hourly shape is the CCC's, as for route a."


QUANTITIES["b.demand_twh"] = {"unit": "TWh", "basis": "estimated",
                              "label": "Electricity used in the year across the UK in case b (UK FIRES): a straight "
                                       "line from the CCC Balanced Pathway's 2025 final demand to FIRES's 2050 figure, "
                                       "less any part the case removes (the printed words for where case b "
                                       "starts give the other figures it could start from)"}
QUANTITIES["volume_twh"] = {"unit": "TWh", "basis": "modelled",
                            "label": "Electricity the normal system supplies in Great Britain in the year, the case's "
                                     "demand grown from Report No. 1's 2025 volume (the UK's growth applied to Great "
                                     "Britain)"}


# The label of every `demand_twh` key follows the reading of the route's demand (C45), as route a's words do; case
# b's runs carry the same key, so it says case b's demand too (unchanged by the reading).
_ROUTE_A_DEMAND = {
    "increases_only": "route a, the Climate Change Committee's baseline final demand plus the parts its Balanced "
                      "Pathway adds",
    "route_at_pathway": "route a, the CCC Balanced Pathway's own demand, its baseline final demand plus what the "
                        "pathway adds less what it saves, subsector by subsector",
    "net": "route a, the CCC Balanced Pathway's own demand, its baseline final demand plus what the pathway adds less "
           "what it saves, subsector by subsector",
}
_LESS_ANY = {"increases_only": "less any part the case removes", "route_at_pathway": "less any part the case removes",
             "net": "less any part the case removes (without all three, the CCC's baseline)"}


def labels(*, reading: Reading) -> dict:
    """The labels of this module's quantities as printed under `reading`."""
    out = {k: dict(v) for k, v in QUANTITIES.items()}
    out["demand_twh"]["label"] = (
        f"Electricity used in the year across the UK, by the case's route: {_ROUTE_A_DEMAND[reading.route_demand]}; "
        f"case b, a straight line from the CCC Balanced Pathway's 2025 final demand to UK FIRES's 2050 figure; "
        f"{_LESS_ANY[reading.route_demand]}")
    return out


def _two_factors_words(reading: Reading) -> str:
    """Weak point 32: how the two routes' systems without the things turn into volume for Great Britain, one sentence
    for each pair of the things' start (C43) and the route's demand (C45), its figures read."""
    la, lb = (volume_case_twh(r, 2050, "less_all", reading=reading) for r in ("a", "b"))
    if reading.things_start == "whole_2025" and reading.route_demand == "increases_only":
        return (f"Where each case is grown from the route's whole 2025 demand and the route's demand is the baseline "
                f"plus the increases only, the two routes turn the same baseline demand into two volumes for Great "
                f"Britain, since their 2025 demands differ: case b's system without the things is "
                f"{(lb / la - 1) * 100:.1f}% larger than route a's, {lb - la:.2f} TWh in 2050.")
    if reading.things_start == "whole_2025":
        head = (f"Each case is grown from the route's whole 2025 demand, and the two routes' whole demands in 2025 are "
                f"the same, the Balanced Pathway's {demand_twh('a', 2025, 'whole', reading=reading):.1f} TWh, so one "
                f"factor turns demand into volume for Great Britain on both")
    else:
        head = ("Each case is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case joins 2025 "
                "exactly")
    if reading.route_demand != "route_at_pathway":     # both routes' system without the things is the CCC baseline
        return f"{head}; the two routes' systems without the things are both the CCC's baseline, so they are one " \
               f"volume for Great Britain."
    da, db = (demand_twh(r, 2050, "less_all", reading=reading) for r in ("a", "b"))
    how = ("in proportion to their demands" if reading.things_start == "whole_2025"
           else "each grown from 2025's volume by its own growth")
    return (f"{head}; the two routes' systems without the things differ: route a's keeps the Balanced Pathway's "
            f"decreases, case b's is the CCC's baseline, {da:.1f} against {db:.1f} TWh in 2050 across the UK, and, "
            f"{how}, {la:.1f} against {lb:.1f} TWh for Great Britain.")


def reading_words(*, reading: Reading) -> dict[str, str]:
    """The printed words for the three readings of the demand in force (C43, C44, C45), each a sentence fit to print,
    its figures read from the sources."""
    if reading.things_start == "whole_2025":
        ts = ("Each case's electricity is grown from Report No. 1's 2025 volume by the route's whole demand in 2025, so "
              "the electricity the things already used in 2025 counts as the things' in every later year.")
    else:
        ts = ("Each case's electricity is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case "
              "starts from 2025 as it was and the things are only what is added after 2025.")
    if reading.heat_plan == "on":
        r30, r35 = heat_plan_ratio(2030), heat_plan_ratio(2035)
        hp = (f"The heat part is scaled to the government's plan: by the plan's heat pumps added since 2025 over the "
              f"CCC's own count of heat pumps added to existing homes since 2025, {r30:.2f} times in 2030 and "
              f"{r35:.2f} in 2035, the plan's printed years joined by straight lines and the CCC's count taken year "
              f"by year (the same rule in 2026 to 2029, where both are small: {heat_plan_ratio(2026):.2f} in 2026), "
              f"2035's held to 2037, the CCC's own from 2038.")
    else:
        hp = ("The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only "
              "and the plan does not say whether its count includes new homes, so the two may not be alike; the "
              "plan's figures are printed beside as a check.")
    rd = {"increases_only": ("The route's demand is the CCC baseline's plus the increases only: a use where the "
                             "Balanced Pathway is below its baseline stays at the baseline's level, so the route uses "
                             "more electricity than the Balanced Pathway itself."),
          "route_at_pathway": ("The route's demand is the Balanced Pathway's own (the baseline plus the increases "
                               "less the decreases); the things are the increases, counted in full, and the system "
                               "without them keeps the decreases."),
          "net": ("The route's demand is the Balanced Pathway's own (the baseline plus the increases less the "
                  "decreases); the system without the things is the baseline, so the things' electricity is the "
                  "increases less the decreases, and its split between heat, road and the rest is spread over that.")}
    dec = {y: -decreases_twh(y) for y in (2025, 2030, 2050)}
    sizes = f"{dec[2025]:.1f} TWh in 2025, {dec[2030]:.1f} in 2030 and {dec[2050]:.1f} in 2050 (UK)"
    wp = {"increases_only": (f"The parts take the increases only, subsector by subsector; the decreases, where the "
                             f"Balanced Pathway uses less than its baseline ({sizes}), stay in the route's demand, so "
                             f"the route's demand stands above the Balanced Pathway's own by that much and the things' "
                             f"electricity is larger than the CCC's own net figure: it raises the total, most in the "
                             f"early years. Gross parts are set against a final-demand total; commercial and public "
                             f"heat sit in the rest."),
          "route_at_pathway": (f"The parts take the increases, subsector by subsector; the route's demand is the "
                               f"Balanced Pathway's own, so the decreases ({sizes}) are in both runs and the system "
                               f"without the things keeps them: the things are counted in full, larger than the CCC's "
                               f"own net figure. Gross parts are set against a final-demand total; commercial and "
                               f"public heat sit in the rest."),
          "net": (f"The parts take the increases, subsector by subsector, but the things' electricity is the increases "
                  f"less the decreases ({sizes}), the CCC's own net figure; the split between heat, road and the rest "
                  f"spreads that smaller figure. Gross parts are set against a final-demand total; commercial and "
                  f"public heat sit in the rest.")}
    tf = _two_factors_words(reading)
    return {"fwd.words.reading.things_start": ts, "fwd.words.reading.heat_plan": hp,
            "fwd.words.reading.route_demand": rd[reading.route_demand],
            "fwd.words.weak.parts": wp[reading.route_demand], "fwd.words.weak.two_factors": tf}
