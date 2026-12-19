"""One year of the normal system's fossil fleet: the run, the stand-in price and the payments (forward-spec.md P1 to
P4, P10, P11; §10's quantities; M8's inputs).

The forward model is No. 1's like-for-like fleet (`fossil_like_for_like.lfl_year`) carried on, with only what does
not exist after 2025 replaced (§3). Hour by hour, in P1's order:

1. kept output (nuclear, net imports, pumped storage), natural-flow hydro and the merit block come off the hour's
   demand (P1 (1); the merit block is stage 3's, a flat MW here, nil unless given);
2. the plant Britain has runs, cheapest running cost first, each block up to its available capacity: No. 1's
   availability, the block de-rated (`fossil_like_for_like.Existing.derated`: coal and CCGT at ECR 2026's CCGT
   factor, other gas and oil at its OCGT factor); running cost = fuel at the block's own efficiency (No. 1's DUKES
   5.10 figures held at 2025, `fuel.efficiencies`) + gas transport commodity for gas + the kit's variable running cost
   (coal: coal; CCGT: CCGT; other gas and oil: OCGT, as `stack_parts`), no carbon. Kept coal as applied in 2025: its
   yearly energy at most the 2025 limit, held (P6's last paragraph, item 14): each unit 2025's rule holds to an IED
   hours cap at most those hours, the rest of the block at No. 1's coal load-factor cap (DUKES 5.10.B's best year,
   `dukes_coal_lf_max`), applied as No. 1 applies it: a share of the coal block moved to the top of the stack
   (`_cap_stack`), the share bisected until the block's output meets the limit (`_coal_scale`'s loop, the
   "absolute" reading No. 1 runs centrally from v4-s40). Ruling C35: where the whole coal block at the top of the
   stack still runs above its limit (the whole stack runs in most hours), the block's running capacity is cut by the
   same kind of search (40 halvings, 1e-4, the lower side) until its energy meets the limit, and new plant makes
   what is left, sized on the larger shortfall; its whole de-rated capacity still counts for the reliability
   standard. The cut is `coal.running_cut` (the share of the block's capacity that runs). No 0 MW block is ever
   handed to No. 1's `_cap_stack` or `_walk` (`cap_stack`): `_walk` stops at the first block that gives nothing;
3. new plant makes what is left (`new_block`, No. 1's strips).

The plant Britain has runs before new plant even where new plant is cheaper to run (No. 1's rule).

`new_block` is No. 1's `fossil_fleet.cost_fossil_year` (as `fossil_like_for_like._new_block` calls it under
`newbuild="cheapest"`: coal allowed, no cap, margin 0) carried beside it, line for line, because that function
reads its own cost edition and monthly fuel prices by year and cannot run after 2025 (brief 4: "where one cannot run
after 2025, write a new reader beside it"; accepted by ruling C27); the kit and the prices are arguments. Tested against No. 1's own
function on a 2025 shortfall.

Plant bought only to meet the standard (2.9): new open-cycle plant at fixed cost only, against the listed plant's
firm requirement (stage 1's `standard.requirement(...)["listed_required_gw"]`, which has the `own` term taken off),
de-rated as `spec.md` §4.2; the same sum as No. 1's `spare = max(0, gross - own) / der["ocgt"]`.

The stand-in price (P2), each hour: the running cost of the dearest plant running, from P1's order: the dearest
existing block running (No. 1's `_walk`, whose marginal in an hour no existing plant runs is the cheapest block's);
in an hour when new plant runs, No. 1's own rule at the `p1` step of `fossil_like_for_like.lfl_year`, quoted:

    new_ccgt_mw = (new.ccgt_gw + new.coal_gw) * 1e3 if new else 0.0     # baseload new plant
    ...
        if sh > 0:
            p1 = max(p1, new_srmc[m]["ocgt"] if sh > new_ccgt_mw + 1e-6 else new_srmc[m]["ccgt"])

with `new_srmc[k] = (gas + transport) / efficiency + variable running cost` of the kit's new CCGT and OCGT. No
scarcity premium; DESNZ's power prices are never read.

Payments (P3, P4, P10): the plant Britain has, hydro and kept output are paid the hour's price for what they supply;
new plant and plant bought for the standard are paid fuel, running and build costs at the kit. `cost.power` = the
existing plant and hydro at the price + new plant at cost + plant for the standard (+ the shortfall paid, which
`keep_close` adds). `cost.kept` = kept output at the price, its interconnection part beside; kept output's money is
in `cost.kept` only (a negative part, pumping, ruling C25, is netted there at the hour's price). The year's price
volume-weighted over the demand curve (P11). Fuel burned by fuel (TWh gross) and emissions by No. 1's own factors
(`carbon.CO2_T_PER_MWH_GAS_GCV`, `carbon.co2_t_per_mwh_coal`) and, for the oil stations (ruling C26), the factor of
the same publication and edition as No. 1's gas factor, DESNZ's GHG conversion factors 2026 (full set, sheet
"Fuels", "Gas oil", "kWh (Gross CV)", column "kg CO2e of CO2 per unit", read from the saved file by
`oil_co2_t_per_mwh`; DUKES 5.11 prints the oil stations' fuel as "Diesel/Gas Oil").

Units in: demand GW hour by hour; kept output and hydro MW hour by hour; money in 2024 prices (the kit's and the
prices'). Out: MW, GW, TWh, £m (2024 prices).
"""
from __future__ import annotations

