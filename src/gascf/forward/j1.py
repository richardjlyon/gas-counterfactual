"""The join test J1, on 2025's own inputs (forward-spec.md §12, J1; the conductor's note "For stage 5 (J1)").

The forward rules are run for 2025 on 2025's actual demand as v4-s43 holds it, its actual fuel prices and its cost
edition (EGC 2023, `kit.join_kit_2025`), No. 1's standard alone, beside v4-s43's provisional 2025. (a) volume,
sizing peak and firm requirement each within 1%; (b) the difference in the cost of power (`cost.power` plus
`cost.kept` against GO1 plus GO1k, both in 2024 prices) split into the design's five causes, each switched one at a
time in the design's order, the remainder under 5% of the difference (or (b) passed where the difference is under 1%
of v4-s43's cost of power); (c) the difference per MWh. Two further differences found by reading the code (hydro's
place in the order; no station load in the forward curve) are measured and printed beside, outside the five.

`no1_2025` reads v4-s43's side from the released run file (`run_s43`), cash of 2025 restated to 2024 prices.
"""
from __future__ import annotations

from gascf.forward import money, run_s43


def no1_2025() -> dict:
    """v4-s43's 2025 cost of power (GO1 + GO1k) and the parts J1's causes switch, £m or £/MWh in 2024 prices.

    `price_existing_gbp_mwh`: the actual price less carbon (and less the generators' net-zero charge, decision 0167
    way 2) No. 1 pays the existing plant's actual and extra running, per MWh: the fleet's market part with the
    station load's cost put back (`sl_unbilled`, which `bills._build` takes off GO1), over the market-priced TWh.
    `price_kept_gbp_mwh`: GO1k less its uplift and feedback, over kept output's TWh."""
    f = run_s43.fleet_row(2025)
    go = run_s43.gasonly_lines(2025)
    go1, go1k = go["GO1"]["national_gbp_m_nominal"], go["GO1k"]["national_gbp_m_nominal"]
    k = money.s43_cash_2025_to_2024
    sl = f["gbp_per_mwh"] * f["energy_twh"] - go1
    fossil_twh = f["gen_twh"]["actual_fossil"] + f["gen_twh"]["extra_existing"]
    kept_twh = f["gen_nz_charge"]["kept_twh"]
    t = run_s43.standard_terms_2025()
    return {
        "cost_power_gbp_m": k(go1 + go1k),
        "go1_gbp_m": k(go1), "go1k_gbp_m": k(go1k),
        "uplift_gbp_m": k(f["moe_gbp_m"] + f["moe_kept_gbp_m"]),
        "feedback_gbp_m": k(f["gas_feedback_gbp_m"] + f["gas_feedback_kept_gbp_m"] + f["gas_feedback_at_cost_gbp_m"]),
        "price_existing_gbp_mwh": k((f["market_gbp_m"] + sl) / fossil_twh),
        "price_kept_gbp_mwh": k((go1k - f["moe_kept_gbp_m"] - f["gas_feedback_kept_gbp_m"]) / kept_twh),
        "keep_pay_gbp_m": k(f["kept_coal_pay"]["paid_gbp_m"]),
        "station_load_gbp_m": k(sl),
        "volume_twh": run_s43.volume_2025_twh(),
        "sizing_peak_gw": t["sizing_peak_gw"], "firm_requirement_gw": t["firm_requirement_gw"],
    }


def actual_2025() -> dict:
    """2025's actual customer demand (national demand plus embedded wind and solar: v4-s43's volume definition) and
    station load from No. 1's half-hourly record (`residual_neso.residual_neso_year(2025)`), two consecutive
    half-hours to an hour (the mean MW), GW; each hour's day and month (the first half-hour's)."""
    from gascf import residual_neso as rn
    rows = rn.residual_neso_year(2025)
    if len(rows) != 17520:
        raise ValueError(f"2025: {len(rows)} half-hours, not 17,520")
    pairs = [(rows[2 * i], rows[2 * i + 1]) for i in range(8760)]
    return {"demand_gw": [(a.nd + a.embedded + b.nd + b.embedded) / 2e3 for a, b in pairs],
            "station_load_gw": [(a.station_load + b.station_load) / 2e3 for a, b in pairs],
            "day": [a.day for a, _ in pairs], "month": [a.day.month for a, _ in pairs]}


