"""Unit and invariant tests for v4-s48 Pre-Crisis Remediation fixes (M1-01..M1-13, Rulings D1-D4)."""
from __future__ import annotations

import csv
import sys
from dataclasses import replace
from datetime import date
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_m1_09_balancing_fy2025_estimate_handles_jan_mar_2026(tmp_path):
    """M1-09: fy2025_estimate must not crash with ZeroDivisionError when the 2025-26 CSV contains Jan-Mar 2026 rows."""
    from gascf import balancing
    p = tmp_path / "webprice_output_rf_2025-26_test.csv"
    with p.open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["Settlement Date", "Actual BSUoS Cost_GBP"])
        w.writerow(["01-04-2025", "10000000"])
        w.writerow(["15-01-2026", "12000000"])
        w.writerow(["28-02-2026", "11000000"])
    res = balancing.fy2025_estimate(partial_csv=p)
    assert res["last_day"] == date(2026, 2, 28)
    assert res["held_gbp_m"] == pytest.approx(33.0)
    assert res["gbp_m"] > 33.0


def test_m1_13_lec_not_double_gb_scaled():
    """M1-13: lec.gb_rbtech_mwh_by_cy() is already GB-only; bills must not multiply by gb_share_of_uk a second time."""
    from gascf import bills as B, ccl_baseline as cclb, deflator_cpih as dfl, lec
    built = B.build(B.CENTRAL)
    lec_cy = lec.gb_rbtech_mwh_by_cy()
    # Pick 2010 (uncapped or capped at rep_twh) and check exact formula without * gb
    y = 2010
    rep_twh = built[y]["fleet"]["renewables_replaced_twh"]
    mwh = min(lec_cy[y]["gb_rbtech_mwh"], rep_twh * 1e6)
    rate = cclb.RATE_2001 * dfl.cpih()[y] / dfl.cpih()[2001]
    want = mwh * 1e3 * rate / 1e6
    got = built[y]["on_the_road"]["nz8_lec_exempt_gbp_m"]
    assert got == pytest.approx(want, rel=1e-12)


def test_m1_05_gen_nz_charge_bsuos_only_central():
    """M1-05: central gen_nz_charge='bsuos_only' deducts BSUoS only (zero TNUoS), and 'none' is in SWITCHES."""
    from gascf import bills as B, gen_nz_charge as G
    assert B.CENTRAL.gen_nz_charge == "bsuos_only"
    assert set(G.OPTIONS) == {"none", "bsuos_only", "fossil_price"}
    assert B.GEN_NZ_NONE in B.SWITCHES
    built = B.build(B.CENTRAL)
    for y in B.YEARS:
        gnc = built[y]["fleet"]["gen_nz_charge"]
        assert gnc["tnuos_gbp_m"] == 0.0
    # Post-CMP308 (2024): generator BSUoS is also 0
    assert built[2024]["fleet"]["gen_nz_charge"]["bsuos_gbp_m"] == pytest.approx(0.0, abs=1e-9)


def test_m1_06_nz5_includes_kept_coal_when_go1_pays_zero():
    """M1-06: when kept_coal_pay != 'full' and paid_gbp_m == 0, NZ5 includes kept_coal_gw in Reliable Britain's CM."""
    from gascf import bills as B
    built = B.build(B.CENTRAL)
    for y in (2020, 2022, 2024, 2025):
        kcp = built[y]["fleet"]["kept_coal_pay"]
        cm = built[y]["cm"]
        if kcp["paid_gbp_m"] == 0.0:
            assert cm["cm_gw"] == pytest.approx(cm["split_gw"]["non_go1_gw"] + cm["split_gw"]["kept_coal_gw"], abs=1e-9)


def test_d1_biomass_moe_cpih_shao_and_three_tranche_ccgt():
    """Ruling D1: biomass GW included in MOE, Shao CPIH-indexed outside 2009-2020, 3-tranche CCGT preserves harmonic mean."""
    from gascf import fossil_like_for_like as L
    etas = L._ccgt_tranche_etas(0.50)
    mean_heat_rate = sum(1.0 / e for _, e in etas) / 3.0
    assert mean_heat_rate == pytest.approx(1.0 / 0.50, rel=1e-12)
    assert L.shao_cpih_scale(2015) == 1.0
    assert L.shao_cpih_scale(2024) == pytest.approx(1.3371, rel=1e-3)


def test_d2_non_power_gas_2002_clamp_and_2025p_negative_dq():
    """Ruling D2: 2002-03 S_uk/D > 1 clamps net to 0 (no sign flip), and 2025p handles negative dq != 0."""
    from gascf import non_power_gas as N
    built = {y: {"fleet": {"gas_feedback": {"dq_twh": -20.0 if y == 2025 else 50.0, "q_twh": 4500.0}}}
             for y in range(2002, 2026)}
    inp = {y: {"v_np_twh": 500.0, "uk_production_twh": 900.0 if y == 2002 else 400.0, "uk_demand_twh": 800.0}
           for y in range(2002, 2026)}
    sh = {y: (0.985, "modelled") for y in range(2002, 2026)}
    pr = {y: 20.0 for y in range(2002, 2026)}
    b = N.block(built, inputs=inp, shares=sh, gas_price=pr)
    assert b["years"]["2002"]["net_gbp_m_nominal"] == 0.0
    assert b["years"]["2002"]["gross_gbp_m_nominal"] > 0.0
    assert b["year_2025p"]["gross_gbp_m_nominal"] < 0.0
    assert b["lng_bottleneck_2022_23"]["elasticity_2022_23"] == pytest.approx(0.169)


def test_d3_egl_and_nz1c_exact_breakdown():
    """Ruling D3: HMRC EGL CY2023-24 = £2.215bn (2024 £); EU ETS + UK ETS + CPS == NZ1c exactly."""
    from gascf import deflator_cpih as dfl, pre_crisis_v48_block as P48, subsidies
    egl = subsidies.egl_receipts_cy()
    assert egl[2023] == pytest.approx(1137.0)
    assert egl[2024] == pytest.approx(1040.0)
    assert (dfl.to_real(egl[2023], 2023, 2024) + dfl.to_real(egl[2024], 2024, 2024)) / 1e3 == pytest.approx(2.215, abs=0.002)
    bd = P48._nz1c_breakdown()
    t = bd["totals_2002_24_real_bn"]
    assert t["eu_ets"] + t["uk_ets"] + t["cps"] == pytest.approx(t["total"], rel=1e-12)


def test_d4_ofgem_ro_gb_share_and_plain_labels_and_switches():
    """Ruling D4: Ofgem GB RO share ~98.84%, Krichene 1974 & closures='actual' in SWITCHES, kept_price plain labels fixed."""
    from gascf import bills as B, subsidies
    from tools.figures_keys import range as R
    sh = subsidies.ro_gb_share_cy()
    assert sh[2002][0] == pytest.approx(1.0)
    assert 0.988 <= sh[2024][0] <= 0.989
    assert B.FEEDBACK_KRICHENE_1974 in B.SWITCHES
    assert B.CLOSURES_ACTUAL in B.SWITCHES
    assert B.FEEDBACK_KRICHENE not in B.SWITCHES
    assert "Kept output (nuclear, imports and pumped storage)" in R.PLAIN[("kept_price", "actual")]
    assert "Kept output (nuclear, imports and pumped storage)" in R.PLAIN[("kept_price", "fleet_avg")]
    assert "Power from plant Britain had" not in R.PLAIN[("kept_price", "actual")]
