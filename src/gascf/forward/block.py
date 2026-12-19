"""The run-file block `forward` (forward-spec.md §10; rulings C13, C18, C29, C30, C31).

One block, registered with `export_v4` (`register_block("forward", export_block)`). It holds, for every run of the
first release (`runs.run_list`: 50), every year 2026 to 2050 and every quantity, the value; the things' electricity
(T1, T2) for each route and setting; the yearly cost after 2050 (S5: 2050's `cost.total`); the checks the stages give
(`fwd.check.*`, `fwd.join.*`); the printed words and each quantity's label, unit and basis; the conventions version
and each source file's sha256.

Five inputs of every run are fixed (C51; report-series ADR 0282): Sizewell B's closing year, the order the stations
run in, the things' starting point, the plan's scaling of heat and the route's demand. They are held in one input
file, `reference/forward/settled_inputs.json`, read by `settled_inputs`, which refuses a missing input or a value not
built (`BUILT`); the registered `export_block` builds from it, so an export needs nothing set by hand. `build` (and
`runs.run`) still take all five as named arguments with no default and record them in `meta`; every value in
`BUILT` stays built and tested.

Deterministic: every dict is written in sorted key order, no set, no clock; floats are Python's own, as the rest of
the run file (export_v4 writes `json.dumps(indent=1)`). The block reads v4-s43's released run file (C13), never the
payload being built, so it changes nothing else in the run file.
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

from gascf import export_v4 as X
from gascf.forward import runs as R

ROOT = Path(__file__).resolve().parents[3]
SETTLED_INPUTS = ROOT / "reference/forward/settled_inputs.json"


# The five inputs of every run and the values built for each.
BUILT = {"sizewell_b_close": R.SIZEWELL_B_YEARS, "order": R.ORDERS, "things_start": R.D.THINGS_STARTS,
         "heat_plan": R.D.HEAT_PLANS, "route_demand": R.D.ROUTE_DEMANDS}


class SettledInputRefused(ValueError):
    pass


def settled_inputs(path: Path = SETTLED_INPUTS) -> dict:
    """The five fixed inputs of every run, read from their file; a missing input, or a value that is not one of the
    values built, is refused."""
    held = json.loads(Path(path).read_text())["inputs"]
    out = {}
    for name, allowed in BUILT.items():
        if name not in held:
            raise SettledInputRefused(f"{Path(path).name} holds no {name}: the forward model needs all five")
        v = held[name]["value"]
        if type(v) is not type(allowed[0]) or v not in allowed:
            raise SettledInputRefused(f"{Path(path).name}: {name} {v!r} is not one of the values built, "
                                      f"{', '.join(map(str, allowed))}")
        out[name] = v
    return out


def _sorted(x):
    if isinstance(x, dict):
        return {str(k): _sorted(x[k]) for k in sorted(x, key=lambda k: (str(type(k)), k))}
    if isinstance(x, (list, tuple)):
        return [_sorted(v) for v in x]
    if isinstance(x, (set, frozenset)):
        raise TypeError("a set in the forward block: not deterministic")
    if isinstance(x, float) and not math.isfinite(x):
        raise ValueError(f"a non-finite number in the forward block: {x}")
    return x


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def source_files() -> list[str]:
    """Every saved input the forward model reads: the forward sources in data/FETCH.tsv, the forward reference files,
    the pinned conventions copy with its versions.tsv, and v4-s43's released run file."""
    from gascf.forward import run_s43, sources
    rows = sorted(k for k in sources._fetch_rows() if k.startswith("data/raw/forward/"))
    ref = sorted(str(p.relative_to(ROOT)) for d in ("reference/forward", "reference/conventions")
                 for p in (ROOT / d).rglob("*") if p.is_file())
    from gascf.forward import kit, stations_share
    no1 = {kit.EGC2025_REL}                    # Report No. 1's files the forward model reads, pinned by No. 1 (A-S11)
    no1 |= set(stations_share.WORKBOOKS.values()) | {stations_share.CLOCK_EXPORT}      # aios-harness#310
    return sorted(set(rows) | set(ref) | no1 | {str(run_s43.RUN_FILE.relative_to(ROOT))})


