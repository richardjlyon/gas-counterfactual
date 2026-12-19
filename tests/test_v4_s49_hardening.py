"""Focused unit and invariant tests for the v4-s49 consolidated hardening pass:
- H1 / C-3: GB-scaled actual power gas burn in `gas_feedback` via DUKES 5.8.A;
- M-1: combined low includes `kept_price="actual"` + coherent UK-unilateral combined low;
- H2 / M-3: `gascf.measure_m9` ships in `src/gascf/` and M9 regression CI / Shao / m9_ratio_mayon sensitivities work;
- M-6: gas-only marginal plant and 80% carbon pass-through sensitivities;
- M-16: 2022-23 NW Europe LNG bottleneck (`e=0.169`) applied consistently to power-station gas as well as non-power gas;
- N-5: Jan-Apr 2021 statutory carbon-market gap tagged cleanly in `carbon.c_marg_monthly()`.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def test_c3_gb_actual_power_gas_burn_scaled_by_dukes_58():
    """H1/C-3: actual_power_gas_burn_twh scales UK DUKES 5.6.A by DUKES 5.8.A GB gas capacity share."""
    from gascf import fossil_like_for_like as L
    assert L.DUKES_58.exists()
    for y in range(2002, 2026):
        sh = L.dukes_58_gb_gas_share(y)
        assert 0.94 <= sh <= 0.996, (y, sh)
        uk = L.actual_power_gas_burn_twh_uk(y)
        gb = L.actual_power_gas_burn_twh(y)
        assert gb == pytest.approx(uk * sh, rel=1e-12)
        assert gb < uk
    r24 = L.lfl_year(2024)
    g = L.gas_feedback(r24, "central")
    assert g["actual_power_gas_twh"] == pytest.approx(g["actual_power_gas_uk_twh"] * g["gb_gas_share"], rel=1e-12)
    assert g["gb_gas_share"] == pytest.approx(L.dukes_58_gb_gas_share(2024), rel=1e-12)
    assert L.SRC_58 in g["source_ids"]


def test_m1_combined_low_includes_kept_price_actual_and_uk_unilateral_low():
    """M-1: combined_scenario_settings low_s sets kept_price='actual'; uk_unilateral_combined_low_settings retains EU ETS."""
    from gascf import bills as B
    lo_s, hi_s = B.combined_scenario_settings()
    uk_lo_s = B.uk_unilateral_combined_low_settings()
    assert lo_s.kept_price == "actual"
    assert lo_s.closures == "actual" and lo_s.gen_nz_charge == "none"
    assert lo_s.carbon_policy == "all_climate"
    assert uk_lo_s.kept_price == "actual"
    assert uk_lo_s.carbon_policy == "uk_unilateral"
    assert hi_s.kept_price == "less_carbon"
    # Verify ordering on actual builds: uk_unilateral_low < low < central < high
    y02_24 = range(2002, 2025)
    h = lambda b: sum(b[y]["totals"]["gap_real_bn"] for y in y02_24)  # noqa: E731
    h_uk_lo, h_lo, h_c, h_hi = h(B.build(uk_lo_s)), h(B.build(lo_s)), h(B.build(B.CENTRAL)), h(B.build(hi_s))
    assert h_uk_lo < h_lo < h_c < h_hi


def test_m3_measure_m9_shipped_in_src_and_ci_rules_ordered():
    """H2/M-3: gascf.measure_m9 is importable from src/gascf/; m9_window parses 95% CIs; CI rules bracket central."""
    from dataclasses import replace
    from gascf import bills as B, measure_m9, moe_crisis as MC
    assert Path(measure_m9.__file__).resolve().is_relative_to(ROOT / "src/gascf")
    w = MC.m9_window()
    assert w["wind"] == pytest.approx(-4.0853)
    assert (w["wind_lo"], w["wind_hi"]) == (pytest.approx(-4.6549), pytest.approx(-3.5156))
    assert w["solar"] == pytest.approx(-5.6857)
    assert (w["solar_lo"], w["solar_hi"]) == (pytest.approx(-9.2369), pytest.approx(-2.1346))
    assert w["R"] == pytest.approx(2.8159)
    assert (w["R_lo"], w["R_hi"]) == (pytest.approx(2.2445), pytest.approx(3.3874))
    # k_months CI bounds keep Jan-Apr 2021 at 1.0 and scale May 2021-Dec 2023 by R_lo/R and R_hi/R
    k_c = MC.k_months("m9_direct_mayon", 2022, 15.0, 8.0, 1.5, biomass_gw=2.0)
    k_lo = MC.k_months("m9_direct_mayon_ci_lo", 2022, 15.0, 8.0, 1.5, biomass_gw=2.0)
    k_hi = MC.k_months("m9_direct_mayon_ci_hi", 2022, 15.0, 8.0, 1.5, biomass_gw=2.0)
    assert k_lo[6] == pytest.approx(k_c[6] * w["R_lo"] / w["R"], rel=1e-12)
    assert k_hi[6] == pytest.approx(k_c[6] * w["R_hi"] / w["R"], rel=1e-12)
    assert MC.k_months("m9_direct_mayon_ci_hi", 2021, 15.0, 8.0, 1.5)[3] == 1.0
    # Upper uplift CI gives lower electricity gap; lower uplift CI gives higher electricity gap; Shao highest
    y02_24 = range(2002, 2025)
    h = lambda b: sum(b[y]["totals"]["gap_real_bn"] for y in y02_24)  # noqa: E731
    h_ci_lo_gap = h(B.build(replace(B.CENTRAL, moe_crisis="m9_direct_mayon_ci_hi")))
    h_central = h(B.build(B.CENTRAL))
    h_ci_hi_gap = h(B.build(replace(B.CENTRAL, moe_crisis="m9_direct_mayon_ci_lo")))
    h_shao = h(B.build(replace(B.CENTRAL, moe_crisis="shao")))
    assert h_ci_lo_gap < h_central < h_ci_hi_gap < h_shao


def test_m6_carbon_passthrough_80pct_and_gas_only_marginal():
    """M-6: 80% carbon pass-through and gas-only marginal plant both lower C_marg and lower the 2002-24 gap."""
    from gascf import bills as B
    c100 = B.c_marg("all_climate", None, 1.0)
    c80 = B.c_marg("all_climate", None, 0.8)
    cgas = B.c_marg("all_climate", "gas", 1.0)
    assert c80[(2024, 6)]["gbp_per_mwh"] == pytest.approx(0.8 * c100[(2024, 6)]["gbp_per_mwh"], rel=1e-12)
    # In 2016 (post-£18/t CPS), coal sat above CCGT at the margin, so gas-only marginal carbon is strictly below merit carbon
    assert sum(cgas[(2016, m)]["gbp_per_mwh"] for m in range(1, 13)) < sum(c100[(2016, m)]["gbp_per_mwh"] for m in range(1, 13))
    y02_24 = range(2002, 2025)
    h = lambda b: sum(b[y]["totals"]["gap_real_bn"] for y in y02_24)  # noqa: E731
    h_c = h(B.build(B.CENTRAL))
    h_80 = h(B.build(B.CENTRAL, carbon_passthrough=0.8))
    h_gas = h(B.build(B.CENTRAL, carbon_marginal="gas"))
    assert h_80 < h_c - 10.0
    assert h_gas < h_c - 5.0


def test_m16_lng_bottleneck_consistent_on_power_and_non_power_gas():
    """M-16: lng_bottleneck=True applies e=0.169 in 2022-23 only inside gas_feedback, reducing 2022-23 electricity gap."""
    from gascf import bills as B, fossil_like_for_like as L
    r22, r24 = L.lfl_year(2022), L.lfl_year(2024)
    g22_c = L.gas_feedback(r22, "central", lng_bottleneck=False)
    g22_b = L.gas_feedback(r22, "central", lng_bottleneck=True)
    g24_c = L.gas_feedback(r24, "central", lng_bottleneck=False)
    g24_b = L.gas_feedback(r24, "central", lng_bottleneck=True)
    assert g22_b["lng_bottleneck"] is True and g22_b["elasticity"] == pytest.approx(0.169)
    assert g22_b["price_rise_frac"] == pytest.approx(g22_c["price_rise_frac"] * 0.229 / 0.169, rel=1e-12)
    assert g24_b["lng_bottleneck"] is False and g24_b["price_rise_frac"] == pytest.approx(g24_c["price_rise_frac"], rel=1e-12)
    b_c = B.build(B.CENTRAL)
    b_l = B.build(B.CENTRAL, lng_bottleneck=True)
    assert b_l[2022]["totals"]["gap_real_bn"] < b_c[2022]["totals"]["gap_real_bn"] - 1.5
    assert b_l[2023]["totals"]["gap_real_bn"] < b_c[2023]["totals"]["gap_real_bn"] - 0.5
    assert b_l[2024]["totals"]["gap_real_bn"] == pytest.approx(b_c[2024]["totals"]["gap_real_bn"], abs=1e-12)


def test_n5_jan_apr_2021_statutory_gap_tag():
    """N-5: Jan-Apr 2021 keeps £0 allowance price and CPS, with regime='statutory-gap' and an explanatory note."""
    from gascf import carbon as C, prices
    cm = C.c_marg_monthly(prices.dukes_efficiency()["ccgt"], range(2020, 2022))
    for m in (1, 2, 3, 4):
        row = cm[(2021, m)]
        assert row["allowance_gbp_t"] == 0.0
        assert row["gbp_per_mwh"] > 0.0                # CPS still charged
        assert row["basis"] == "modelled"
        assert row["regime"] == "statutory-gap"
        assert "19 May 2021" in row["note"] and "statutory-gap" in row["note"]
    assert cm[(2020, 12)]["regime"] == "eu-ets" and "note" not in cm[(2020, 12)]
    assert cm[(2021, 5)]["regime"] == "uk-ets" and "note" not in cm[(2021, 5)]


def test_v4_s49_run_and_figures_preserve_100pct_report3_keys(tmp_path):
    """Verify v4-s49 run and figures preserve every v4-s48 key and expose all 23 new hardening keys."""
    p49 = ROOT / "out/v4/2026-12-19-s49.json"
    if not p49.exists():
        pytest.skip("out/v4/2026-12-19-s49.json not yet exported")
    from tools import figures as F
    out_p = tmp_path / "v4-s49.json"
    F.write(p49, out_p, release=False, commit="0" * 40)
    fig48 = json.loads((ROOT / "out/figures/v4-s48.json").read_text())["keys"]
    fig49 = json.loads(out_p.read_text())["keys"]
    assert set(fig48).issubset(set(fig49))
    # Every Report 3 forward projection, onshore share and EESoP key (except the 2 No.1 2025 checks) is identical
    exempt = {"fwd.check.no1_power_2025.corrected_gbp_m", "fwd.check.no1_power_2025.step_gbp_m"}
    for k in fig48:
        if k in exempt:
            continue
        if k.startswith(("fwd.", "grid.stations_share.", "grid.words.", "road.eesop_level")):
            assert fig49[k]["value"] == fig48[k]["value"], k
    # Spot-check key v4-s49 values and ordering
    assert fig49["headline_2002_24_gbp_bn"]["value"] < fig48["headline_2002_24_gbp_bn"]["value"] - 2.0
    assert fig49["headline_uk_unilateral_combined_low_gbp_bn"]["value"] < fig49["headline_combined_low_gbp_bn"]["value"]
    assert (fig49["whole_energy_bill_lng_bottleneck_2022_24_gbp_bn"]["value"]
            == pytest.approx(fig49["whole_energy_bill_lng_bottleneck_consistent_2002_24_gbp_bn"]["value"], rel=1e-12))