import bisect
import math
from functools import lru_cache

import openpyxl

from gascf import capacity
from gascf import carbon
from gascf import fossil_like_for_like as LFL

TECHS = ("coal", "ccgt", "ocgt")
GHG_2026 = "data/raw/forward/desnz_ghg2026/ghg-conversion-factors-2026-full-set.xlsx"
GHG_SHEET, GHG_FUEL, GHG_UNIT, GHG_COL = "Fuels", "Gas oil", "kWh (Gross CV)", "kg CO2e of CO2 per unit"


@lru_cache(maxsize=None)
def oil_co2_t_per_mwh() -> float:
    """C26: t CO2 per MWh of gas oil burned, gross CV (kg per kWh = t per MWh), DESNZ GHG conversion factors 2026."""
    from gascf.forward.sources import checked
    wb = openpyxl.load_workbook(checked(GHG_2026), read_only=True, data_only=True)
    rows = list(wb[GHG_SHEET].iter_rows(values_only=True))
    h = next(i for i, r in enumerate(rows) if r and "Activity" in r and "Fuel" in r and "Unit" in r)
    hdr = list(rows[h])
    jf, ju, jc = hdr.index("Fuel"), hdr.index("Unit"), hdr.index(GHG_COL)
    i = next(i for i in range(h + 1, len(rows)) if rows[i][jf] == GHG_FUEL)
    for r in rows[i:i + 6]:
        if r[ju] == GHG_UNIT:
            return float(r[jc])
        if r[jf] not in (None, GHG_FUEL):
            break
    raise ValueError(f"{GHG_2026}: no {GHG_FUEL!r} {GHG_UNIT!r} row")


def _price(p, m):
    return p[m] if isinstance(p, dict) else p


