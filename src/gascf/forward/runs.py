"""The year loop and the runs (forward-spec.md §3, §4, §6, §7, §10, §11; rulings C18, C28, C31, C34).

One run is a route, a case and a setting, year by year from 2026 to 2050, the state carried from the year before:
the stations that survived (stage 2's `keep_close`), the wind and solar standing with their starting years (stage
3's `MeritPlant`s), last year's fleet averages for the merit block's credit (2025's from v4-s43), and last year's new
plant block (2025's from v4-s43, for the year's new spending). Each year, in this order:

1. the case's curves on the three weather years (stage 1, `shape.case_curve_gw`, C24) and kept output on each
   (stage 2, `kept.hourly_mw`, C25);
2. the merit build's decision and block (stage 3, `merit.build_year` then `merit.block`, with last year's averages);
3. the standard's requirement with the block's credit (stage 1, `standard.requirement`, `join=True` by C31);
4. the year's run, payments and keeping or closing (stage 2, `keep_close.step`): a station closed this year is in
   this year's run and not in next year's;
5. networks and the rest (`networks.year_lines`, peak by C28);
6. the year's quantities, named by §10's suffixes (`fwd.<route>.<case>.<setting>.` is put in front by the keys).

Sizewell B's closing year (C18) and the order the stations run in (C38: `existing_first`, the design's P1, or
`cheapest_first`, the remedy) are named inputs of every run with no default; a run without either stops.

The settings (§11) each change one input against `central` and nothing else (`setting_inputs`). Route a runs every
setting on the five cases; route b runs `central` (`run_list`: 50 runs).

C34: a run whose standing wind and solar pass 30% of the case's volume stops (`ShareAbove30`), with its numbers.

The new spending on fossil plant (§10, `cost.power.new_spend.real`, [A]): new plant is sized afresh each year (P1),
so the year's spending is the overnight capital (the kit's `capital_gbp_kw`) of each kind's rise in the new block
over the year before, floored at nil, by kind (new CCGT; new coal; new OCGT with the block's own spare and the plant
bought for the standard); 2026's rise is over v4-s43's 2025 new block. A reading, for the conductor.
"""
from __future__ import annotations

import math
from dataclasses import dataclass

from gascf.forward import demand as D
from gascf.forward import fuel as FU
from gascf.forward import keep_close as KC
from gascf.forward import kept as KP
from gascf.forward import merit as M
from gascf.forward import networks as NW
from gascf.forward import price_list as PL
from gascf.forward import run_s43, shape, standard, stations

YEARS = range(2026, 2051)
WEATHER = (2012, 1987, 2010)
COST_PARTS = ("power", "kept", "merit_plant", "merit_system", "grid", "local", "balancing", "metering", "supplier")
EXISTING_KINDS = ("ccgt_existing", "other_gas_existing", "coal_kept", "oil")
BLOCK_KIND = {"ccgt": "ccgt_existing", "other_gas": "other_gas_existing", "coal": "coal_kept", "oil": "oil"}
MERIT_KIND = {"onshore_wind": "onshore_wind", "fixed_offshore_wind": "offshore_wind", "solar": "solar"}
SIZEWELL_B_YEARS = (2035, 2055)
ORDERS = KC.dispatch.ORDERS          # C38: "existing_first" (the design's P1) or "cheapest_first" (the remedy)
SETTER_KIND = {"ccgt": "ccgt_existing", "coal": "coal_kept", "other_gas": "other_gas_existing", "oil": "oil",
               "new_ccgt": "ccgt_new", "new_ocgt": "ocgt_new", "new_coal": "coal_new", "none": "none"}
SETTERS = tuple(SETTER_KIND.values())