def _real_runner(route, case, setting, **inputs):
    return R.run(route, case, setting, **inputs)


def _labels(reading, *, sizewell_b_close: int) -> dict:
    """Every quantity's label, unit and basis; demand's and nuclear output's labels as printed under the inputs the
    block is built on (the reading of the demand, Sizewell B's closing year)."""
    from gascf.forward import (backup, demand, dispatch, keep_close, kept, merit, networks, price_list, shape,
                               standard, stations)
    own = {demand: demand.labels(reading=reading), kept: kept.labels(sizewell_b_close=sizewell_b_close),
           networks: networks.labels()}
    out = {}
    for m in (R, demand, shape, standard, stations, dispatch, keep_close, kept, price_list, backup, merit, networks):
        for k, q in own.get(m, getattr(m, "QUANTITIES", {})).items():
            out.setdefault(k, q)
    return out


def words(reading) -> dict:
    """Every printed sentence: the stages' own and this block's (cases, settings, options, routes, the join)."""
    from gascf.forward import backup, demand, merit, networks, price_list, standard
    from gascf.forward import words as WD
    w = {}
    for pl in price_list.SETTINGS:
        for k, v in price_list.price_list(pl, merit.FIRST_YEAR).words.items():
            if k != "fwd.words.kit.rate":                   # the same in every price list: printed once, below
                w[k.replace("fwd.words.kit.", f"fwd.words.kit.{pl}.", 1)] = v
    w["fwd.words.kit.rate"] = price_list.price_list("central", merit.FIRST_YEAR).words["fwd.words.kit.rate"]
    w.update(backup.WORDS)
    w.update(merit.WORDS)
    w.update(networks.words())
    w["fwd.words.case_b.start"] = demand.case_b_start_words(reading=reading)
    w.update(demand.reading_words(reading=reading))
    w.update(_weak_words())
    w.update(WD.words(join_gw=standard.join_gw(), route_demand=reading.route_demand))
    from gascf.forward import j1
    w.update(j1.WORDS)
    return w


def _weak_words() -> dict:
    """The printed weak points of four readings of the build (rulings C41, C46, C48, C49), figures read."""
    from gascf.forward import kept
    sb_mw = kept.nuclear_open_mw(2035, sizewell_b_close=2055) - kept.nuclear_open_mw(2035, sizewell_b_close=2035)
    sb_twh = kept.nuclear_twh(2035, sizewell_b_close=2055) - kept.nuclear_twh(2035, sizewell_b_close=2035)
    return {
        "fwd.words.weak.new_block_mix": (
            "When every station runs cheapest first, the new plant is still sized, and its mix of combined-cycle, "
            "open-cycle and coal plant still chosen, on what the plant Britain has cannot meet, as if it ran only "
            "after the existing plant: the mix is chosen for a running pattern it no longer has. Direction unknown."),
        "fwd.words.weak.firm_credit_beis": (
            "Under the two settings that take the government's 2020 wider system costs, wind and solar keep the firm "
            "credit the central setting gives them while those costs are paid; the 2020 figures are measured against "
            "a nuclear plant, not against the fossil fleet, so the credit kept beside them may be too generous (not "
            "sized): in those two settings the normal system errs cheap."),
        "fwd.words.weak.sizewell_b_2035": (
            f"Sizewell B closes in 2035, read as closed from 1 January 2035, since no month is published "
            f"and the government's page has the new contract starting from 2035, the original closure date: "
            f"{sb_mw / 1e3:.3f} GW and about {sb_twh:.1f} TWh of nuclear output gone in 2035."),
        "fwd.words.weak.coal_cut_standard": (
            "Where kept coal's running is cut to hold it to its energy limit (when the plant Britain has runs first, "
            "from 2031), its whole capacity still counts for the reliability standard while its running is cut in "
            "every hour, the peak included, so the peak is provided for twice. It never binds when every station "
            "runs cheapest first."),
    }