def new_block(short_mw: list[float], *, kit, prices: dict, transport, derating: dict, step_mw: float = 50.0,
              months: list[int] | None = None, hours_per_row: float = 1.0) -> dict:
    """No. 1's `cost_fossil_year` (coal allowed, no coal cap, margin 0, no firm requirement) on a shortfall.

    prices: {"gas": £/MWh, "coal": £/MWh}, each a number or {month: number}; `months` gives each row's month when
    prices are by month. Money in, money out in the same terms (the kit's)."""
    load = [max(0.0, x) for x in short_mw]
    n = len(load)
    months = months or [1] * n
    hours = n * hours_per_row
    ms = sorted(set(months))
    gas = {m: _price(prices["gas"], m) for m in ms}
    coal_p = {m: _price(prices["coal"], m) for m in ms}
    tv = transport.commodity_gbp_mwh_gas if transport else 0.0
    eta = {k: kit.eta(k) for k in TECHS}
    for k, v in eta.items():
        if not 0.2 < v < 0.65:
            raise ValueError(f"{k}: efficiency {v} is not a gross-CV sent-out figure")
    mwh_m = {m: 0.0 for m in ms}
    for l, m in zip(load, months):
        mwh_m[m] += l * hours_per_row
    tot = sum(mwh_m.values())
    out0 = {"coal_mw": 0.0, "ccgt_mw": 0.0, "ocgt_mw": 0.0, "spare_mw": 0.0, "fixed_gbp_m": 0.0, "fuel_gbp_m": 0.0,
            "vom_gbp_m": 0.0, "gen_mwh": {k: 0.0 for k in TECHS}, "gas_burn_mwh": 0.0, "coal_burn_mwh": 0.0,
            "transport_fixed_gbp_m": 0.0, "transport_commodity_gbp_m": 0.0, "fc_gbp_kw_yr": {}, "srmc": {}}
    if tot <= 0:
        return out0
    gas_mean = sum(gas[m] * w for m, w in mwh_m.items()) / tot
    coal_mean = sum(coal_p[m] * w for m, w in mwh_m.items()) / tot
    fuel_mean = {"coal": coal_mean, "ccgt": gas_mean + tv, "ocgt": gas_mean + tv}
    fc = {k: kit.fixed_gbp_kw_yr(k) for k in TECHS}
    tfix = {k: 0.0 for k in TECHS}
    for k in ("ccgt", "ocgt"):
        if transport:
            tfix[k] = transport.fixed_gbp_kw_e_yr(eta[k])
            fc[k] += tfix[k]
    vom = {k: kit.vom_gbp_mwh(k) for k in TECHS}
    vc = {k: fuel_mean[k] / eta[k] + vom[k] for k in TECHS}

    asc = sorted(load)
    peak = asc[-1]
    mw = {k: 0.0 for k in TECHS}
    lo = 0.0
    fixed = 0.0
    while lo < peak:
        hi = min(lo + step_mw, peak)
        share = (n - bisect.bisect_left(asc, (lo + hi) / 2)) / n
        w = hi - lo
        p = min(("ccgt", "ocgt", "coal"), key=lambda q: fc[q] * 1000 * w + vc[q] * w * share * hours)
        mw[p] += w
        fixed += fc[p] * 1000 * w
        lo = hi
    drf = {"coal": derating["ccgt"], "ccgt": derating["ccgt"], "ocgt": derating["ocgt"]}
    derated = sum(mw[k] * drf[k] for k in mw)
    spare = max(0.0, peak - derated) / drf["ocgt"]
    fixed += fc["ocgt"] * 1000 * spare

    gen = {k: 0.0 for k in TECHS}
    fuel = {k: 0.0 for k in TECHS}
    for l, m in zip(load, months):
        price = {"coal": coal_p[m], "ccgt": gas[m] + tv, "ocgt": gas[m] + tv}
        order = sorted(("coal", "ccgt"), key=lambda k: price[k] / eta[k] + vom[k]) + ["ocgt"]
        left = l
        for k in order:
            g = min(left, mw[k] if k != "ocgt" else mw[k] + spare)
            if g <= 0:
                continue
            gen[k] += g * hours_per_row
            fuel[k] += g * hours_per_row / eta[k] * price[k]
            left -= g
        if left > 1e-6:
            raise ValueError(f"new plant short by {left:.0f} MW")
    gas_burn = gen["ccgt"] / eta["ccgt"] + gen["ocgt"] / eta["ocgt"]
    return {"coal_mw": mw["coal"], "ccgt_mw": mw["ccgt"], "ocgt_mw": mw["ocgt"], "spare_mw": spare,
            "fixed_gbp_m": fixed / 1e6, "fuel_gbp_m": sum(fuel.values()) / 1e6,
            "vom_gbp_m": sum(gen[k] * vom[k] for k in gen) / 1e6, "gen_mwh": gen,
            "gas_burn_mwh": gas_burn, "coal_burn_mwh": gen["coal"] / eta["coal"],
            "transport_fixed_gbp_m": (tfix["ccgt"] * mw["ccgt"] + tfix["ocgt"] * (mw["ocgt"] + spare)) * 1000 / 1e6,
            "transport_commodity_gbp_m": tv * gas_burn / 1e6, "fc_gbp_kw_yr": fc, "srmc": vc}


BLOCKS = ("coal", "ccgt", "other_gas", "oil")
ORDERS = ("existing_first", "cheapest_first")
NEW = {"new_coal": "coal", "new_ccgt": "ccgt", "new_ocgt": "ocgt"}
KIT_TECH = {"coal": "coal", "ccgt": "ccgt", "other_gas": "ocgt", "oil": "ocgt"}
FUEL_OF = {"coal": "coal", "ccgt": "gas", "other_gas": "gas", "oil": "oil"}