QUANTITIES = {
    "cost.total.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                        "label": "The normal system's whole yearly cost: the fleet's power, kept output, wind and solar "
                                 "with their backup, the high-voltage grid, local wires, balancing, metering and "
                                 "suppliers' own costs"},
    "cost.total.onshore_share.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                                      "label": "The normal system's whole yearly cost with the high-voltage grid on "
                                               "the onshore-only share, every other part as in the whole yearly "
                                               "cost"},
    "price_setter_hours.<kind>": {"unit": "hours", "basis": "modelled",
                                  "label": "Hours of the year in which each kind of plant sets the stand-in price (the "
                                           "dearest plant running)"},
    "plant.<kind>.running_cost_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                                          "label": "Running cost (fuel, gas transport's commodity charge and variable "
                                                   "running cost, no carbon): the price in the hours it sets it"},
    "check.coal_running_cut": {"unit": "share", "basis": "modelled",
                               "label": "Check: the share of the kept coal block's capacity that runs, cut where "
                                        "moving coal to the top of the order cannot hold it to its energy limit"},
    "firm.sizing_peak_1in20_gw": {"unit": "GW", "basis": "modelled",
                                  "label": "The hour the plant is sized on in the CCC's 1-in-20 cold year (1987's "
                                           "weather), on the same rule, for the standard's larger-of"},
    "firm.sizing_peak_w2010_gw": {"unit": "GW", "basis": "modelled",
                                  "label": "The hour the plant is sized on in the CCC's most adverse weather year "
                                           "(2010's), on the same rule, for the standard's larger-of"},
    "cost.power.new_spend.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                                  "label": "Spending in the year on new fossil plant: the capital cost of each kind's "
                                           "rise in the new block over the year before"},
}


@dataclass(frozen=True)
class Setting:
    price_list: str = "central"
    fuel_case: str = "reference"
    standard: str = "central"
    backup: str = "nea"
    merit_on: bool = True
    coal_life_ext: bool = False


SETTINGS = {
    "central": Setting(),
    "fuel_low": Setting(fuel_case="low"),
    "fuel_high": Setting(fuel_case="high"),
    "firm_w2010": Setting(standard="firm_w2010"),
    "firm_beis_low": Setting(backup="beis_low"),
    "firm_beis_high": Setting(backup="beis_high"),
    "kit_desnz": Setting(price_list="kit_desnz"),
    "merit_off": Setting(merit_on=False),
    "coal_life_ext": Setting(coal_life_ext=True),
}
ROUTE_SETTINGS = {"a": tuple(SETTINGS), "b": ("central",)}


def setting_inputs(name: str) -> dict:
    s = SETTINGS[name]
    return {f: getattr(s, f) for f in ("price_list", "fuel_case", "standard", "backup", "merit_on", "coal_life_ext")}


def run_list() -> list[tuple[str, str, str]]:
    """(route, case, setting) of the first release's 50 runs (§11)."""
    return [(r, c, s) for r in D.ROUTES for s in ROUTE_SETTINGS[r] for c in D.CASES]


class ShareAbove30(RuntimeError):
    """C34: standing wind and solar above 30% of the case's volume; the run stops and is brought to the conductor."""

    def __init__(self, numbers: dict):
        self.numbers = numbers
        super().__init__(f"wind and solar at {numbers['share']:.4f} of the volume, above 30% (ruling C34): {numbers}")


class Inputs:
    """The real inputs, from stages 1 and 2. Tests pass a made-up subclass."""

    def demand(self, route: str, case: str, year: int, reading: D.Reading) -> dict:
        return {"demand_twh": D.demand_twh(route, year, case, reading=reading),
                "volume_twh": D.volume_case_twh(route, year, case, reading=reading),
                "parts_twh": D.parts_volume_twh(route, year, reading=reading)}

    def curves(self, route: str, case: str, year: int, reading: D.Reading) -> dict[int, list[float]]:
        return {w: shape.case_curve_gw(route, year, case, w, reading=reading) for w in WEATHER}

    def kept(self, year: int, curve_gw: list[float], sizewell_b_close: int) -> dict[str, list[float]]:
        return KP.hourly_mw(year, curve_gw, sizewell_b_close=sizewell_b_close)

    def nuclear_gw(self, year: int, sizewell_b_close: int) -> float:
        return KP.nuclear_open_mw(year, sizewell_b_close=sizewell_b_close) / 1e3

    def prices(self, fuel_case: str, year: int) -> dict[str, float]:
        return {"gas": FU.gas_gbp_mwh(year, fuel_case), "coal": FU.coal_gbp_mwh(year, fuel_case),
                "oil": FU.oil_gbp_mwh(year, fuel_case)}

    def transport(self):
        return FU.transport()

    def kit(self, price_list: str, year: int):
        return PL.price_list(price_list, year).kit


@dataclass(frozen=True)
class State:
    survivors: tuple
    standing: tuple
    m8: dict                 # last year's fleet averages {derating, load_factor}
    new_mw: dict             # last year's new block by kind {ccgt, coal, ocgt}, MW