def _numbers(x):
    """A test's result with its text fields left out (the order and the series are in the key's name and words)."""
    if isinstance(x, dict):
        return {k: _numbers(v) for k, v in x.items() if not isinstance(v, str)}
    return x


def run_level_checks(reading) -> dict:
    """The run-level checks the stages give (each read, never typed)."""
    from gascf.forward import demand, fuel, networks, shape, standard, stations
    t = {}
    t["join.sizing_peak_gw"] = standard.join_gw()
    parts = standard.sizing_join_parts()
    t["check.sizing_join"] = {p: parts[p] for p in standard.JOIN_PARTS}
    t["join.j2"] = standard.j2_results()
    t["check.networks_join_2025"] = networks.join_2025()
    t["check.networks_base_2025"] = {**networks.base_2025(),                                  # aios-harness#310
                                     "grid_onshore_share_gbp_m": networks.base_2025_grid_onshore_share()}
    from gascf.forward import stations_share
    t["check.stations_share_2025"] = {**stations_share.shares_2025(),                       # the cap's reading too
                                      "same_pounds": stations_share.same_pounds_2025()["share"]}
    t["check.ensf"] = {k: (list(v) if isinstance(v, tuple) else {a: list(b) for a, b in v.items()})
                       for k, v in networks.ensf_table_2().items()}
    p8 = demand.plan_table_8()
    t["check.plan_generation"] = dict(p8["generation_twh"])
    t["check.plan_heat_pumps"] = dict(p8["heat_pumps_million"])
    t["check.gross_final_gap"] = {y: demand.gross_final_gap_twh(y) for y in R.YEARS}
    t["check.decreases_twh"] = {y: demand.decreases_twh(y) for y in R.YEARS}
    rd = {y: demand.route_demand_against_ccc(y, reading=reading) for y in R.YEARS}
    t["check.route_demand"] = {k: {y: rd[y][k] for y in R.YEARS} for k in ("route_a_twh", "ccc_final_twh",
                                                                           "ccc_gross_twh")}
    t["check.less_all_peak_design_2_8"] = {y: shape.check_less_all_peak_design_2_8(y, reading=reading)
                                           for y in R.YEARS}
    t["check.gas_transport_indicative"] = fuel.transport_indicative()
    t["check.station_scale"] = stations.scale_factors()
    t["check.real_fleet_2025"] = {f"{a} | {b}": v for (a, b), v in stations.real_2025_fleet_by_kind().items()}
    b = stations.blocks_2025_mw()
    lst = {k: math.fsum(s.mw for s in stations.fleet_2025() if s.block == k) for k in b}
    t["check.start_blocks_mw"] = {"v4_s43": b, "station_list": lst}
    t["b.demand_2050_twh"] = demand.case_b_whole_twh(2050)
    from gascf.forward import j1
    t["join.j1"] = {o: _numbers(j1.j1(o)) for o in R.ORDERS}     # J1 by C39 and J3, each order side by side
    t["join.j3"] = {o: _numbers(j1.j3(o, reading=reading)) for o in R.ORDERS}
    return t


def _backup_checks(runs: dict) -> dict:
    """B5 (i) by year for each technology, with the normal system's own averages of that year (route a, whole,
    central): `fwd.check.backup.<tech>.<year>`."""
    from gascf.forward import backup, merit, price_list
    name = "a.whole.central"
    if name not in runs:
        return {}
    out = {}
    for y, q in runs[name]["years"].items():
        if y < merit.FIRST_YEAR or "m8.derating" not in q:
            continue
        pl = price_list.price_list("central", y)
        for t, kind in R.MERIT_KIND.items():
            out.setdefault(kind, {})[y] = backup.check_own_sum_gbp_mwh(
                t, y, cc_mix=q["m8.derating"], lf_mix=q["m8.load_factor"],
                lf_tech=pl.renewables[t].plant.net_load_factor)
    return out


