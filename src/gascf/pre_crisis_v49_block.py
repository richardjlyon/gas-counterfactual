"""Run-file block `pre_crisis_v49` (v4-s49 consolidated hardening pass):
- H2 / M-3: crisis-period M9 regression coefficients, 95% confidence interval headline bounds (low/high),
  peer-reviewed Shao-every-month headline, and `m9_ratio_mayon` headline;
- M-6: carbon pass-through sensitivity rows (gas-only marginal plant and 80% carbon pass-through);
- M-16: consistent 2022-23 NW Europe LNG-bottleneck sensitivity (e_s = 0, e = 0.169) applied simultaneously
  to power-station gas inside `gas_feedback` AND non-power gas users.
"""
from __future__ import annotations

from dataclasses import replace

from gascf import bills as B
from gascf import moe_crisis as MC
from gascf import non_power_gas as npg

Y02_24 = range(2002, 2025)


def _headline_real_bn(built: dict) -> float:
    return sum(built[y]["totals"]["gap_real_bn"] for y in Y02_24)


def _m9_sensitivities(built: dict) -> dict:
    central_h = _headline_real_bn(built)
    shao_b = B.build(replace(B.CENTRAL, moe_crisis="shao"))
    ratio_b = B.build(replace(B.CENTRAL, moe_crisis="m9_ratio_mayon"))
    # Larger uplift (R_hi) -> lower electricity gap; smaller uplift (R_lo) -> higher electricity gap
    ci_low_gap_b = B.build(replace(B.CENTRAL, moe_crisis="m9_direct_mayon_ci_hi"))
    ci_high_gap_b = B.build(replace(B.CENTRAL, moe_crisis="m9_direct_mayon_ci_lo"))
    w = MC.m9_window()
    shao_h = _headline_real_bn(shao_b)
    ratio_h = _headline_real_bn(ratio_b)
    ci_lo_h = _headline_real_bn(ci_low_gap_b)
    ci_hi_h = _headline_real_bn(ci_high_gap_b)
    return {
        "window": w,
        "shao_every_month": {
            "headline_2002_24_real_bn": shao_h,
            "change_vs_central_real_bn": shao_h - central_h,
        },
        "m9_ratio_mayon": {
            "headline_2002_24_real_bn": ratio_h,
            "change_vs_central_real_bn": ratio_h - central_h,
        },
        "m9_ci_95": {
            "low_headline_2002_24_real_bn": ci_lo_h,
            "high_headline_2002_24_real_bn": ci_hi_h,
            "low_change_vs_central_real_bn": ci_lo_h - central_h,
            "high_change_vs_central_real_bn": ci_hi_h - central_h,
            "note": "Exact joint 95% confidence interval on May 2021-Dec 2023 regression uplift (R = 2.8159, "
                    "95% CI [2.2445, 3.3874]): upper uplift bound gives lower gap; lower uplift bound gives higher gap.",
        },
    }


def _carbon_sensitivities(built: dict) -> dict:
    central_h = _headline_real_bn(built)
    gas_b = B.build(B.CENTRAL, carbon_marginal="gas")
    pt80_b = B.build(B.CENTRAL, carbon_passthrough=0.8)
    gas_h = _headline_real_bn(gas_b)
    pt80_h = _headline_real_bn(pt80_b)
    return {
        "gas_only_marginal": {
            "headline_2002_24_real_bn": gas_h,
            "change_vs_central_real_bn": gas_h - central_h,
            "gap_2024_real_bn": gas_b[2024]["totals"]["gap_real_bn"],
            "gap_2025p_real_bn": gas_b[2025]["totals"]["gap_real_bn"],
        },
        "passthrough_80pct": {
            "passthrough": 0.8,
            "headline_2002_24_real_bn": pt80_h,
            "change_vs_central_real_bn": pt80_h - central_h,
            "gap_2024_real_bn": pt80_b[2024]["totals"]["gap_real_bn"],
            "gap_2025p_real_bn": pt80_b[2025]["totals"]["gap_real_bn"],
        },
    }


def _lng_bottleneck_consistent(built: dict) -> dict:
    central_h = _headline_real_bn(built)
    lng_b = B.build(B.CENTRAL, lng_bottleneck=True)
    lng_npg = npg.block(lng_b)["lng_bottleneck_2022_23"]
    elec_02_24 = _headline_real_bn(lng_b)
    elec_22 = lng_b[2022]["totals"]["gap_real_bn"]
    elec_23 = lng_b[2023]["totals"]["gap_real_bn"]
    gross_02_24 = lng_npg["gross_2002_24_gbp_bn_real"]
    gross_22 = lng_npg["gross_2022_gbp_bn_real"]
    gross_23 = lng_npg["gross_2023_gbp_bn_real"]
    return {
        "elasticity_2022_23": npg.E_LNG_BOTTLENECK_2022_23,
        "years_applied": list(npg.LNG_BOTTLENECK_YEARS),
        "electricity_gap_2002_24_real_bn": elec_02_24,
        "electricity_gap_change_vs_central_real_bn": elec_02_24 - central_h,
        "electricity_gap_2022_real_bn": elec_22,
        "electricity_gap_2023_real_bn": elec_23,
        "npg_gross_2002_24_real_bn": gross_02_24,
        "npg_gross_2022_real_bn": gross_22,
        "npg_gross_2023_real_bn": gross_23,
        "whole_energy_bill_2002_24_real_bn": elec_02_24 - gross_02_24,
        "whole_energy_bill_2022_real_bn": elec_22 - gross_22,
        "whole_energy_bill_2023_real_bn": elec_23 - gross_23,
    }


def block(built: dict) -> dict:
    return {
        "m9_sensitivities": _m9_sensitivities(built),
        "carbon_sensitivities": _carbon_sensitivities(built),
        "lng_bottleneck_consistent": _lng_bottleneck_consistent(built),
    }


from gascf import export_v4 as _X  # noqa: E402

_X.register_block("pre_crisis_v49", block)
