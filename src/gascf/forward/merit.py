"""The merit build of wind and solar, the test that decides it, and how the block sits (forward-spec.md M1 to M9;
rulings C14, C17).

Richard's rule: wind and solar are in the normal system "only priced as *firm* power: device cost plus system cost
(storage, backup, firming)".

- **M3, the rate** (`rate`): CEPA's rate for the technology, read by key (`discount.commercial.onshore_wind`,
  `.solar_pv`, `.fixed_offshore_wind`), plus `discount.commercial.merchant_uplift`; gas at
  `discount.commercial.gas_unabated` with no uplift. Per cent a year in the file, a fraction here. In printed words,
  "the return investors need" (C14).
- **M2, the firm cost** (`firm_cost_gbp_mwh`): the levelised cost from the price list for the starting year, by EGC's
  method as `plant.py` reproduces it (`price_list.levelised_gbp_mwh`), at that rate, in 2024 prices by CPIH (the
  price list's money factor for the year), plus the backup cost at the share then reached: NEA's three rows
  (`backup.nea_cost_gbp_mwh`) or, under option 3, BEIS's B + D (`backup.beis_cost_gbp_mwh`, not share-dependent).
- **M4, the gas cost** (`gas_cost_gbp_mwh`): the levelised cost of a new "Gas CCGT 93% Load Factor" starting the same
  year from the same price list (its load factor EGC's 0.86), by the same method, at gas_unabated: capital and fixed
  charges over its output, variable O&M, and fuel at stage 2's gas path (`fuel.gas_gbp_mwh`) over its life, levelised
  as the discounted mean of the yearly fuel cost over the operating years (start year to start + life - 1; after 2050
  each year takes 2050's price, the conventions rule) at the same rate, over the gross-CV efficiency. No carbon cost.
  Gas transport is carried (ruling C32: P8's fuel for a gas station is DESNZ's path and gas transport, and the normal
  system's own new plant pays both): stage 2's `fuel.transport()` (C6), the commodity charge per MWh of gas burned
  over the efficiency, plus the exit capacity charge as stage 2's new plant pays it (`GasTransport.fixed_gbp_kw_e_yr`,
  booked for full-load burn every day) over the baseload plant's output at its load factor. The figure without
  transport is kept as a check (`gas_cost_no_transport_gbp_mwh`, `fwd.check.merit.gas_cost_no_transport.<year>`).
- **M5**: no plant starts before 2030; no year adds more of a technology than Britain's largest one-year addition
  (`ceilings_mw`: Energy Trends 6.1, September 2026, the largest rise of the year-end stock, Great Britain: sheet
  `Annual` (UK) less sheet `Northern Ireland - Annual`; "Offshore wind - seabed" (fixed), Northern Ireland printing no
  offshore wind and its one "Wind" row taken as onshore); a plant stays for its life (the price list's life for its
  starting year) and its replacement is built only if a new plant passes then (a plant past its life simply leaves
  the share, and the year's build is tested afresh).
- **M6**: the combined share of wind and solar in the year's volume (`share`), each plant's output its MW x its load
  factor x 8,760 hours (the forward curve's year; stage 1).
- **M7, the order and the most that passes** (`merit_order`, `room_mw`): technologies in order of firm cost at the
  start-of-year share; each adds the most it can, up to its ceiling less what it added already this year, that still
  passes M1 at the share it brings; repeated until none adds more. The closed form: with NEA's rows, the firm cost is
  a straight line in the share s over 10% to 30%, `F(s) = L + b10 + (b30 - b10)(s - 0.1)/0.2`, and flat at `L + b10`
  below 10%. So the share s* up to which a technology passes is: none if `L + b10 >= G`; 30% (M6's limit) if
  `L + b30 < G`; otherwise where F meets G, `s* = 0.1 + 0.2 (G - L - b10)/(b30 - b10)`. The room is
  `(s* - s) x volume / (LF x 8,760)` MW, nil if negative, then the ceiling. The build goes up to s*, where F equals G;
  every MWh added below s* passes strictly (the boundary is the limit, not a step). A standing share already above
  30% stops the run with an error (ruling C34: kept, so the run is brought to the conductor with its numbers, not
  quietly capped; `backup.nea_cost_gbp_mwh`). Under option 3 the backup cost is
  flat in the share, so s* is 30% if `L + c < G`, otherwise none. No search by steps.
- **M9**: `merit_on=False` builds nothing (the `merit_off` run).
- **M8, the block** (`block`): its output a flat block, MWh for MWh (`mw_flat` = the year's MWh / 8,760); its firm
  credit per kW `cc_mix x LF_tech / LF_mix`, the fleet's average de-rating factor and load factor of the year before
  (stage 2's `run_year(...)["m8"]`; for 2026 `fleet_averages_2025()` from the run file); its bill: the plant at its
  levelised cost as a yearly charge (`cost.merit_plant`), the capital spent in the year (`cost.merit_plant.spend`:
  the overnight capital of the plant starting that year, counted in its starting year, as stage 2's
  `new_spend_capital_gbp_m` counts new fossil plant), and NEA's three rows at the year's share on its output
  (`cost.merit_system`), the back-up row apart (`firm.backup_nea`). Under option 3, BEIS's B + D of each plant's
  starting year on its output, and no NEA row.

Expected values in the tests are hand sums from the printed cells (lessons log 64).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache

import openpyxl

from gascf import capacity
from gascf.forward import backup as BK
from gascf.forward import conventions as C
from gascf.forward import fuel
from gascf.forward import price_list as PL
from gascf.forward import run_s43
from gascf.forward.sources import checked

TECHS = PL.MERIT_TECHS
FIRST_YEAR = 2030           # "No plant starts before 2030, EGC 2025's first starting year" (M5)
HOURS = 8760
SHARE_LIMIT = BK.SHARES[1]
RATE_KEYS = {"onshore_wind": "discount.commercial.onshore_wind", "solar": "discount.commercial.solar_pv",
             "fixed_offshore_wind": "discount.commercial.fixed_offshore_wind",
             "ccgt": "discount.commercial.gas_unabated"}
UPLIFT_KEY = "discount.commercial.merchant_uplift"
BACKUPS = ("nea", "beis_low", "beis_high")
ET = "data/raw/forward/desnz_et/ET_6.1_SEP_26.xlsx"
ET_UK, ET_NI = "Annual", "Northern Ireland - Annual"
ET_ROWS = {"onshore_wind": ("Onshore wind", "Wind"), "fixed_offshore_wind": ("Offshore wind - seabed", None),
           "solar": ("Solar photovoltaics", "Solar PV")}

QUANTITIES = {
    "merit.share": {"unit": "share of the volume", "basis": "modelled",
                    "label": "Wind and solar's combined share of the year's electricity"},
    "merit.<tech>.firm_cost_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                                       "label": "Firm cost: the plant's levelised cost at the return investors need "
                                                "with the merchant uplift, plus its backup cost at the share reached"},
    "merit.gas_cost_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                               "label": "Levelised cost of a new baseload gas plant starting the same year, with no "
                                        "carbon cost"},
    "check.merit.gas_cost_no_transport": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                                          "label": "Check: the new gas plant's levelised cost without gas transport "
                                                   "(DESNZ's method as printed)"},
    "merit.<tech>.added_gw": {"unit": "GW", "basis": "modelled", "label": "Wind or solar plant built in the year"},
    "merit.<tech>.gw": {"unit": "GW", "basis": "modelled", "label": "Wind or solar plant standing in the year"},
    "merit.credit_gw": {"unit": "GW", "basis": "modelled",
                        "label": "The wind and solar block's firm credit: the fleet's firm capacity for the same "
                                 "output"},
    "cost.merit_plant.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                              "label": "Wind and solar plant at their levelised cost, as a yearly charge"},
    "cost.merit_plant.spend.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                                    "label": "Capital spent on the wind and solar starting in the year"},
    "cost.merit_system.real": {"unit": "£m, 2024 prices", "basis": "estimated",
                               "label": "Backup, balancing and grid reinforcement for the wind and solar output"},
    "ceiling.<tech>_mw": {"unit": "MW a year", "basis": "measured",
                          "label": "Britain's largest one-year rise in installed capacity (Energy Trends 6.1)"},
}

WORDS = {
    "fwd.words.merit.test": (
        "Wind and solar are built in the normal system only where their firm cost is below the cost of a new gas "
        "plant: the firm cost is the plant's own cost at the return investors need, with CEPA's merchant uplift of "
        "1.5 percentage points since there is no Contract for Difference, plus the cost of backup, balancing and grid "
        "reinforcement at the share of wind and solar then reached; the gas plant carries no carbon cost. None starts "
        "before 2030; no year adds more of a technology than Britain's largest one-year addition; wind and solar "
        "together stop at 30% of the electricity."),
    "fwd.words.check.merit.gas_cost_no_transport": (
        "Printed beside: the new gas plant's cost without the charges for carrying its gas (National Gas's transport "
        "charges), as DESNZ's own method has it; the build test itself weighs wind and solar against the gas plant "
        "with those charges, as the normal system pays them."),
    "fwd.words.merit.block": (
        "The wind and solar built are treated as a steady block of output, and credited with the firm capacity of the "
        "fossil fleet that would make the same output, which is what the backup cost buys; spare plant is bought only "
        "beyond that."),
}


def rate(tech: str) -> float:
    """M3: the yearly rate, a fraction: CEPA's (plus the merchant uplift for wind and solar)."""
    r = C.get(RATE_KEYS[tech])
    if tech != "ccgt":
        r += C.get(UPLIFT_KEY)
    return r / 100