def build(*, sizewell_b_close: int, order: str, things_start: str, heat_plan: str, route_demand: str, runner=None,
          checks: bool = True) -> dict:
    """The block. `runner(route, case, setting, *, sizewell_b_close, order, things_start, heat_plan, route_demand)`
    defaults to the real runs."""
    if sizewell_b_close not in R.SIZEWELL_B_YEARS:
        raise ValueError(f"Sizewell B's closing year {sizewell_b_close!r}: one of {R.SIZEWELL_B_YEARS} (ruling C18)")
    if order not in R.ORDERS:
        raise ValueError(f"the order the stations run in {order!r}: one of {R.ORDERS} (ruling C38)")
    reading = R.D.Reading(things_start, heat_plan, route_demand)
    from gascf.forward import conventions as C
    from gascf.forward import run_s43
    runner = runner or _real_runner
    runs = {}
    for route, case, setting in R.run_list():
        runs[f"{route}.{case}.{setting}"] = runner(route, case, setting, sizewell_b_close=sizewell_b_close,
                                                       order=order, **reading.as_dict())
    values, run_checks = {}, {}
    for name, r in runs.items():
        values[name], run_checks[name] = {}, {}
        for y, q in r["years"].items():
            values[name][y] = {k: v for k, v in q.items() if not k.startswith("check.")}
            run_checks[name][y] = {k[len("check."):]: v for k, v in q.items() if k.startswith("check.")}
    things = {}
    for route, setting in sorted({(r, s) for r, _, s in R.run_list()}):
        tot = {c: {y: q["cost.total.real"] for y, q in values[f"{route}.{c}.{setting}"].items()}
               for c in R.D.CASES}
        things[f"{route}.{setting}"] = R.things(tot)
    after = {name: v[max(v)]["cost.total.real"] for name, v in values.items()}
    # aios-harness#310: the same on the onshore-only grid, where every run gives the sibling total
    sib = "cost.total.onshore_share.real"
    siblings = all(sib in q for v in values.values() for q in v.values())
    if siblings:
        things_on = {}
        for route, setting in sorted({(r, s) for r, _, s in R.run_list()}):
            tot = {c: {y: q[sib] for y, q in values[f"{route}.{c}.{setting}"].items()} for c in R.D.CASES}
            things_on[f"{route}.{setting}"] = R.things(tot)
        after_on = {name: v[max(v)][sib] for name, v in values.items()}
    files = source_files()
    blk = {
        "meta": {"sizewell_b_close": sizewell_b_close, "order": order, **reading.as_dict(),
                 "conventions_version": C.version(),
                 "years": [min(R.YEARS), max(R.YEARS)],
                 "settings": {s: R.setting_inputs(s) for s in R.SETTINGS},
                 "runs": [f"{r}.{c}.{s}" for r, c, s in R.run_list()],
                 "start": {"release": run_s43.RELEASE, "run_file": str(run_s43.RUN_FILE.relative_to(ROOT)),
                           "run_sha256": run_s43.run_sha256()},
                 "source_sha256": {f: _sha(ROOT / f) for f in files}},
        "runs": values,
        "run_checks": run_checks,
        "things": things,
        "after2050": after,
        "labels": _labels(reading, sizewell_b_close=sizewell_b_close),
    }
    if siblings:
        blk["things_onshore_share"], blk["after2050_onshore_share"] = things_on, after_on
    if checks:
        blk["checks"] = {**run_level_checks(reading), "check.backup": _backup_checks(runs)}
        blk["words"] = words(reading)
        C.assert_none_refused_read()
        blk["meta"]["conventions_keys_read"] = sorted(C.keys_read())
    return _sorted(blk)


def export_block(built) -> dict:
    """The block as export_v4 builds it, on the five fixed inputs read from their file (`settled_inputs`)."""
    return build(**settled_inputs(SETTLED_INPUTS))


X.register_block("forward", export_block)