CAUSES = ("stand_in_price", "uplift", "feedback", "monthly_fuel", "keep_or_close")


def decompose(f: dict, n: dict, *, monthly_gas: dict) -> dict:
    """J1 (b): the forward cost of power `f` (2025 by the forward rules) moved towards v4-s43's `n` one cause at a
    time, in the design's order, each switched on top of the ones before; £m, 2024 prices.

    1. the stand-in price: existing plant (and hydro) and kept output paid the actual price less carbon as No. 1
       applies it (`n`'s per-MWh prices) in place of the stand-in price;
    2. the merit-order uplift added (v4-s43's own, on its fossil and kept output);
    3. the gas-price feedback added (v4-s43's own: on the market-priced output, kept output and at-cost gas);
    4. monthly in place of yearly fuel prices: once (1) is on, fuel prices reach only new plant's fuel, so new
       plant's hourly output at its gas burn per MWh, priced at each hour's month's gas less the year's price;
    5. the keep-or-close rule: No. 1's kept coal pay (max(0, fixed - margin)) in place of the shortfall paid.

    Each cause is given as the part of the difference (the forward rules' cost of power less v4-s43's) it accounts
    for: the switch's effect with its sign turned round. The remainder is the difference less the five; its share is
    of the difference itself."""
    f0 = f["cost_power_gbp_m"] + f["cost_kept_gbp_m"]
    new = f["new_hourly_mw"]
    tot = sum(new)
    burn = f["new_gas_burn_mwh"] / tot if tot else 0.0
    c = {
        "stand_in_price": (n["price_existing_gbp_mwh"] * f["existing_twh"] + n["price_kept_gbp_mwh"] * f["kept_twh"]
                           - f["pay_existing_gbp_m"] - f["pay_kept_gbp_m"]),
        "uplift": n["uplift_gbp_m"],
        "feedback": n["feedback_gbp_m"],
        "monthly_fuel": sum(x * (monthly_gas[m] - f["gas_gbp_mwh"]) * burn for x, m in zip(new, f["month"])) / 1e6,
        "keep_or_close": n["keep_pay_gbp_m"] - f["shortfall_paid_gbp_m"],
    }
    c = {q: -v for q, v in c.items()}       # each as the forward rules' cost less v4-s43's that it accounts for
    diff = f0 - n["cost_power_gbp_m"]
    rem = diff - sum(c.values())
    return {"forward_gbp_m": f0, "no1_gbp_m": n["cost_power_gbp_m"], "difference_gbp_m": diff,
            "causes_gbp_m": c, "remainder_gbp_m": rem,
            "remainder_share": abs(rem) / abs(diff) if diff else float("inf")}


def verdict(fwd: dict, no1: dict, d: dict) -> dict:
    """J1's three tests as the design fixes them (§12): (a) volume, sizing peak and firm requirement each within 1%
    of v4-s43's; (b) the remainder under 5% of the difference, or passed without the split where the difference is
    under 1% of v4-s43's cost of power; (c) the difference in the cost of power per MWh (each side over its own
    volume), flagged where more than 10% either way (it then goes to Richard with its causes)."""
    a = {q: fwd[q] / no1[q] - 1 for q in ("volume_twh", "sizing_peak_gw", "firm_requirement_gw")}
    without = abs(d["difference_gbp_m"]) < 0.01 * abs(d["no1_gbp_m"])
    c = (d["forward_gbp_m"] / fwd["volume_twh"]) / (d["no1_gbp_m"] / no1["volume_twh"]) - 1
    return {"a": a, "a_pass": all(abs(x) <= 0.01 for x in a.values()),
            "b_without_split": without, "b_pass": without or d["remainder_share"] < 0.05,
            "c_per_mwh": c, "c_over_10pc": abs(c) > 0.10}