def lcoe_gbp_mwh(tech: str, year: int, setting: str, rate: float | None = None) -> float:
    """The plant's levelised cost for a starting year, 2024 prices, at M3's rate unless one is given."""
    kp = PL.price_list(setting, year).renewables[tech]
    r = globals()["rate"](tech) if rate is None else rate
    return PL.levelised_gbp_mwh(kp.plant, r) * kp.money_factor


def backup_line(tech: str) -> tuple[float, float]:
    return BK.nea_line(tech)


def _backup_flat(tech: str, year: int, backup: str) -> float:
    return BK.beis_cost_gbp_mwh(tech, year, backup.split("_")[1])


def backup_gbp_mwh(tech: str, year: int, share: float, backup: str = "nea") -> float:
    if backup == "nea":
        return BK.nea_cost_gbp_mwh(tech, share)["total"]
    if backup in BACKUPS:
        return _backup_flat(tech, year, backup)
    raise ValueError(f"no backup setting {backup!r}; one of {BACKUPS}")


def firm_cost_gbp_mwh(tech: str, year: int, setting: str, share: float, backup: str = "nea") -> float:
    """M2: levelised cost at M3's rate plus the backup cost at the share, £/MWh 2024."""
    return lcoe_gbp_mwh(tech, year, setting) + backup_gbp_mwh(tech, year, share, backup)


