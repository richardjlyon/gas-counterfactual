"""Run-file block `pre_crisis_v48` (v4-s48 Pre-Crisis Remediation, Rulings D1-D4):
exports the co-equal UK-unilateral (EU ETS retained 2005-2020) scenario, the exact EU ETS / UK ETS / CPS
breakdown of NZ1c, HMRC Electricity Generator Levy receipts (CY 2023-2025), and the true joint Combined
Scenario Range (coherent multi-parameter low and high builds capturing parameter interactions).
"""
from __future__ import annotations

from dataclasses import fields, replace

from gascf import bills as B
from gascf import non_power_gas as npg
from gascf import subsidies


def _settings_diff(s: B.Settings) -> dict:
    return {f.name: getattr(s, f.name) for f in fields(s) if getattr(s, f.name) != getattr(B.CENTRAL, f.name)}


def _nz1c_breakdown() -> dict:
    """Exact decomposition of NZ1c into EU ETS (2005-2020), UK ETS (2021-2025) and UK CPS (2013-2025),
    by calendar year (nominal £m and run-base real £bn), summing identically to NZ1c."""
    V = B.v_monthly()
    C = B.c_marg("all_climate")
    years = {}
    for y in B.YEARS:
        eu = uk = cps = 0.0
        for m in range(1, 13):
            k = (y, m)
            v = V[k]
            row = C[k]
            eu += row.get("eu_ets_gbp_mwh", 0.0) * v
            uk += row.get("uk_ets_gbp_mwh", 0.0) * v
            cps += row.get("cps_gbp_mwh", 0.0) * v
        years[str(y)] = {
            "eu_ets_gbp_m_nominal": eu,
            "uk_ets_gbp_m_nominal": uk,
            "cps_gbp_m_nominal": cps,
            "total_gbp_m_nominal": eu + uk + cps,
            "eu_ets_gbp_bn_real": B.real(eu, y) / 1e3,
            "uk_ets_gbp_bn_real": B.real(uk, y) / 1e3,
            "cps_gbp_bn_real": B.real(cps, y) / 1e3,
            "total_gbp_bn_real": B.real(eu + uk + cps, y) / 1e3,
        }
    y02_24 = [str(y) for y in range(2002, 2025)]
    return {
        "years": years,
        "totals_2002_24_real_bn": {
            "eu_ets": sum(years[y]["eu_ets_gbp_bn_real"] for y in y02_24),
            "uk_ets": sum(years[y]["uk_ets_gbp_bn_real"] for y in y02_24),
            "cps": sum(years[y]["cps_gbp_bn_real"] for y in y02_24),
            "total": sum(years[y]["total_gbp_bn_real"] for y in y02_24),
        },
        "money": "real in run price base (CPIH £bn); nominal £m",
    }


def _egl_block() -> dict:
    egl = subsidies.egl_receipts_cy()
    years = {}
    for y in B.YEARS:
        nom = float(egl.get(y, 0.0))
        years[str(y)] = {"gbp_m_nominal": nom, "gbp_bn_real": B.real(nom, y) / 1e3}
    y02_24 = [str(y) for y in range(2002, 2025)]
    return {
        "years": years,
        "total_2023_24_real_bn": sum(years[y]["gbp_bn_real"] for y in y02_24),
        "total_2025p_real_bn": years["2025"]["gbp_bn_real"],
        "source_id": subsidies.SRC_HMRC_EGL,
    }


def _uk_unilateral_block(built: dict) -> dict:
    s = replace(B.CENTRAL, carbon_policy="uk_unilateral")
    run = B.build(s)
    nb = npg.block(run)
    y02_24 = [str(y) for y in range(2002, 2025)]
    gap_by_y = {str(y): run[y]["totals"]["gap_real_bn"] for y in B.YEARS}
    tot_elec = sum(gap_by_y[y] for y in y02_24)
    tot_npg_gross = nb["totals"]["2002-2024"]["gross"]
    central_elec = sum(built[y]["totals"]["gap_real_bn"] for y in range(2002, 2025))
    return {
        "settings": _settings_diff(s),
        "description": "UK-unilateral policy scenario (Ruling D3): EU ETS (2005-2020) retained in both worlds; "
                       "only UK Carbon Price Support (2013-2025) and UK ETS (2021-2025) removed in Reliable Britain.",
        "gap_real_bn": gap_by_y,
        "headline_2002_24_real_bn": tot_elec,
        "change_vs_central_2002_24_real_bn": tot_elec - central_elec,
        "npg_gross_2002_24_real_bn": tot_npg_gross,
        "whole_energy_bill_2002_24_real_bn": tot_elec - tot_npg_gross,
    }


def _combined_range_block(built: dict) -> dict:
    lo_s, hi_s = B.combined_scenario_settings()
    uk_lo_s = B.uk_unilateral_combined_low_settings()
    lo_b, hi_b, uk_lo_b = B.build(lo_s), B.build(hi_s), B.build(uk_lo_s)
    y02_24 = range(2002, 2025)
    lo_y = {str(y): lo_b[y]["totals"]["gap_real_bn"] for y in B.YEARS}
    hi_y = {str(y): hi_b[y]["totals"]["gap_real_bn"] for y in B.YEARS}
    uk_lo_y = {str(y): uk_lo_b[y]["totals"]["gap_real_bn"] for y in B.YEARS}
    return {
        "low": {
            "settings": _settings_diff(lo_s),
            "gap_real_bn": lo_y,
            "headline_2002_24_real_bn": sum(lo_y[str(y)] for y in y02_24),
        },
        "uk_unilateral_low": {
            "settings": _settings_diff(uk_lo_s),
            "gap_real_bn": uk_lo_y,
            "headline_2002_24_real_bn": sum(uk_lo_y[str(y)] for y in y02_24),
        },
        "high": {
            "settings": _settings_diff(hi_s),
            "gap_real_bn": hi_y,
            "headline_2002_24_real_bn": sum(hi_y[str(y)] for y in y02_24),
        },
    }


def block(built: dict) -> dict:
    return {
        "uk_unilateral_policy": _uk_unilateral_block(built),
        "nz1c_breakdown": _nz1c_breakdown(),
        "egl_receipts": _egl_block(),
        "combined_range": _combined_range_block(built),
    }


from gascf import export_v4 as _X  # noqa: E402

_X.register_block("pre_crisis_v48", block)