QUANTITIES = {
    "plant.<kind>.gw": {"unit": "GW", "basis": "modelled", "label": "Capacity of each kind of plant in the year"},
    "plant.<kind>.twh": {"unit": "TWh", "basis": "modelled", "label": "Output of each kind of plant in the year"},
    "firm.required_gw": {"unit": "GW", "basis": "modelled",
                         "label": "Firm capacity the listed plant must reach (the standard less the plant the system "
                                  "has that is not listed)"},
    "firm.derated_gw": {"unit": "GW", "basis": "modelled",
                        "label": "Listed plant counted at the peak: each kind's capacity times its de-rating factor"},
    "firm.spare.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                        "label": "Open-cycle gas plant bought only to meet the standard, at its yearly fixed cost"},
    "price_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                      "label": "The price that stands in for the market price: each hour the running cost of the "
                               "dearest plant running, no carbon and no scarcity premium, weighted by demand"},
    "cost.power.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                        "label": "The fleet's power: the plant Britain has and hydro paid the stand-in price, any "
                                 "shortfall paid to keep stations the standard needs, new plant at its cost, plant "
                                 "bought for the standard"},
    "cost.power.new_spend": {"unit": "£m, 2024 prices", "basis": "modelled",
                             "label": "Capital cost of the year's new plant block: the year's spending is the "
                                      "capital cost of its rise on the year before"},
    "cost.kept.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                       "label": "Nuclear, net imports and pumped storage paid the stand-in price"},
    "cost.kept.interconnection.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                                       "label": "Net imports paid the stand-in price (inside the kept output's cost)"},
    "fuel.gas_twh": {"unit": "TWh gross CV", "basis": "modelled", "label": "Gas burned by the fleet"},
    "fuel.coal_twh": {"unit": "TWh gross CV", "basis": "modelled", "label": "Coal burned by the fleet"},
    "fuel.oil_twh": {"unit": "TWh gross CV", "basis": "modelled", "label": "Oil burned by the fleet"},
    "emissions_mtco2": {"unit": "MtCO2", "basis": "modelled",
                        "label": "Carbon dioxide from the gas, coal and oil burned: Report No. 1's factors for gas "
                                 "and coal, and DESNZ's 2026 conversion factor for gas oil"},
    "check.coal_running_cut": {"unit": "share", "basis": "modelled",
                               "label": "The share of the kept coal block's capacity that runs: below 1 where moving "
                                        "coal to the top of the stack cannot hold it to its 2025 energy limit, because "
                                        "the whole stack runs in most hours; its full capacity still counts for the "
                                        "reliability standard (the model's own rule, ruling C35)"},
    "m8.derating": {"unit": "fraction", "basis": "modelled",
                    "label": "The fossil fleet's average de-rating factor (for the merit build's backup credit)"},
    "m8.load_factor": {"unit": "fraction", "basis": "modelled",
                       "label": "The fossil fleet's average load factor (for the merit build's backup credit)"},
}


def coal_energy_limit_mwh(coal: list, hours: float, cap: float) -> float:
    """No. 1's `coal_energy_limit_mwh` on the surviving coal stations: each IED-capped unit at most its hours, the rest
    of the block at the load-factor cap (2025's rule, held)."""
    capped = [s for s in coal if s.cap_hours is not None]
    free = [s for s in coal if s.cap_hours is None]
    return cap * math.fsum(s.mw for s in free) * hours + math.fsum(s.mw * s.cap_hours for s in capped)


def _default_coal_cap() -> float:
    from gascf.forward import run_s43
    rule = run_s43.fleet_row(2025)["coal_lf"]["rule"]
    cap = LFL.coal_lf_cap(rule)
    if cap is None:
        raise ValueError(f"2025's coal rule {rule!r} has no load-factor cap")
    return cap


def cap_stack(base, sc: float, running: float = 1.0):
    """No. 1's `_cap_stack` on the existing stack, with the coal block's running capacity times `running` (C35), and
    never a block of 0 MW handed back: No. 1's `_walk` stops at the first block that gives nothing (C35's defect)."""
    b = [(k, mw * running if k == "coal" else mw, c) for k, mw, c in base]
    return [x for x in LFL._cap_stack([x for x in b if x[1] > 0], sc) if x[1] > 0]