@lru_cache(maxsize=None)
def gas_cost_parts_gbp_mwh(year: int, setting: str, fuel_case: str) -> dict[str, float]:
    """M4 by parts, £/MWh 2024: capital and fixed charges, variable O&M, fuel; their total."""
    kp = PL.price_list(setting, year).kit.plants["ccgt"]
    p, r = kp.plant, rate("ccgt")
    fixed_and_vom = PL.levelised_gbp_mwh(p, r) * kp.money_factor
    vom = p.variable_om_gbp_mwh * kp.money_factor
    years = range(year, year + p.life_years)
    d = [(1 + r) ** -(t - year) for t in years]
    fuel_ = math.fsum(fuel.gas_gbp_mwh(t, fuel_case) * w for t, w in zip(years, d)) / math.fsum(d) / p.efficiency_gcv
    tr = fuel.transport()
    transport = (tr.commodity_gbp_mwh_gas / p.efficiency_gcv
                 + tr.fixed_gbp_kw_e_yr(p.efficiency_gcv) / (8.76 * p.net_load_factor))
    no_tr = fixed_and_vom + fuel_
    return {"capital_fixed": fixed_and_vom - vom, "variable": vom, "fuel": fuel_, "transport": transport,
            "total_no_transport": no_tr, "total": no_tr + transport}


def gas_cost_gbp_mwh(year: int, setting: str, fuel_case: str) -> float:
    """M4 with gas transport (C32): the figure the build test weighs wind and solar against."""
    return gas_cost_parts_gbp_mwh(year, setting, fuel_case)["total"]


def gas_cost_no_transport_gbp_mwh(year: int, setting: str, fuel_case: str) -> float:
    """The check beside (C32): M4 by EGC's method with no gas transport."""
    return gas_cost_parts_gbp_mwh(year, setting, fuel_case)["total_no_transport"]


@lru_cache(maxsize=None)
def ceilings_mw() -> dict[str, float]:
    """M5: Great Britain's largest one-year rise in installed capacity, MW (Energy Trends 6.1)."""
    wb = openpyxl.load_workbook(checked(ET), read_only=True, data_only=True)

    def table(sheet: str) -> dict[str, dict[int, float]]:
        rows = list(wb[sheet].iter_rows(values_only=True))
        h = next(i for i, r in enumerate(rows) if r[0] and str(r[0]).startswith("CUMULATIVE INSTALLED CAPACITY"))
        years = {j: int(v) for j, v in enumerate(rows[h]) if v is not None and str(v).strip().isdigit()}
        out = {}
        for r in rows[h + 1:]:
            if not r[0]:
                break
            out[str(r[0]).strip()] = {y: float(r[j]) for j, y in years.items() if isinstance(r[j], (int, float))}
        return out

    uk, ni = table(ET_UK), table(ET_NI)
    wb.close()
    out = {}
    for tech, (uk_row, ni_row) in ET_ROWS.items():
        u = uk[uk_row]
        n = ni[ni_row] if ni_row else {y: 0.0 for y in u}
        gb = {y: u[y] - n[y] for y in u if y in n}
        out[tech] = max(gb[y] - gb[y - 1] for y in gb if y - 1 in gb)
    return out