SIZEWELL_B_ANY = 2035            # kept output in 2025 does not depend on Sizewell B's closing year (both are later)


def prices_2025() -> dict:
    """2025's actual fuel prices, 2024 prices by No. 1's CPIH: gas and coal by month (No. 1's own monthly readers,
    `fossil_like_for_like.gas_price`, `.coal_price`) and the year's mean of the twelve months; oil No. 1's 2025 mean
    (`fuel.oil_2025_gbp_mwh`, ruling C16)."""
    from gascf import fossil_like_for_like as LFL
    from gascf.forward import fuel
    k = money.s43_cash_2025_to_2024
    gas_m = {m: k(LFL.gas_price(2025, m)) for m in range(1, 13)}
    coal_m = {m: k(LFL.coal_price(2025, m)) for m in range(1, 13)}
    return {"gas": sum(gas_m.values()) / 12, "coal": sum(coal_m.values()) / 12, "oil": fuel.oil_2025_gbp_mwh(),
            "gas_monthly": gas_m, "coal_monthly": coal_m}


def transport_2025():
    """The gas transport No. 1 charges in 2025 (`bills.transport_for(2025)`, cash of 2025) in 2024 prices."""
    from gascf import bills
    from gascf.gastransport import GasTransport
    t = bills.transport_for(2025)
    k = money.s43_cash_2025_to_2024(1.0)
    return GasTransport(f"{t.gas_year}, 2024 prices", t.exit_capacity_p_kwh_day * k, t.commodity_p_kwh * k)


def forward_2025(order: str, *, join: bool, station_load: bool = False, hydro_in_existing: bool = False) -> dict:
    """2025 by the forward rules on its own inputs: actual demand (`actual_2025`), kept output placed by the forward
    rules (`kept.hourly_mw`), No. 1's standard alone (`standard.requirement`, rule `no1`; `join` as named: False is
    the design's rule, True ruling C31's), the 2025 station list, EGC 2023 (`kit.join_kit_2025`), 2025's yearly fuel
    prices and transport, the keep-or-close step (`keep_close.step`), `order` as named (ruling C38).

    The two differences outside the five causes, each switched alone: `station_load` adds 2025's station load to the
    hour's demand and takes its cost off at the hour's price (as No. 1 keeps it in the fleet's generation and takes
    its cost off the bill); `hydro_in_existing` takes hydro off the existing plant's output instead of the demand
    (No. 1's place: its energy is then made inside the plant Britain has)."""
    from gascf.forward import keep_close, kept, kit, standard, stations
    a = actual_2025()
    curve = list(a["demand_gw"])
    if station_load:
        curve = [d + s for d, s in zip(curve, a["station_load_gw"])]
    k = kept.hourly_mw(2025, curve, sizewell_b_close=SIZEWELL_B_ANY)
    kept_gw = [(x + y) / 1e3 for x, y in zip(k["nuclear"], k["pumped_storage"])]
    req = standard.requirement({standard.CENTRAL_WEATHER: curve}, {standard.CENTRAL_WEATHER: kept_gw}, 0.0, "no1",
                               join=join)
    p = prices_2025()
    hydro = [0.0] * len(curve) if hydro_in_existing else k["hydro"]
    r, _ = keep_close.step(2025, curve, kept_mw={q: k[q] for q in ("nuclear", "imports", "pumped_storage", "pumping")},
                           hydro_mw=hydro, survivors=stations.fleet_2025(), kit=kit.join_kit_2025(),
                           prices={q: p[q] for q in ("gas", "coal", "oil")}, transport=transport_2025(),
                           listed_required_gw=req["listed_required_gw"], order=order)
    c = r["cost"]
    sl_cost = (sum(s * 1e3 * pr for s, pr in zip(a["station_load_gw"], r["price_gbp_mwh"])) / 1e6
               if station_load else 0.0)
    return {
        "order": order, "join": join, "station_load": station_load, "hydro_in_existing": hydro_in_existing,
        "volume_twh": sum(a["demand_gw"]) / 1e3,
        "sizing_peak_gw": req["sizing_peak_gw"], "firm_requirement_gw": req["firm_requirement_gw"],
        "cost_power_gbp_m": c["power_gbp_m"] - sl_cost, "cost_kept_gbp_m": c["kept_gbp_m"],
        "station_load_cost_gbp_m": sl_cost,
        "pay_existing_gbp_m": c["existing_gbp_m"] + c["hydro_gbp_m"] - sl_cost, "pay_kept_gbp_m": c["kept_gbp_m"],
        "existing_twh": (sum(e["mwh"] for e in r["existing"].values()) + r["hydro_mwh"]) / 1e6
                        - (sum(a["station_load_gw"]) / 1e3 if station_load else 0.0),
        "hydro_twh": sum(k["hydro"]) / 1e6, "kept_twh": sum(r["kept_mwh"].values()) / 1e6,
        "shortfall_paid_gbp_m": c["shortfall_paid_gbp_m"], "spare_gbp_m": c["spare_gbp_m"], "new_gbp_m": c["new_gbp_m"],
        "new_hourly_mw": list(r["new_hourly_mw"]), "month": a["month"], "new_gas_burn_mwh": r["new"]["gas_burn_mwh"],
        "gas_gbp_mwh": p["gas"], "price_gbp_mwh": r["price_vw_gbp_mwh"], "new_block": {
            q: r["new"][q] for q in ("ccgt_mw", "ocgt_mw", "coal_mw", "spare_mw")}, "spare_mw": r["spare_mw"],
        "price_setter_hours": r["price_setter_hours"],
    }