def run_year(year: int, demand_gw: list[float], *, kept_mw: dict[str, list[float]], hydro_mw: list[float],
             survivors, kit, prices: dict, transport, listed_required_gw: float, merit_mw: float = 0.0,
             order: str, eta: dict | None = None, derating: dict | None = None,
             coal_lf_cap: float | None = None) -> dict:
    """One year. `survivors`: last year's surviving `stations.Station`s (they all run this year). `order` (C38, no
    default): "existing_first" (P1's order) or "cheapest_first" (every available station, old or new, cheapest
    running cost first)."""
    if order not in ORDERS:
        raise ValueError(f"no run order {order!r}; one of {ORDERS} (ruling C38, no default)")
    from gascf.forward import fuel as FU
    n = len(demand_gw)
    eta = eta or FU.efficiencies()
    der = derating or capacity.read_derating()
    cap = _default_coal_cap() if coal_lf_cap is None else coal_lf_cap
    for k, v in kept_mw.items():
        if len(v) != n:
            raise ValueError(f"kept part {k}: {len(v)} hours, demand {n}")
    if len(hydro_mw) != n:
        raise ValueError(f"hydro: {len(hydro_mw)} hours, demand {n}")
    tv = transport.commodity_gbp_mwh_gas if transport else 0.0

    mw = {b: math.fsum(s.mw for s in survivors if s.block == b) for b in BLOCKS}
    ex = LFL.Existing(coal=mw["coal"], ccgt=mw["ccgt"], other_gas=mw["other_gas"], oil=mw["oil"], basis="")
    avail = ex.derated(der)
    A = sum(avail.values())
    srmc = {b: (FU_price(prices, b) + (tv if FUEL_OF[b] == "gas" else 0.0)) / eta[b] + kit.vom_gbp_mwh(KIT_TECH[b])
            for b in BLOCKS}
    base = sorted([(b, avail[b], srmc[b]) for b in BLOCKS if avail[b] > 0], key=lambda x: x[2])

    kept_h = [math.fsum(v[h] for v in kept_mw.values()) for h in range(n)]
    L = [max(0.0, d * 1e3 - k - hy - merit_mw) for d, k, hy in zip(demand_gw, kept_h, hydro_mw)]
    surplus = math.fsum(max(0.0, -(d * 1e3 - k - hy - merit_mw)) for d, k, hy in zip(demand_gw, kept_h, hydro_mw))
    serv = [min(l, A) for l in L]
    short = [l - s for l, s in zip(L, serv)]

    # kept coal held to its energy limit (No. 1's _coal_scale, absolute reading)
    coal_st = [s for s in survivors if s.block == "coal"]
    lim = coal_energy_limit_mwh(coal_st, n, cap) if coal_st else None

    def coal_out(sc: float, run: float = 1.0, srv=None) -> float:
        stk = cap_stack(base, sc, run)
        return sum(LFL._walk(stk, x)[2].get("coal", 0.0) for x in (srv or serv)) if stk else 0.0

    scale, running = 1.0, 1.0
    if lim is not None and avail["coal"] > 0:
        o = coal_out(1.0)
        if o > lim * (1 + 1e-4):
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                if coal_out(mid) > lim:
                    hi = mid
                else:
                    lo = mid
                if hi - lo < 1e-4:
                    break
            scale = lo
            # C35: the whole block at the top still runs above its limit: cut its running capacity by the same kind
            # of search; new plant makes what is left; the standard still counts the whole block (A below)
            if scale == 0.0 and coal_out(0.0) > lim * (1 + 1e-4):
                def serv_at(c: float) -> list[float]:
                    a_run = A - (1 - c) * avail["coal"]
                    return [min(l, a_run) for l in L]
                lo, hi = 0.0, 1.0
                for _ in range(40):
                    mid = (lo + hi) / 2
                    if coal_out(0.0, mid, serv_at(mid)) > lim:
                        hi = mid
                    else:
                        lo = mid
                    if hi - lo < 1e-4:
                        break
                running = lo
                serv = serv_at(running)
                short = [l - x for l, x in zip(L, serv)]
    stack = cap_stack(base, scale, running)

    nb = new_block(short, kit=kit, prices={"gas": prices["gas"], "coal": prices["coal"]}, transport=transport,
                   derating=der)
    new_srmc = {k: (prices["gas"] + tv) / kit.eta(k) + kit.vom_gbp_mwh(k) for k in ("ccgt", "ocgt")}
    new_ccgt_mw = nb["ccgt_mw"] + nb["coal_mw"]

    if order == "cheapest_first":
        return_cf = _cheapest_first(n, L, base, nb, kit, prices, tv, srmc, lim, avail, hydro_mw, kept_mw, der)
        gen, margin_b, price, setter, rev_ex, rev_hy, rev_k, serv, short, nb, scale, running = return_cf
    else:
        gen = {b: 0.0 for b in BLOCKS}
        margin_b = {b: 0.0 for b in BLOCKS}
        price = []
        setter: dict[str, int] = {}
        rev_ex = rev_hy = 0.0
        rev_k = {k: 0.0 for k in kept_mw}
        for h in range(n):
            _, p, g = LFL._walk(stack, serv[h]) if stack else (0.0, 0.0, {})
            ran = [b for b, x in g.items() if x > 0]
            who = max(ran, key=lambda b: srmc[b]) if ran else "none"
            if short[h] > 0:
                pn, wn = ((new_srmc["ocgt"], "new_ocgt") if short[h] > new_ccgt_mw + 1e-6
                          else (new_srmc["ccgt"], "new_ccgt"))
                if pn > p:
                    p, who = pn, wn
            setter[who] = setter.get(who, 0) + 1
            price.append(p)
            for b, x in g.items():
                gen[b] += x
                margin_b[b] += (p - srmc[b]) * x
            rev_ex += p * serv[h]
            rev_hy += p * hydro_mw[h]
            for k, v in kept_mw.items():
                rev_k[k] += p * v[h]

    der_new = (nb["ccgt_mw"] + nb["coal_mw"]) * der["ccgt"] + (nb["ocgt_mw"] + nb["spare_mw"]) * der["ocgt"]
    spare = max(0.0, listed_required_gw * 1e3 - A - der_new) / der["ocgt"]
    fc_ocgt = nb["fc_gbp_kw_yr"].get("ocgt") or (kit.fixed_gbp_kw_yr("ocgt")
                                                 + (transport.fixed_gbp_kw_e_yr(kit.eta("ocgt")) if transport else 0.0))
    spare_cost = fc_ocgt * 1000 * spare / 1e6
    new_cost = nb["fixed_gbp_m"] + nb["fuel_gbp_m"] + nb["vom_gbp_m"]

    burn = {"gas": 0.0, "coal": 0.0, "oil": 0.0}
    for b in BLOCKS:
        burn[FUEL_OF[b]] += gen[b] / eta[b]
    burn["gas"] += nb["gas_burn_mwh"]
    burn["coal"] += nb["coal_burn_mwh"]
    by_fuel = {"gas": burn["gas"] * carbon.CO2_T_PER_MWH_GAS_GCV / 1e6,
               "coal": burn["coal"] * carbon.co2_t_per_mwh_coal() / 1e6,
               "oil": burn["oil"] * oil_co2_t_per_mwh() / 1e6 if burn["oil"] else 0.0}
    emissions = sum(by_fuel.values())

    st_margin = {}
    st_mwh = {}
    for s in survivors:
        share = s.mw / mw[s.block] if mw[s.block] else 0.0
        fv = kit.filters(s.filters)[1] if s.block == "coal" else 0.0
        st_mwh[(s.name, s.unit)] = gen[s.block] * share
        st_margin[(s.name, s.unit)] = (margin_b[s.block] * share - fv * gen[s.block] * share) / 1e6

    inst = sum(mw.values()) + nb["ccgt_mw"] + nb["coal_mw"] + nb["ocgt_mw"] + nb["spare_mw"] + spare
    fleet_mwh = sum(gen.values()) + sum(nb["gen_mwh"].values())
    capital = (kit.capital_gbp_kw("ccgt") * nb["ccgt_mw"] + kit.capital_gbp_kw("coal") * nb["coal_mw"]
               + kit.capital_gbp_kw("ocgt") * (nb["ocgt_mw"] + nb["spare_mw"] + spare)) * 1000 / 1e6
    vw = math.fsum(p * d for p, d in zip(price, demand_gw)) / math.fsum(demand_gw)
    existing = {b: {"mw": mw[b], "derated_mw": avail[b], "mwh": gen[b], "srmc_gbp_mwh": srmc[b],
                    "margin_gbp_m": margin_b[b] / 1e6, "running_cost_gbp_m": gen[b] * srmc[b] / 1e6}
                for b in BLOCKS}
    cost_kept = sum(rev_k.values()) / 1e6
    out = {
        "year": year, "hours": n, "price_gbp_mwh": price, "price_vw_gbp_mwh": vw,
        "existing": existing, "existing_derated_mw": A,
        "coal": {"limit_mwh": lim, "cap": cap, "scale": scale, "running_cut": running, "mwh": gen["coal"]},
        "price_setter_hours": setter, "order": order,
        "supply_mw": [x + y + k + hy + merit_mw for x, y, k, hy in zip(serv, short, kept_h, hydro_mw)],
        "existing_hourly_mw": serv, "new_hourly_mw": short,     # stage 5 (J1): the two hour by hour
        "new": nb, "new_derated_mw": der_new, "spare_mw": spare,
        "firm": {"listed_required_gw": listed_required_gw,
                 "derated_gw": (A + der_new + spare * der["ocgt"]) / 1e3},
        "kept_mwh": {k: math.fsum(v) for k, v in kept_mw.items()}, "hydro_mwh": math.fsum(hydro_mw),
        "surplus_mwh": surplus,
        "cost": {"existing_gbp_m": rev_ex / 1e6, "hydro_gbp_m": rev_hy / 1e6, "new_gbp_m": new_cost,
                 "spare_gbp_m": spare_cost, "shortfall_paid_gbp_m": 0.0,
                 "power_gbp_m": rev_ex / 1e6 + rev_hy / 1e6 + new_cost + spare_cost,
                 "kept_gbp_m": cost_kept, "kept_by_part_gbp_m": {k: v / 1e6 for k, v in rev_k.items()},
                 "kept_interconnection_gbp_m": rev_k.get("imports", 0.0) / 1e6,
                 "new_spend_capital_gbp_m": capital},
        "fuel_twh": {k: v / 1e6 for k, v in burn.items()}, "emissions_mtco2": emissions,
        "emissions_by_fuel_mtco2": by_fuel,
        "station_margin_gbp_m": st_margin, "station_mwh": st_mwh,
        "m8": {"derating": (A + der_new + spare * der["ocgt"]) / inst if inst else 0.0,
               "load_factor": fleet_mwh / (inst * n) if inst else 0.0},
        "fc_ocgt_gbp_kw_yr": fc_ocgt,
    }
    return out