def start_state() -> State:
    """2025 as v4-s43 has it: the station list (stage 2), no wind or solar built, v4-s43's fleet averages and its 2025
    new block (OCGT with its spare; no new CCGT or coal)."""
    f = run_s43.fleet_row(2025)
    return State(survivors=stations.fleet_2025(), standing=(), m8=M.fleet_averages_2025(),
                 new_mw={"ccgt": f["ccgt_gw"] * 1e3, "coal": f["new_coal_gw"] * 1e3,
                         "ocgt": (f["ocgt_gw"] + f["spare_gw"]) * 1e3})


def _year(route, case, sname, s: Setting, year, state: State, inputs: Inputs, sizewell_b_close,
          order, reading: D.Reading) -> tuple[dict, State]:
    dm = inputs.demand(route, case, year, reading)
    vol = dm["volume_twh"]
    curves = inputs.curves(route, case, year, reading)
    kept = {w: inputs.kept(year, curves[w], sizewell_b_close) for w in WEATHER}
    kept_gw = {w: [(a + b) / 1e3 for a, b in zip(kept[w]["nuclear"], kept[w]["pumped_storage"])] for w in WEATHER}

    b = M.build_year(year, volume_twh=vol, standing=state.standing, setting=s.price_list, fuel_case=s.fuel_case,
                     backup=s.backup, merit_on=s.merit_on)
    standing = b["standing"]
    sh = M.share(standing, year, vol)
    if sh > M.SHARE_LIMIT + 1e-12:
        raise ShareAbove30({"route": route, "case": case, "setting": sname, "year": year, "share": sh,
                            "volume_twh": vol, "merit_twh": math.fsum(p.mwh for p in standing) / 1e6,
                            "by_tech_mw": {t: math.fsum(p.mw for p in standing if p.tech == t) for t in M.TECHS}})
    blk = M.block(year, standing, volume_twh=vol, cc_mix=state.m8["derating"], lf_mix=state.m8["load_factor"],
                  backup=s.backup)
    req = standard.requirement(curves, kept_gw, blk["credit_gw"], s.standard, join=True)

    k12 = kept[2012]
    kit = inputs.kit(s.price_list, year)
    prices = inputs.prices(s.fuel_case, year)
    r, nxt = KC.step(year, curves[2012], kept_mw={p: k12[p] for p in ("nuclear", "imports", "pumped_storage",
                                                                         "pumping")},
                     hydro_mw=k12["hydro"], survivors=state.survivors, kit=kit, prices=prices,
                     transport=inputs.transport(), listed_required_gw=req["listed_required_gw"],
                     merit_mw=blk["mw_flat"], coal_life_ext=s.coal_life_ext, order=order)
    peak = max(curves[2012])
    nw = NW.year_lines(year, peak_gw=peak, volume_twh=vol, gas_gbp_mwh=prices["gas"])

    nb = r["new"]
    new_mw = {"ccgt": nb["ccgt_mw"], "coal": nb["coal_mw"], "ocgt": nb["ocgt_mw"] + nb["spare_mw"] + r["spare_mw"]}
    cap = {k: kit.capital_gbp_kw(k) for k in new_mw}
    new_spend = math.fsum(max(0.0, new_mw[k] - state.new_mw[k]) * 1e3 * cap[k] for k in new_mw) / 1e6

    q: dict = {"demand_twh": dm["demand_twh"], "volume_twh": vol, "peak_gw": peak, "peak_1in20_gw": max(curves[1987]),
               "peak_w2010_gw": max(curves[2010])}
    for p, v in dm["parts_twh"].items():
        q[f"part.{p}_twh"] = v
    ex = r["existing"]
    for blk_name, kind in BLOCK_KIND.items():
        q[f"plant.{kind}.gw"] = ex[blk_name]["mw"] / 1e3
        q[f"plant.{kind}.twh"] = ex[blk_name]["mwh"] / 1e6
        q[f"plant.closed.{kind}.gw"] = r["closed_mw"][blk_name] / 1e3
    q["plant.ccgt_new.gw"], q["plant.ccgt_new.twh"] = nb["ccgt_mw"] / 1e3, nb["gen_mwh"]["ccgt"] / 1e6
    q["plant.coal_new.gw"], q["plant.coal_new.twh"] = nb["coal_mw"] / 1e3, nb["gen_mwh"]["coal"] / 1e6
    q["plant.ocgt_new.gw"], q["plant.ocgt_new.twh"] = nb["ocgt_mw"] / 1e3, nb["gen_mwh"]["ocgt"] / 1e6
    q["plant.spare.gw"] = (nb["spare_mw"] + r["spare_mw"]) / 1e3
    km = r["kept_mwh"]
    q["plant.nuclear.gw"], q["plant.nuclear.twh"] = inputs.nuclear_gw(year, sizewell_b_close), km["nuclear"] / 1e6
    q["plant.imports.gw"], q["plant.imports.twh"] = req["contracted_gw"], km["imports"] / 1e6
    q["plant.pumped_storage.gw"] = KP.pumped_storage_mw() / 1e3
    q["plant.pumped_storage.twh"], q["plant.pumping.twh"] = km["pumped_storage"] / 1e6, km["pumping"] / 1e6
    q["plant.hydro.twh"] = r["hydro_mwh"] / 1e6
    alive = [p for p in standing if p.alive(year)]
    for t, kind in MERIT_KIND.items():
        q[f"plant.{kind}.gw"] = blk["mw_by_tech"][t] / 1e3
        q[f"plant.{kind}.twh"] = math.fsum(p.mwh for p in alive if p.tech == t) / 1e6
        q[f"merit.{kind}.added_gw"] = b["added_mw"][t] / 1e3
    q["plant.fleet.twh"] = (sum(e["mwh"] for e in ex.values()) + sum(nb["gen_mwh"].values())) / 1e6
    q["plant.kept.twh"] = sum(km.values()) / 1e6
    q["merit.twh"] = blk["mwh"] / 1e6
    q["merit.share"], q["merit.credit_gw"] = blk["share"], blk["credit_gw"]
    if year >= M.FIRST_YEAR:
        s0 = b["share_start"]
        for t, kind in MERIT_KIND.items():
            q[f"merit.{kind}.firm_cost_gbp_mwh"] = M.firm_cost_gbp_mwh(t, year, s.price_list, s0, backup=s.backup)
        q["merit.gas_cost_gbp_mwh"] = M.gas_cost_gbp_mwh(year, s.price_list, s.fuel_case)
        q["check.merit.gas_cost_no_transport"] = M.gas_cost_no_transport_gbp_mwh(year, s.price_list, s.fuel_case)
    q["firm.sizing_peak_gw"], q["firm.sized_on_gw"] = req["sizing_peak_gw"], req["sized_on_gw"]
    for w_key in ("sizing_peak_1in20_gw", "sizing_peak_w2010_gw"):       # R4 (C22): the other weather year's
        if w_key in req:
            q[f"firm.{w_key}"] = req[w_key]
    q["firm.required_gw"], q["firm.listed_required_gw"] = req["firm_requirement_gw"], req["listed_required_gw"]
    q["firm.derated_gw"] = r["firm"]["derated_gw"]
    c = r["cost"]
    q["firm.spare.real"], q["firm.shortfall_paid.real"] = c["spare_gbp_m"], c["shortfall_paid_gbp_m"]
    q["firm.backup_nea.real"] = blk["cost"]["backup_nea_gbp_m"]
    q["price_gbp_mwh"] = r["price_vw_gbp_mwh"]
    q["cost.power.real"], q["cost.power.new_spend.real"] = c["power_gbp_m"], new_spend
    q["cost.kept.real"], q["cost.kept.interconnection.real"] = c["kept_gbp_m"], c["kept_interconnection_gbp_m"]
    q["cost.merit_plant.real"] = blk["cost"]["merit_plant_gbp_m"]
    q["cost.merit_plant.spend.real"] = blk["cost"]["merit_plant_spend_gbp_m"]
    q["cost.merit_system.real"] = blk["cost"]["merit_system_gbp_m"]
    for line in ("grid", "local", "balancing", "metering", "supplier"):
        q[f"cost.{line}.real"] = nw[f"{line}_gbp_m"]
    q["cost.total.real"] = math.fsum(q[f"cost.{p}.real"] for p in COST_PARTS)
    # aios-harness#310: the grid on the onshore-only share, and the total with it, every other part as now
    q["cost.grid.onshore_share.real"] = NW.grid_onshore_share(year, peak_gw=peak)
    q["cost.total.onshore_share.real"] = math.fsum(q["cost.grid.onshore_share.real"] if p == "grid"
                                                   else q[f"cost.{p}.real"] for p in COST_PARTS)
    q["fuel.gas_twh"], q["fuel.coal_twh"], q["fuel.oil_twh"] = (r["fuel_twh"][f] for f in ("gas", "coal", "oil"))
    q["emissions_mtco2"] = r["emissions_mtco2"]
    for who, kind in SETTER_KIND.items():
        q[f"price_setter_hours.{kind}"] = r["price_setter_hours"].get(who, 0)
    for b, kind in BLOCK_KIND.items():
        q[f"plant.{kind}.running_cost_gbp_mwh"] = ex[b]["srmc_gbp_mwh"]
    # new plant's running cost as dispatch prices it (fuel and transport commodity over the kit's efficiency, plus
    # its variable running cost), given every year, whether or not it is built
    tv = inputs.transport().commodity_gbp_mwh_gas
    for t, kind, fuel in (("ccgt", "ccgt_new", prices["gas"] + tv), ("ocgt", "ocgt_new", prices["gas"] + tv),
                          ("coal", "coal_new", prices["coal"])):
        q[f"plant.{kind}.running_cost_gbp_mwh"] = fuel / kit.eta(t) + kit.vom_gbp_mwh(t)
    q["check.coal_running_cut"] = r["coal"]["running_cut"]
    q["m8.derating"], q["m8.load_factor"] = r["m8"]["derating"], r["m8"]["load_factor"]
    # checks: R4's identity, the surplus, and what the tests read
    q["check.supply_identity"] = (q["plant.fleet.twh"] + q["plant.kept.twh"] + q["plant.hydro.twh"]
                                  + q["merit.twh"]) / vol - 1
    q["check.surplus_twh"] = r["surplus_mwh"] / 1e6
    q["check.power_parts"] = {"existing": c["existing_gbp_m"], "hydro": c["hydro_gbp_m"], "new": c["new_gbp_m"],
                              "spare": c["spare_gbp_m"], "shortfall_paid": c["shortfall_paid_gbp_m"],
                              "kept": sum(c["kept_by_part_gbp_m"].values())}
    q["check.capital_gbp_kw"] = cap
    q["check.balancing_parts"] = {"energy": nw["balancing_energy_gbp_m"], "services": nw["balancing_services_gbp_m"]}
    q["check.sized_on_at_least_no1"] = req["sized_on_gw"] >= req["sizing_peak_gw"] * (1 + req["margin"]) - 1e-9
    return q, State(survivors=nxt, standing=standing, m8=r["m8"], new_mw=new_mw)