def j1(order: str) -> dict:
    """J1 under `order` by ruling C39: `result` on v4-s43's own 2025 series (`forward_2025_own`), (a) to (c) as the
    design fixes them; beside it, under its own name, `on_customer_demand` (the first run: actual customer demand
    with kept output placed by the forward rules, `forward_2025(join=False)`, which mixes J2's demand rule into J1);
    and the two differences outside the five causes, each measured alone on v4-s43's own series as the forward
    rules' cost less the same with No. 1's way: station load (in the load, its cost taken off, less without it) and
    hydro's place (off the load before the plant Britain has, less taken off its output)."""
    n = no1_2025()
    gas_m = prices_2025()["gas_monthly"]
    out = {"order": order, "no1": n}
    for name, f in (("result", forward_2025_own(order)), ("on_customer_demand", forward_2025(order, join=False))):
        d = decompose(f, n, monthly_gas=gas_m)
        out[name] = {"forward": {q: v for q, v in f.items() if q not in ("new_hourly_mw", "month")},
                     "decompose": d, "verdict": verdict(f, n, d)}
    out["on_customer_demand_with_join"] = on_customer_demand_with_join(n)
    f0 = out["result"]["decompose"]["forward_gbp_m"]

    def total(g):
        return g["cost_power_gbp_m"] + g["cost_kept_gbp_m"]
    out["beside_gbp_m"] = {"station_load": f0 - total(forward_2025_own(order, station_load=False)),
                           "hydro_place": f0 - total(forward_2025_own(order, hydro_in_existing=True))}
    return out