@dataclass(frozen=True)
class MeritPlant:
    tech: str
    start_year: int
    mw: float
    life_years: int
    load_factor: float
    lcoe_gbp_mwh: float         # its levelised cost at its starting year (2024 prices), the yearly charge per MWh
    capital_gbp_kw: float       # overnight capital (2024 prices), for the year's spending

    def alive(self, year: int) -> bool:
        return self.start_year <= year < self.start_year + self.life_years

    @property
    def mwh(self) -> float:
        return self.mw * self.load_factor * HOURS


def share(standing, year: int, volume_twh: float) -> float:
    """M6: the combined share of wind and solar standing in `year` in the volume."""
    return math.fsum(p.mwh for p in standing if p.alive(year)) / (volume_twh * 1e6)


def room_mw(*, lcoe: float, gas: float, share: float, lf: float, volume_twh: float, ceiling_mw: float,
            line: tuple[float, float] | None = None, flat: float | None = None) -> float:
    """M7's closed form: the most MW that still passes M1 at the share it brings (see the module's docstring)."""
    if line is not None:
        b10, b30 = line
        if lcoe + b10 >= gas:
            return 0.0
        s_star = SHARE_LIMIT if lcoe + b30 < gas else BK.SHARES[0] + (BK.SHARES[1] - BK.SHARES[0]) * (
            gas - lcoe - b10) / (b30 - b10)
    else:
        s_star = SHARE_LIMIT if lcoe + flat < gas else None
        if s_star is None:
            return 0.0
    x = (s_star - share) * volume_twh * 1e6 / (lf * HOURS)
    return max(0.0, min(ceiling_mw, x))


def _firm(t: dict, s: float) -> float:
    if t.get("line") is None:
        return t["lcoe"] + t["flat"]
    b10, b30 = t["line"]
    w = 0.0 if s <= BK.SHARES[0] else (s - BK.SHARES[0]) / (BK.SHARES[1] - BK.SHARES[0])
    return t["lcoe"] + b10 + w * (b30 - b10)


def merit_order(techs: dict, *, gas: float, share: float, volume_twh: float) -> dict:
    """M7 on given costs: `techs` {tech: {lcoe, line (b10, b30) or flat, lf, ceiling_mw}}, £/MWh, MW."""
    order = sorted(techs, key=lambda t: _firm(techs[t], share))
    added = {t: 0.0 for t in techs}
    s = share
    while True:
        more = False
        for t in order:
            d = techs[t]
            x = room_mw(lcoe=d["lcoe"], gas=gas, share=s, lf=d["lf"], volume_twh=volume_twh,
                        ceiling_mw=d["ceiling_mw"] - added[t], line=d.get("line"), flat=d.get("flat"))
            if x > 1e-9:
                added[t] += x
                s += x * d["lf"] * HOURS / (volume_twh * 1e6)
                more = True
        if not more:
            break
    return {"order": order, "added_mw": added, "share_start": share, "share_end": s,
            "firm_start": {t: _firm(techs[t], share) for t in techs},
            "firm_end": {t: _firm(techs[t], s) for t in techs}}


