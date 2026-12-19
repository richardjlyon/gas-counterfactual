"""Keeping or closing a station the country has (forward-spec.md P6, P7).

`step` takes last year's survivors and returns this year's results and next year's survivors. P6's five steps, in
their fixed order, with no second pass:

1. The year is run (P1, P2; `dispatch.run_year`) with the stations that survived last year: all of them run.
2. For each station: its margin is its income at P2's price less its running cost (its share, by capacity, of its
   block's hourly (price - running cost) x output, less its pollution filters' running cost, as No. 1's
   `kept_coal_pay_year` takes `fv` off); its cost of staying is No. 1's `keep_open_gbp_kw_yr` for its kind (the kit's
   plant of that type: coal for coal, CCGT for CCGT, OCGT for other gas and oil, as `kept_costs`), plus its
   pollution filters' yearly fixed cost where the law needs them (the register's `abatement_needed`, the kit's
   `filters`), plus, once past its life (P7: from its commissioning year plus its kind's life), the life-extension
   cost: CEPA and GHD's gas figure (`life_extension.borrowed_gas`, "£81/kW (2024 values)" over 5 years, so 16.2 £/kW a
   year in 2024 prices) for gas stations (CCGT, other gas) in `central`; nil for coal and oil in `central`, the same
   borrowed gas figure for them under the setting `coal_life_ext` (P6; Richard's ruling 0163 R6 (a) as that file
   records it).
3. A station whose margin covers its cost of staying stays, and is paid nothing more.
4. The rest are ranked by shortfall (cost of staying less margin) per de-rated kW, smallest first. Going down the
   list, a station stays, and is paid its shortfall (No. 1's form, `max(0, fixed - margin)`), while (a) the standard
   still needs its capacity and (b) its shortfall per de-rated kW is no more than a new OCGT's yearly fixed cost per
   de-rated kW (the kit's, with gas transport's exit capacity, as No. 1 costs spare plant).
   Reading of (a), for the conductor: the standard needs a station while the listed plant's firm requirement
   (`listed_required_gw`, 2.9) is above the de-rated capacity of this year's new plant block (its own spare
   included) plus the stations already staying (step 3's, then those kept above it in the list); a station that
   straddles the line stays whole. Plant bought only for the standard is not counted: it is bought for what the
   survivors leave short.
5. Every other station closes at the end of the year and does not return: it is in this year's run and results,
   and not in next year's survivors.

The shortfall paid is added to `cost.power` (§10: "plus any shortfall paid").
"""
from __future__ import annotations

from gascf import capacity
from gascf import life_extension as LE
from gascf.forward import dispatch

GAS_BLOCKS = ("ccgt", "other_gas")

QUANTITIES = {
    "firm.shortfall_paid.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                                 "label": "Paid to stations the standard still needs whose income at the stand-in "
                                          "price does not cover their cost of staying open (their cost less their "
                                          "margin), at most a new open-cycle plant's fixed cost"},
    "plant.closed.<kind>.gw": {"unit": "GW", "basis": "modelled",
                               "label": "Stations of each kind that close at the end of the year"},
}


def life_ext_gbp_kw_yr() -> float:
    c = LE.borrowed_gas()
    if c["price_base"] != 2024:
        raise ValueError(f"life extension in {c['price_base']} values; the forward model works in 2024 prices")
    return c["gbp_kw"] / c["years"]


def step(year: int, demand_gw: list[float], *, kept_mw: dict, hydro_mw: list[float], survivors, kit, prices: dict,
         transport, listed_required_gw: float, order: str, merit_mw: float = 0.0, coal_life_ext: bool = False,
         eta: dict | None = None, derating: dict | None = None, coal_lf_cap: float | None = None):
    """(this year's results, next year's survivors). `order` (C38, no default) is passed to `dispatch.run_year`; a
    station that never runs has a nil margin and is tested as any other."""
    der = derating or capacity.read_derating()
    r = dispatch.run_year(year, demand_gw, kept_mw=kept_mw, hydro_mw=hydro_mw, survivors=survivors, kit=kit,
                          prices=prices, transport=transport, listed_required_gw=listed_required_gw,
                          merit_mw=merit_mw, order=order, eta=eta, derating=der, coal_lf_cap=coal_lf_cap)
    dfac = {"coal": der["ccgt"], "ccgt": der["ccgt"], "other_gas": der["ocgt"], "oil": der["ocgt"]}
    ext = life_ext_gbp_kw_yr()
    cap = r["fc_ocgt_gbp_kw_yr"] / der["ocgt"]
    rows = []
    for s in survivors:
        kw = s.mw * 1e3
        past = year >= s.life_end
        le = ext if past and (s.block in GAS_BLOCKS or coal_life_ext) else 0.0
        stay_cost = (kit.keep_open_gbp_kw_yr(s.tech) + kit.filters(s.filters)[0] + le) * kw / 1e6
        margin = r["station_margin_gbp_m"][(s.name, s.unit)]
        der_kw = kw * dfac[s.block]
        short = stay_cost - margin
        rows.append({"name": s.name, "unit": s.unit, "block": s.block, "mw": s.mw, "derated_mw": der_kw / 1e3,
                     "past_life": past, "life_ext_gbp_kw_yr": le, "margin_gbp_m": margin,
                     "cost_of_staying_gbp_m": stay_cost, "shortfall_gbp_m": max(0.0, short),
                     "shortfall_per_derated_kw": max(0.0, short) * 1e6 / der_kw if der_kw else float("inf"),
                     "decision": "covers" if margin >= stay_cost else None, "paid_gbp_m": 0.0, "station": s})
    need = listed_required_gw * 1e3 - r["new_derated_mw"] - sum(x["derated_mw"] for x in rows
                                                                if x["decision"] == "covers")
    for x in sorted((x for x in rows if x["decision"] is None), key=lambda x: x["shortfall_per_derated_kw"]):
        if need > 1e-9 and x["shortfall_per_derated_kw"] <= cap:
            x["decision"], x["paid_gbp_m"] = "paid", x["shortfall_gbp_m"]
            need -= x["derated_mw"]
        else:
            x["decision"] = "closed"
    paid = sum(x["paid_gbp_m"] for x in rows)
    r["cost"]["shortfall_paid_gbp_m"] = paid
    r["cost"]["power_gbp_m"] += paid
    r["ocgt_cap_gbp_kw_derated"] = cap
    r["closed_mw"] = {b: sum(x["mw"] for x in rows if x["decision"] == "closed" and x["block"] == b)
                      for b in dispatch.BLOCKS}
    nxt = tuple(x["station"] for x in rows if x["decision"] != "closed")
    r["keep_close"] = [{k: v for k, v in x.items() if k != "station"} for x in rows]
    return r, nxt