def on_customer_demand_with_join(n: dict | None = None) -> dict:
    """C42: the forward sizing rule with C31's fixed amount on 2025's actual customer demand (the first run's curve
    and the forward placing of kept output, `forward_2025`'s), beside v4-s43's own sizing peak and firm requirement:
    the one result that tests the forward sizing rule on 2025's real demand. The same under either order (no new plant
    is sized by it)."""
    from gascf.forward import kept, standard
    n = n or no1_2025()
    curve = list(actual_2025()["demand_gw"])
    k = kept.hourly_mw(2025, curve, sizewell_b_close=SIZEWELL_B_ANY)
    kept_gw = [(x + y) / 1e3 for x, y in zip(k["nuclear"], k["pumped_storage"])]
    req = standard.requirement({standard.CENTRAL_WEATHER: curve}, {standard.CENTRAL_WEATHER: kept_gw}, 0.0, "no1",
                               join=True)
    return {"sizing_peak_gw": req["sizing_peak_gw"], "firm_requirement_gw": req["firm_requirement_gw"],
            "v4_s43_sizing_peak_gw": n["sizing_peak_gw"], "v4_s43_firm_requirement_gw": n["firm_requirement_gw"],
            "sizing_peak_share": req["sizing_peak_gw"] / n["sizing_peak_gw"] - 1,
            "firm_requirement_share": req["firm_requirement_gw"] / n["firm_requirement_gw"] - 1}


def own_series_2025() -> dict:
    """Ruling C39: v4-s43's own 2025 series from No. 1's half-hourly record, the load on the fleet as v4-s43 holds
    it. By hour (two half-hours, mean MW) for the run: demand with station load (ND + embedded + station load), kept
    output as it in fact ran, net of what it takes back (nuclear, pumped storage's output, imports, less exports and
    pumping: `ResidualHalfHour.kept`, so the load on the fleet less hydro is No. 1's `residual`), hydro as No. 1 holds
    it (`fossil_like_for_like.hydro_year`), station load. By half-hour for the standard: v4-s43's sizing series
    (`bills.sizing_peak`'s gross peak: demand with station load, pumping and exports, less nuclear and pumped
    storage's output) as a curve and a kept part."""
    from gascf import fossil_like_for_like as LFL
    from gascf import residual_neso as rn
    rows = rn.residual_neso_year(2025)
    if len(rows) != 17520:
        raise ValueError(f"2025: {len(rows)} half-hours, not 17,520")
    hydro = LFL.hydro_year(2025, tuple((r.day, r.period) for r in rows))
    n = 8760

    def hourly(vals):
        return [(vals[2 * i] + vals[2 * i + 1]) / 2 for i in range(n)]
    return {
        "demand_gw": hourly([(r.nd + r.embedded + r.station_load) / 1e3 for r in rows]),
        "kept_mw": {"nuclear": hourly([r.nuclear for r in rows]), "pumped_storage": hourly([r.ps_gen for r in rows]),
                    "imports": hourly([r.imports for r in rows]), "exports": hourly([-r.exports for r in rows]),
                    "pumping": hourly([-r.pumping for r in rows])},
        "hydro_mw": hourly(list(hydro)),
        "station_load_gw": hourly([r.station_load / 1e3 for r in rows]),
        "volume_twh": sum(r.volume for r in rows) / 2e6,
        "month": [rows[2 * i].day.month for i in range(n)],
        "std_curve_gw": [(r.nd + r.embedded + r.station_load + r.pumping + r.exports) / 1e3 for r in rows],
        "std_kept_gw": [(r.nuclear + r.ps_gen) / 1e3 for r in rows],
    }