def FU_price(prices: dict, block: str) -> float:
    return prices[FUEL_OF[block]]


def _cf_stack(stack: list, sc: float, running: float) -> list:
    """C38 (as corrected): the whole order, cheapest first, with kept coal's device as No. 1's: a share `sc` of the
    coal block (at its running share, C35) in its merit place, the rest just below the dearest block of the whole order,
    old or new, which stays last (No. 1's `_cap_stack`, through `cap_stack`: no 0 MW block)."""
    return cap_stack(stack, sc, running)


def _cheapest_first(n, L, base, nb, kit, prices, tv, srmc, lim, avail, hydro_mw, kept_mw, der):
    """C38's remedy: each hour every available station, the plant Britain has and this year's new block alike
    (sized as under the design's order), runs cheapest running cost first; the price is the running cost of the dearest
    station running; new plant is paid the sizing's fixed cost and the fuel and running cost of what it makes here.

    C40: the new block enters the order at its de-rated capacity, as the plant Britain has does (P1: "each up to its
    available capacity"), by the factors `new_block` counts it at for the standard: new combined-cycle and new coal at
    ECR's CCGT factor, new open-cycle and its spare at the OCGT factor. Its sizing and fixed cost are untouched."""
    nsrmc = {"new_coal": prices["coal"] / kit.eta("coal") + kit.vom_gbp_mwh("coal"),
             "new_ccgt": (prices["gas"] + tv) / kit.eta("ccgt") + kit.vom_gbp_mwh("ccgt"),
             "new_ocgt": (prices["gas"] + tv) / kit.eta("ocgt") + kit.vom_gbp_mwh("ocgt")}
    nmw = {"new_coal": nb["coal_mw"] * der["ccgt"], "new_ccgt": nb["ccgt_mw"] * der["ccgt"],
           "new_ocgt": (nb["ocgt_mw"] + nb["spare_mw"]) * der["ocgt"]}
    whole = sorted(list(base) + [(k, nmw[k], nsrmc[k]) for k in NEW if nmw[k] > 0], key=lambda x: x[2])
    cost = {**srmc, **nsrmc}

    def total(stk) -> float:
        return sum(mw for _, mw, _ in stk)

    def coal_out(sc: float, running: float) -> float:
        stk = _cf_stack(whole, sc, running)
        return sum(LFL._walk(stk, x)[2].get("coal", 0.0) for x in L) if stk else 0.0

    scale, running = 1.0, 1.0
    if lim is not None and avail["coal"] > 0 and coal_out(1.0, 1.0) > lim * (1 + 1e-4):
        lo, hi = 0.0, 1.0
        for _ in range(40):
            mid = (lo + hi) / 2
            if coal_out(mid, 1.0) > lim:
                hi = mid
            else:
                lo = mid
            if hi - lo < 1e-4:
                break
        scale = lo
        if scale == 0.0 and coal_out(0.0, 1.0) > lim * (1 + 1e-4):
            lo, hi = 0.0, 1.0
            for _ in range(40):
                mid = (lo + hi) / 2
                if coal_out(0.0, mid) > lim:
                    hi = mid
                else:
                    lo = mid
                if hi - lo < 1e-4:
                    break
            running = lo
    stack = _cf_stack(whole, scale, running)
    cap = total(stack)
    if max(L) > cap * (1 + 1e-12) + 1e-6:
        raise ValueError(f"cheapest_first: the stations and the new block ({cap:.0f} MW running) cannot meet the "
                         f"year's highest load ({max(L):.0f} MW) once kept coal is held to its limit; C38 gives no "
                         f"rule for it (stop)")
    gen = {b: 0.0 for b in BLOCKS}
    ngen = {k: 0.0 for k in NEW}
    margin_b = {b: 0.0 for b in BLOCKS}
    price, setter = [], {}
    rev_ex = rev_hy = 0.0
    rev_k = {k: 0.0 for k in kept_mw}
    serv = [0.0] * n
    for h in range(n):
        _, p, g = LFL._walk(stack, min(L[h], cap)) if stack else (0.0, 0.0, {})
        ran = [b for b, x in g.items() if x > 0]
        who = max(ran, key=lambda b: cost[b]) if ran else "none"
        setter[who] = setter.get(who, 0) + 1
        price.append(p)
        for b, x in g.items():
            if b in NEW:
                ngen[b] += x
            else:
                gen[b] += x
                margin_b[b] += (p - srmc[b]) * x
                serv[h] += x
        rev_ex += p * serv[h]
        rev_hy += p * hydro_mw[h]
        for k, v in kept_mw.items():
            rev_k[k] += p * v[h]
    short = [l - x for l, x in zip(L, serv)]
    g3 = {NEW[k]: v for k, v in ngen.items()}
    eta = {t: kit.eta(t) for t in TECHS}
    fuel = (g3["coal"] / eta["coal"] * prices["coal"]
            + (g3["ccgt"] / eta["ccgt"] + g3["ocgt"] / eta["ocgt"]) * (prices["gas"] + tv))
    gas_burn = g3["ccgt"] / eta["ccgt"] + g3["ocgt"] / eta["ocgt"]
    nb2 = {**nb, "gen_mwh": g3, "fuel_gbp_m": fuel / 1e6,
           "vom_gbp_m": sum(g3[t] * kit.vom_gbp_mwh(t) for t in TECHS) / 1e6,
           "gas_burn_mwh": gas_burn, "coal_burn_mwh": g3["coal"] / eta["coal"],
           "transport_commodity_gbp_m": tv * gas_burn / 1e6}
    return gen, margin_b, price, setter, rev_ex, rev_hy, rev_k, serv, short, nb2, scale, running