def build_year(year: int, *, volume_twh: float, standing, setting: str, fuel_case: str, backup: str = "nea",
               merit_on: bool = True) -> dict:
    """One year's build (M1, M5 to M7, M9). `standing`: the MeritPlants built before. Returns the year's figures and
    the new `standing` (plants alive this year, the year's new plant included)."""
    alive = tuple(p for p in standing if p.alive(year))
    s0 = share(alive, year, volume_twh)
    nil = {t: 0.0 for t in TECHS}
    if not merit_on or year < FIRST_YEAR:
        return {"year": year, "share_start": s0, "share_end": s0, "added_mw": dict(nil), "standing": alive,
                "gas_cost_gbp_mwh": None, "firm_start": {}, "firm_end": {}, "order": []}
    gas = gas_cost_gbp_mwh(year, setting, fuel_case)
    pl = PL.price_list(setting, year)
    techs = {}
    for t in TECHS:
        d = {"lcoe": lcoe_gbp_mwh(t, year, setting), "lf": pl.renewables[t].plant.net_load_factor,
             "ceiling_mw": ceilings_mw()[t]}
        if backup == "nea":
            d["line"] = backup_line(t)
        else:
            d["line"], d["flat"] = None, backup_gbp_mwh(t, year, s0, backup)
        techs[t] = d
    r = merit_order(techs, gas=gas, share=s0, volume_twh=volume_twh)
    new = []
    for t, mw in r["added_mw"].items():
        if mw > 0:
            kp = pl.renewables[t]
            p = kp.plant
            cap = (p.predev_gbp_kw["medium"] + p.construction_gbp_kw["medium"]
                   + p.infrastructure_gbp_k["medium"] / p.size_mw) * kp.money_factor
            new.append(MeritPlant(t, year, mw, p.life_years, p.net_load_factor, techs[t]["lcoe"], cap))
    return {"year": year, **{k: r[k] for k in ("order", "share_start", "share_end", "firm_start", "firm_end")},
            "added_mw": {t: r["added_mw"].get(t, 0.0) for t in TECHS}, "gas_cost_gbp_mwh": gas,
            "standing": alive + tuple(new)}


def block(year: int, standing, *, volume_twh: float, cc_mix: float, lf_mix: float, backup: str = "nea") -> dict:
    """M8: how the year's wind and solar sit, and their bill (£m, 2024 prices)."""
    alive = [p for p in standing if p.alive(year)]
    s = share(alive, year, volume_twh)
    mwh = math.fsum(p.mwh for p in alive)
    per_kw = {t: cc_mix * p_lf / lf_mix for t, p_lf in {p.tech: p.load_factor for p in alive}.items()}
    credit = math.fsum(p.mw * cc_mix * p.load_factor / lf_mix for p in alive) / 1000
    plant = math.fsum(p.mwh * p.lcoe_gbp_mwh for p in alive) / 1e6
    spend = math.fsum(p.mw * 1000 * p.capital_gbp_kw for p in alive if p.start_year == year) / 1e6
    if backup == "nea":
        rows = {p: BK.nea_cost_gbp_mwh(p.tech, s) for p in alive}
        system = math.fsum(p.mwh * rows[p]["total"] for p in alive) / 1e6
        backup_nea = math.fsum(p.mwh * rows[p]["backup"] for p in alive) / 1e6
    else:
        system = math.fsum(p.mwh * _backup_flat(p.tech, p.start_year, backup) for p in alive) / 1e6
        backup_nea = 0.0
    by_tech = {t: math.fsum(p.mw for p in alive if p.tech == t) for t in TECHS}
    return {"year": year, "share": s, "mwh": mwh, "mw_flat": mwh / HOURS, "credit_gw": credit, "credit_per_kw": per_kw,
            "mw_by_tech": by_tech,
            "cost": {"merit_plant_gbp_m": plant, "merit_plant_spend_gbp_m": spend, "merit_system_gbp_m": system,
                     "backup_nea_gbp_m": backup_nea}}


def fleet_averages_2025() -> dict[str, float]:
    """M8's cc_mix and LF_mix for 2026: v4-s43's 2025 fleet from the run file (`fleet["2025"]`): de-rated capacity
    `existing_derated_gw` plus the new block (`ccgt_gw` x CCGT, `ocgt_gw` + `spare_gw` x OCGT, `new_coal_gw` x CCGT,
    by ECR 2026 Figure A10, as stage 2 de-rates them) over installed `existing_gw` (summed) plus `new_gw`; load factor
    `energy_twh` (the fleet's output, station load included) over the installed GW x 8.76."""
    f = run_s43.fleet_row(2025)
    der = capacity.read_derating()
    new = f["ccgt_gw"] + f["ocgt_gw"] + f["spare_gw"] + f["new_coal_gw"]
    if abs(new - f["new_gw"]) > 1e-9:
        raise ValueError(f"run file fleet[2025]: new block parts {new} do not add to new_gw {f['new_gw']}")
    inst = math.fsum(f["existing_gw"].values()) + f["new_gw"]
    derated = (f["existing_derated_gw"] + (f["ccgt_gw"] + f["new_coal_gw"]) * der["ccgt"]
               + (f["ocgt_gw"] + f["spare_gw"]) * der["ocgt"])
    return {"derating": derated / inst, "load_factor": f["energy_twh"] / (inst * HOURS / 1000)}