def forward_2025_own(order: str, *, hydro_in_existing: bool = False, station_load: bool = True, prices=None,
                     kit_=None, transport=None) -> dict:
    """J1 by ruling C39: the forward rules (the 2025 station list, EGC 2023, 2025's yearly fuel and transport, No.
    1's standard alone with no join, the keep-or-close step, `order` as named) on v4-s43's own 2025 series
    (`own_series_2025`). Station load is in the fleet's load, as in v4-s43, and its cost is taken off at the hour's
    stand-in price (No. 1 takes it off the bill at the market price). Beside: `station_load=False` runs without it;
    `hydro_in_existing` takes hydro off the existing plant's output instead of the load (No. 1's place). `prices`
    ({gas, coal, oil}), `kit_` and `transport` replace 2025's for J3's steps."""
    from gascf.forward import keep_close, kit, standard, stations
    s = own_series_2025()
    sl = s["station_load_gw"] if station_load else [0.0] * 8760
    curve = s["demand_gw"] if station_load else [d - x for d, x in zip(s["demand_gw"], s["station_load_gw"])]
    w = standard.CENTRAL_WEATHER
    std_curve = s["std_curve_gw"] if station_load else None
    if std_curve is None:
        from gascf import residual_neso as rn
        std_curve = [(r.nd + r.embedded + r.pumping + r.exports) / 1e3 for r in rn.residual_neso_year(2025)]
    req = standard.requirement({w: std_curve}, {w: s["std_kept_gw"]}, 0.0, "no1", join=False)
    p = prices or prices_2025()
    hydro = [0.0] * 8760 if hydro_in_existing else s["hydro_mw"]
    r, _ = keep_close.step(2025, curve, kept_mw=s["kept_mw"], hydro_mw=hydro, survivors=stations.fleet_2025(),
                           kit=kit_ or kit.join_kit_2025(), prices={q: p[q] for q in ("gas", "coal", "oil")},
                           transport=transport or transport_2025(), listed_required_gw=req["listed_required_gw"],
                           order=order)
    c = r["cost"]
    sl_cost = sum(x * 1e3 * pr for x, pr in zip(sl, r["price_gbp_mwh"])) / 1e6
    sl_twh = sum(sl) / 1e3
    return {
        "order": order, "join": False, "series": "v4-s43's own (C39)", "station_load": station_load,
        "hydro_in_existing": hydro_in_existing, "volume_twh": s["volume_twh"],
        "sizing_peak_gw": req["sizing_peak_gw"], "firm_requirement_gw": req["firm_requirement_gw"],
        "cost_power_gbp_m": c["power_gbp_m"] - sl_cost, "cost_kept_gbp_m": c["kept_gbp_m"],
        "station_load_cost_gbp_m": sl_cost, "station_load_twh": sl_twh,
        "pay_existing_gbp_m": c["existing_gbp_m"] + c["hydro_gbp_m"] - sl_cost, "pay_kept_gbp_m": c["kept_gbp_m"],
        "existing_twh": (sum(e["mwh"] for e in r["existing"].values()) + r["hydro_mwh"]) / 1e6 - sl_twh,
        "hydro_twh": sum(s["hydro_mw"]) / 1e6, "kept_twh": sum(r["kept_mwh"].values()) / 1e6,
        "shortfall_paid_gbp_m": c["shortfall_paid_gbp_m"], "spare_gbp_m": c["spare_gbp_m"], "new_gbp_m": c["new_gbp_m"],
        "new_hourly_mw": list(r["new_hourly_mw"]), "month": s["month"], "new_gas_burn_mwh": r["new"]["gas_burn_mwh"],
        "gas_gbp_mwh": p["gas"], "price_gbp_mwh": r["price_vw_gbp_mwh"],
        "new_block": {q: r["new"][q] for q in ("ccgt_mw", "ocgt_mw", "coal_mw", "spare_mw")}, "spare_mw": r["spare_mw"],
        "price_setter_hours": r["price_setter_hours"],
    }


J3_PARTS = ("pricing_rule", "fuel_path", "cost_edition", "demand")