def run(route: str, case: str, setting: str, *, sizewell_b_close: int, order: str, things_start: str, heat_plan: str,
        route_demand: str, years=YEARS, inputs: Inputs | None = None, state: State | None = None) -> dict:
    """One run: {route, case, setting, the five open inputs, years: {year: quantities}}. The five open inputs have no
    default (C18, C38, C43, C44, C45; C51)."""
    if sizewell_b_close not in SIZEWELL_B_YEARS:
        raise ValueError(f"Sizewell B's closing year {sizewell_b_close!r}: one of {SIZEWELL_B_YEARS}, no default "
                         f"(ruling C18)")
    if order not in ORDERS:
        raise ValueError(f"the order the stations run in {order!r}: one of {ORDERS}, no default (ruling C38)")
    reading = D.Reading(things_start, heat_plan, route_demand)
    if case not in D.CASES or route not in D.ROUTES or setting not in ROUTE_SETTINGS[route]:
        raise ValueError(f"no run {route}/{case}/{setting}")
    inputs = inputs or Inputs()
    st = state or start_state()
    out = {}
    for y in years:
        out[y], st = _year(route, case, setting, SETTINGS[setting], y, st, inputs, sizewell_b_close, order, reading)
    return {"route": route, "case": case, "setting": setting, "sizewell_b_close": sizewell_b_close, "order": order,
            **reading.as_dict(), "years": out}


def things(total_by_case: dict[str, dict[int, float]]) -> dict[int, dict[str, float]]:
    """T1 and T2: the things' electricity C(whole) - C(less_all) by year, and its shares by C(whole) - C(less_i),
    scaled so they add to it exactly."""
    w, la = total_by_case["whole"], total_by_case["less_all"]
    out = {}
    for y in w:
        allv = w[y] - la[y]
        s = {p: w[y] - total_by_case[f"less_{p}"][y] for p in D.PARTS}
        tot = math.fsum(s.values())
        if tot == 0:
            raise ValueError(f"{y}: the three one-part differences add to nil; T2's shares cannot be made")
        sh = {p: allv * s[p] / tot for p in D.PARTS}
        last = D.PARTS[-1]
        sh[last] = allv - math.fsum(sh[p] for p in D.PARTS[:-1])        # add to the two-run figure exactly
        out[y] = {"all": allv, **sh, "one_part": s}
    return out
