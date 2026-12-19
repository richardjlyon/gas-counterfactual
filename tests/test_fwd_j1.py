"""J1, the join on 2025's own inputs (forward-spec.md §12, J1; the conductor's note "For stage 5 (J1)").

Seam: `gascf.forward.j1`'s public functions. Expected values are hand sums typed from the released v4-s43 run file's
2025 rows (`out/v4/2026-10-24-s43.json`, `fleet["2025"]` and `bills["2025"]`'s GO1 and GO1k, cash of 2025) and No. 1's
CPIH (132.9 / 138.0), never the module's own formula.
"""
from __future__ import annotations

import pytest

from gascf.forward.demand import Reading

K = 132.9 / 138.0          # 2025 cash to 2024 prices, No. 1's CPIH (ONS L522)
GO1, GO1K = 19534.47880246905, 5253.20608934779
MOE_F, MOE_K = 4930.176484598187, 1039.039228431252
GFB_F, GFB_K, GFB_COST = 2335.882269125921, 696.2327782058295, 5.068704386171021
MARKET, FOSSIL_TWH, KEPT_TWH = 11775.20895585468, 207.24187468938604, 62.06612260000001
SL_UNBILLED = 95.40018933296486 * 207.58523440000002 - GO1      # the station load's cost No. 1 takes off GO1