def j3(order: str, *, reading, sizewell_b_close: int = SIZEWELL_B_ANY) -> dict:
    """J3 (§12): the step in the cost of power (`cost.power` + `cost.kept`, £m, 2024 prices) from v4-s43's 2025 to the
    forward model's 2026 (route a, whole, central, `order` as named), split one at a time in the design's order:
    1. the pricing rule: the forward rules on 2025's own inputs (J1 by C39) less v4-s43's 2025;
    2. the fuel path: the same with DESNZ's 2026 reference fuel prices and the held 2026/27 gas transport in place
       of 2025's actual prices and transport;
    3. the cost edition: the same with 2026's price list (`central`) in place of EGC 2023;
    4. demand: the forward model's own 2026 less that, i.e. 2026's curve, kept output placed by the forward rules,
       the standard with C31's join, and the 2026 nuclear in place of 2025's own series (the rest of the step).
    Sizewell B's closing year does not touch 2026 (both answers are later); it is passed by name. `reading` is the
    block's reading of the demand (C43 to C45)."""
    from gascf.forward import fuel as FU
    from gascf.forward import price_list as PL
    from gascf.forward import runs as R

    def total(g):
        return g["cost_power_gbp_m"] + g["cost_kept_gbp_m"]
    s0 = no1_2025()["cost_power_gbp_m"]
    s1 = total(forward_2025_own(order))
    p26 = {"gas": FU.gas_gbp_mwh(2026, "reference"), "coal": FU.coal_gbp_mwh(2026, "reference"),
           "oil": FU.oil_gbp_mwh(2026, "reference")}
    s2 = total(forward_2025_own(order, prices=p26, transport=FU.transport()))
    s3 = total(forward_2025_own(order, prices=p26, transport=FU.transport(), kit_=PL.price_list("central", 2026).kit))
    q = R.run("a", "whole", "central", sizewell_b_close=sizewell_b_close, order=order, years=[2026],
              **reading.as_dict())["years"][2026]
    s4 = q["cost.power.real"] + q["cost.kept.real"]
    return {"order": order, "year": 2026, "from_gbp_m": s0, "to_gbp_m": s4,
            "steps_gbp_m": {"v4_s43_2025": s0, "forward_rules_2025": s1, "fuel_2026": s2, "edition_2026": s3,
                            "forward_2026": s4},
            "parts_gbp_m": {"pricing_rule": s1 - s0, "fuel_path": s2 - s1, "cost_edition": s3 - s2,
                            "demand": s4 - s3},
            "fuel_2026": p26, "fuel_2025": {k: v for k, v in prices_2025().items() if k in ("gas", "coal", "oil")}}


WORDS = {
    "fwd.words.join.j1.result": (
        "The first join test: the forward model's rules for pricing and running the plant are run for 2025 on the "
        "load the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station "
        "load, pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel "
        "prices, the cost set in force in 2025 and Report No. 1's reliability standard alone, and compared with "
        "Report No. 1's own 2025 as first published: the volume, the peak the fleet is sized on and the firm capacity "
        "it needs, then the cost of power, its difference split into five causes taken one at a time. Report No. 1's "
        "2025 cost of power as now corrected is lower: the correction takes a larger sum off the normal system's "
        "price of power for the net-zero part of power stations' grid charges."),
    "fwd.words.join.j1.on_customer_demand": (
        "The same test run instead on 2025's actual customer demand (national demand plus embedded wind and solar), "
        "with nuclear, imports and pumped storage placed by the forward model's own rules: it mixes the forward "
        "demand rule, which the second join test measures, into the first, and is printed beside for that reason."),
    "fwd.words.join.j1.on_customer_demand_with_join": (
        "The forward model's own rule for the peak the fleet is sized on, with the fixed amount that joins it to 2025 "
        "added, run on 2025's actual customer demand with nuclear and pumped storage placed by the forward rules, "
        "beside Report No. 1's own 2025 peak: the one result that tests the forward rule for the peak on 2025's real "
        "demand."),
    "fwd.words.join.j3": (
        "The step from Report No. 1's 2025 cost of power as first published to the forward model's 2026, split one "
        "part at a time into "
        "the pricing rule (the forward rules on 2025's own inputs), the fuel path (the government's 2026 fuel prices "
        "in place of 2025's actual prices), the cost set (the 2026 price list in place of the one in force in 2025) "
        "and demand (2026's demand, with nuclear, imports and pumped storage placed by the forward rules)."),
}