def test_no1_2025_is_v4_s43s_cost_of_power_and_its_parts_in_2024_prices():
    from gascf.forward import j1
    n = j1.no1_2025()
    assert n["cost_power_gbp_m"] == pytest.approx((GO1 + GO1K) * K, rel=1e-12)
    assert n["uplift_gbp_m"] == pytest.approx((MOE_F + MOE_K) * K, rel=1e-12)
    assert n["feedback_gbp_m"] == pytest.approx((GFB_F + GFB_K + GFB_COST) * K, rel=1e-12)
    # the actual price less carbon as No. 1 applies it (the generators' net-zero charge off), per MWh
    assert n["price_existing_gbp_mwh"] == pytest.approx((MARKET + SL_UNBILLED) / FOSSIL_TWH * K, rel=1e-12)
    assert n["price_kept_gbp_mwh"] == pytest.approx((GO1K - MOE_K - GFB_K) / KEPT_TWH * K, rel=1e-12)
    assert n["keep_pay_gbp_m"] == 0.0                     # kept coal's pay, max(0, fixed - margin): nil in 2025
    assert n["volume_twh"] == 264.899257
    assert n["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-15)
    assert n["firm_requirement_gw"] == pytest.approx(44.08795758918727, rel=1e-15)
    assert n["station_load_gbp_m"] == pytest.approx(SL_UNBILLED * K, rel=1e-12)


def test_actual_2025_is_no1s_own_half_hourly_demand_by_hour():
    """Customer demand (national demand plus embedded wind and solar) as v4-s43 holds it, two half-hours to an hour:
    it sums to v4-s43's 2025 volume (264.899257 TWh, `years[2025].volume_twh`), its highest hour falls on 9 January
    (C31: 2025's own highest customer demand, 48.14 GW, was on 9 January), and every hour carries its month."""
    from gascf.forward import j1
    a = j1.actual_2025()
    assert len(a["demand_gw"]) == len(a["month"]) == len(a["station_load_gw"]) == 8760
    assert sum(a["demand_gw"]) / 1e3 == pytest.approx(264.899257, rel=1e-6)
    h = max(range(8760), key=lambda i: a["demand_gw"][i])
    assert a["day"][h].isoformat() == "2025-01-09"
    assert 47.0 < a["demand_gw"][h] <= 48.14 + 0.005
    assert [a["month"].count(m) for m in (1, 2, 12)] == [744, 672, 744]
    assert sum(a["station_load_gw"]) / 1e3 == pytest.approx(4.7521, rel=1e-4)      # fleet["2025"]: 4.752 TWh


def _made_up_forward():
    # a made-up 2025 forward result: two hours, one in January and one in February
    return {"cost_power_gbp_m": 1000.0, "cost_kept_gbp_m": 300.0, "pay_existing_gbp_m": 800.0, "pay_kept_gbp_m": 300.0,
            "existing_twh": 10.0, "kept_twh": 5.0, "shortfall_paid_gbp_m": 40.0,
            "new_hourly_mw": [1000.0, 3000.0], "month": [1, 2], "new_gas_burn_mwh": 10000.0, "gas_gbp_mwh": 30.0}


def _made_up_no1():
    return {"cost_power_gbp_m": 1500.0, "price_existing_gbp_mwh": 90.0, "price_kept_gbp_mwh": 70.0,
            "uplift_gbp_m": 200.0, "feedback_gbp_m": 100.0, "keep_pay_gbp_m": 5.0}


def test_the_five_causes_one_at_a_time_in_the_designs_order_by_hand():
    """By hand: F0 = 1,000 + 300 = 1,300; the difference 1,300 - 1,500 = -200.
    (1) the actual price less carbon on existing plant and kept output in place of the stand-in:
        90 x 10 + 70 x 5 - (800 + 300) = 1,250 - 1,100 = +150;
    (2) the uplift +200; (3) the feedback +100;
    (4) monthly gas on new plant's 4,000 MWh, burning 10,000 / 4,000 = 2.5 MWh of gas each: January 32, February 27
        against the year's 30: 1,000 x 2 x 2.5 + 3,000 x (-3) x 2.5 = 5,000 - 22,500 = -17,500 £ = -0.0175 £m;
    (5) keep-or-close: No. 1's kept coal pay 5 in place of the shortfall paid 40: -35.
    Each cause is given as the forward rules' cost of power less v4-s43's that it accounts for, so the sign of each
    switch above is turned round: -150, -200, -100, +0.0175, +35; the remainder is the difference less the five:
    -200 - (-414.9825) = +214.9825."""
    from gascf.forward import j1
    d = j1.decompose(_made_up_forward(), _made_up_no1(), monthly_gas={1: 32.0, 2: 27.0})
    assert d["forward_gbp_m"] == 1300.0 and d["no1_gbp_m"] == 1500.0 and d["difference_gbp_m"] == -200.0
    assert list(d["causes_gbp_m"]) == ["stand_in_price", "uplift", "feedback", "monthly_fuel", "keep_or_close"]
    c = d["causes_gbp_m"]
    assert c["stand_in_price"] == pytest.approx(-150.0)
    assert c["uplift"] == -200.0 and c["feedback"] == -100.0
    assert c["monthly_fuel"] == pytest.approx(0.0175)
    assert c["keep_or_close"] == pytest.approx(35.0)
    assert d["remainder_gbp_m"] == pytest.approx(214.9825)
    assert sum(c.values()) + d["remainder_gbp_m"] == pytest.approx(d["difference_gbp_m"])
    assert d["remainder_share"] == pytest.approx(214.9825 / 200.0)


@pytest.mark.parametrize("fwd, no1, a_ok", [
    ({"volume_twh": 100.5, "sizing_peak_gw": 50.4, "firm_requirement_gw": 40.3},
     {"volume_twh": 100.0, "sizing_peak_gw": 50.0, "firm_requirement_gw": 40.0}, True),       # 0.5%, 0.8%, 0.75%
    ({"volume_twh": 100.0, "sizing_peak_gw": 49.4, "firm_requirement_gw": 40.0},
     {"volume_twh": 100.0, "sizing_peak_gw": 50.0, "firm_requirement_gw": 40.0}, False),      # sizing peak 1.2% low
])
def test_j1_a_each_within_one_per_cent(fwd, no1, a_ok):
    from gascf.forward import j1
    d = {"difference_gbp_m": 0.0, "remainder_share": 0.0, "forward_gbp_m": 1.0, "no1_gbp_m": 1.0}
    assert j1.verdict(fwd, no1, d)["a_pass"] is a_ok


def test_j1_b_and_c_as_the_design_fixes_them():
    """(b): remainder under 5% of the difference, or the difference under 1% of v4-s43's cost of power; (c): the
    difference per MWh, each side over its own volume: 1,300 / 100 = 13.00 against 1,500 / 100 = 15.00 £/MWh,
    -13.3%, more than 10% either way."""
    from gascf.forward import j1
    q = {"volume_twh": 100.0, "sizing_peak_gw": 50.0, "firm_requirement_gw": 40.0}
    base = {"forward_gbp_m": 1300.0, "no1_gbp_m": 1500.0, "difference_gbp_m": -200.0}
    v = j1.verdict(q, q, {**base, "remainder_share": 0.049})
    assert v["b_pass"] is True
    assert v["c_per_mwh"] == pytest.approx(-2.0 / 15.0)
    assert v["c_over_10pc"] is True
    assert j1.verdict(q, q, {**base, "remainder_share": 0.051})["b_pass"] is False
    small = {"forward_gbp_m": 1490.0, "no1_gbp_m": 1500.0, "difference_gbp_m": -10.0, "remainder_share": 0.9}
    v = j1.verdict(q, q, small)                               # 10 is under 1% of 1,500 (15): passed without the split
    assert v["b_pass"] is True and v["b_without_split"] is True and v["c_over_10pc"] is False


@pytest.mark.parametrize("order", ["existing_first", "cheapest_first"])
def test_the_forward_rules_on_2025s_own_inputs_hold_the_year(order):
    """The forward rules for 2025 on its actual demand: the curve is v4-s43's volume; kept output is v4-s43's
    62.066 TWh (nuclear 33.0025 + net imports 29.1383 + pumped storage 1.4373 - pumping 1.5120, the run file's
    `years[2025].nuclear_ic_ps_net_twh`); the plant Britain has, hydro (3.3659 TWh), new plant and kept output
    supply the volume; the year's fuel is 2025's actual: gas the mean of No. 1's twelve monthly prices, 30.447 £/MWh
    in cash of 2025 (x 132.9 / 138.0)."""
    from gascf.forward import j1
    f = j1.forward_2025(order, join=False)
    assert f["volume_twh"] == pytest.approx(264.899257, rel=1e-6)
    assert f["kept_twh"] == pytest.approx(62.06612260000001, rel=1e-9)
    assert f["hydro_twh"] == pytest.approx(3.365898, rel=1e-6)
    supply = f["existing_twh"] + sum(f["new_hourly_mw"]) / 1e6 + f["kept_twh"]
    assert supply == pytest.approx(f["volume_twh"], rel=1e-9)
    assert f["gas_gbp_mwh"] == pytest.approx(30.447 * K, abs=0.001 * K)
    assert f["order"] == order


def test_j1_gives_c39s_result_the_first_run_beside_and_the_two_differences():
    """J1 under an order: the result by ruling C39 (v4-s43's own series) and, beside it under its own name, the first
    run on customer demand with the forward placing of kept output; each with its causes adding with the remainder
    to the difference (forward less v4-s43); hydro's place and station load measured outside the five."""
    from gascf.forward import j1
    r = j1.j1("existing_first")
    for name in ("result", "on_customer_demand"):
        d = r[name]["decompose"]
        assert sum(d["causes_gbp_m"].values()) + d["remainder_gbp_m"] == pytest.approx(d["difference_gbp_m"])
        assert set(r[name]["verdict"]) >= {"a", "a_pass", "b_pass", "c_per_mwh", "c_over_10pc"}
        assert r[name]["forward"]["join"] is False
    assert r["result"]["forward"]["series"] == "v4-s43's own (C39)"
    assert set(r["beside_gbp_m"]) == {"station_load", "hydro_place"}

@pytest.mark.parametrize("order", ["existing_first", "cheapest_first"])
def test_j1_by_c39_hands_the_forward_rules_v4_s43s_own_2025(order):
    """Ruling C39: J1 runs on v4-s43's own 2025 series, the load on the fleet as v4-s43 holds it. The run is given
    demand with station load (ND + embedded + station load), kept output as it in fact ran, net of what it takes
    back (nuclear + pumped storage's output + imports - exports - pumping: the run file's 62.066 TWh), hydro as No. 1
    holds it; the sizing peak on v4-s43's own definition, half-hour by half-hour (demand with station load, pumping
    and exports, less nuclear and pumped storage's output: `fleet["2025"].sizing_peak_gross_gw` 47.53985882351792,
    so firm requirement 44.08795758918727), C31's fixed amount not added. What it supplies to customers (all it
    makes less station load) is v4-s43's volume, 264.899257 TWh."""
    from gascf.forward import j1
    f = j1.forward_2025_own(order)
    assert f["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-12)
    assert f["firm_requirement_gw"] == pytest.approx(44.08795758918727, rel=1e-12)
    assert f["kept_twh"] == pytest.approx(62.06612260000001, rel=1e-9)
    assert f["station_load_twh"] == pytest.approx(4.7521, rel=1e-4)
    supplied = f["existing_twh"] + sum(f["new_hourly_mw"]) / 1e6 + f["kept_twh"]     # existing_twh: SL taken off
    assert supplied == pytest.approx(264.899257, rel=1e-6)
    assert f["volume_twh"] == pytest.approx(264.899257, rel=1e-6)
    assert f["join"] is False and f["order"] == order


@pytest.mark.parametrize("order", ["existing_first", "cheapest_first"])
def test_j3_the_step_from_2025_to_2026_in_four_parts(order):
    """J3 (§12): the step from v4-s43's 2025 cost of power to the forward model's 2026 (route a, whole, central),
    split, one at a time in this order, into the pricing rule (J1's difference by C39: the forward rules on 2025's
    own inputs less v4-s43's), the fuel path (DESNZ's 2026 fuel and the held 2026/27 transport in place of 2025's
    actual), the cost edition (the 2026 price list in place of EGC 2023), and demand (2026's curve, kept output and
    standard in place of 2025's own series: the rest of the step). The four add to the step exactly; the 2025 end is
    v4-s43's GO1 + GO1k (£23,871.6m in 2024 prices, by hand above)."""
    from gascf.forward import j1
    r = j1.j3(order, reading=Reading("whole_2025", "off", "increases_only"))   # as built (C43 to C45)
    assert list(r["parts_gbp_m"]) == ["pricing_rule", "fuel_path", "cost_edition", "demand"]
    assert r["from_gbp_m"] == pytest.approx((GO1 + GO1K) * K, rel=1e-12)
    assert sum(r["parts_gbp_m"].values()) == pytest.approx(r["to_gbp_m"] - r["from_gbp_m"], rel=1e-12)
    assert r["parts_gbp_m"]["pricing_rule"] == pytest.approx(j1.j1(order)["result"]["decompose"]["difference_gbp_m"])
    assert r["order"] == order and r["year"] == 2026


def test_c42_the_forward_sizing_rule_with_c31s_amount_on_2025s_real_customer_demand():
    """C42 (B-R2): the one result that tests the forward sizing rule, with C31's fixed amount, on 2025's real
    customer demand: the first run's sizing peak (41.61 GW) plus the join (9.78 GW) = 51.39 GW against v4-s43's 47.54
    (`fleet["2025"].sizing_peak_gross_gw` 47.53985882351792), 8.1% high. The sum is made here from the run's own
    fields; the typed figures are the conductor's (C42)."""
    from gascf.forward import j1, standard
    r = j1.j1("cheapest_first")
    w = r["on_customer_demand_with_join"]
    first = r["on_customer_demand"]["forward"]["sizing_peak_gw"]
    assert w["sizing_peak_gw"] == pytest.approx(first + standard.join_gw(), rel=1e-12)
    assert w["sizing_peak_gw"] == pytest.approx(41.61 + 9.78, abs=0.01)
    assert w["v4_s43_sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-12)
    assert w["sizing_peak_share"] == pytest.approx(w["sizing_peak_gw"] / 47.53985882351792 - 1, rel=1e-12)
    assert w["sizing_peak_share"] == pytest.approx(0.081, abs=0.001)
    assert w["firm_requirement_gw"] > r["on_customer_demand"]["forward"]["firm_requirement_gw"]
