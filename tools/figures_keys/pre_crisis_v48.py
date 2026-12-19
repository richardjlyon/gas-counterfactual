"""Figures keys for v4-s48 Pre-Crisis Remediation (Rulings D1-D4, M1-01..M1-13):
- Paired Whole GB Energy Bill (Electricity + Gross Non-Power Gas) headlines and negative years (D2);
- 2022-23 LNG-bottleneck (e_s = 0, e = 0.169) sensitivity (D2);
- Co-equal UK-unilateral policy scenario (EU ETS retained 2005-2020) and exact EU ETS / UK ETS / CPS breakdown (D3);
- HMRC Electricity Generator Levy receipts and wider-economy net-tax welfare reconciliation (D3);
- True multi-parameter Combined Scenario Range (D4).
"""
from __future__ import annotations

from gascf.figures import PRICE_BASE_LABEL, to_2024

Y02_24 = [str(y) for y in range(2002, 2025)]


def _m(label, run_field, units="£bn, 2024 prices", basis="modelled", period="2002-2024", provisional=False, **extra):
    return {"label": label, "basis": basis, "provisional": provisional, "ticket": "v4-s48",
            "run_field": run_field, "units": units, "period": period, "price_base": PRICE_BASE_LABEL,
            "status": "SOURCED", "print": True, **extra}


_SPECS = {
    # Ruling D2: Whole GB Energy Bill (Electricity + Gross Non-Power Gas) paired headline
    "whole_energy_bill_2002_24_gbp_bn": _m(
        "Whole GB energy bill gap (electricity gap less Reliable Britain's gross non-power gas heating/industrial "
        "bill increase), 2002-24", "Σ2002-24 (gap - non_power_gas.gross)", basis="estimated"),
    "whole_energy_bill_2022_gbp_bn": _m(
        "Whole GB energy bill gap (electricity + gross non-power gas), 2022 (negative = Net-Zero cheaper)",
        "gap[2022] - non_power_gas.years[2022].gross", basis="estimated", period="2022"),
    "whole_energy_bill_2024_gbp_bn": _m(
        "Whole GB energy bill gap (electricity + gross non-power gas), 2024",
        "gap[2024] - non_power_gas.years[2024].gross", basis="estimated", period="2024"),
    "whole_energy_bill_2025p_gbp_bn": _m(
        "Whole GB energy bill gap (electricity + gross non-power gas), 2025 (provisional)",
        "gap[2025] - non_power_gas.year_2025p.gross", basis="estimated", period="2025", provisional=True),
    "whole_energy_bill_negative_years": _m(
        "Calendar years in 2002-24 where whole GB energy bill gap is negative (Net-Zero cheaper incl. gross gas bills)",
        "[y for y in 2002-24 if gap[y] - non_power_gas[y].gross < 0]", units="years", basis="estimated"),
    "npg_lng_bottleneck_2022_23_gross_2002_24_gbp_bn": _m(
        "Gross non-power gas bill increase under 2022-23 NW Europe LNG bottleneck (e_s = 0, e = 0.169 in 2022-23), 2002-24",
        "non_power_gas.lng_bottleneck_2022_23.gross_2002_24_gbp_bn_real", basis="estimated"),
    "whole_energy_bill_lng_bottleneck_2022_24_gbp_bn": _m(
        "Whole GB energy bill gap with 2022-23 LNG bottleneck (e = 0.169 applied consistently to power-station and non-power gas in 2022-23), 2002-24",
        "pre_crisis_v49.lng_bottleneck_consistent.whole_energy_bill_2002_24_real_bn", basis="estimated"),
    "whole_energy_bill_lng_bottleneck_2022_gbp_bn": _m(
        "Whole GB energy bill gap in 2022 with 2022-23 LNG bottleneck (e = 0.169 applied consistently to power-station and non-power gas)",
        "pre_crisis_v49.lng_bottleneck_consistent.whole_energy_bill_2022_real_bn", basis="estimated", period="2022"),
    # Ruling D3: UK-unilateral scenario, EU ETS / UK ETS / CPS breakdown, and HMRC EGL / welfare reconciliation
    "uk_unilateral_policy_2002_24_gbp_bn": _m(
        "Co-equal UK-unilateral policy scenario (EU ETS 2005-2020 retained in both worlds; UK CPS + UK ETS removed), "
        "electricity bills 2002-24", "pre_crisis_v48.uk_unilateral_policy.headline_2002_24_real_bn"),
    "uk_unilateral_policy_whole_energy_bill_2002_24_gbp_bn": _m(
        "Co-equal UK-unilateral policy scenario (EU ETS 2005-2020 retained), whole GB energy bills 2002-24",
        "pre_crisis_v48.uk_unilateral_policy.whole_energy_bill_2002_24_real_bn", basis="estimated"),
    "uk_unilateral_policy_change_gbp_bn": _m(
        "Change from central electricity headline when EU ETS (2005-2020) is retained in both worlds, 2002-24",
        "pre_crisis_v48.uk_unilateral_policy.change_vs_central_2002_24_real_bn"),
    "nz1c_eu_ets_2002_24_gbp_bn": _m(
        "Carbon in the wholesale power price from EU ETS (2005-2020), 2002-24",
        "pre_crisis_v48.nz1c_breakdown.totals_2002_24_real_bn.eu_ets"),
    "nz1c_uk_ets_2002_24_gbp_bn": _m(
        "Carbon in the wholesale power price from UK ETS (2021-2024), 2002-24",
        "pre_crisis_v48.nz1c_breakdown.totals_2002_24_real_bn.uk_ets"),
    "nz1c_cps_2002_24_gbp_bn": _m(
        "Carbon in the wholesale power price from UK Carbon Price Support (2013-2024), 2002-24",
        "pre_crisis_v48.nz1c_breakdown.totals_2002_24_real_bn.cps"),
    "egl_receipts_2023_24_gbp_bn": _m(
        "HMRC Electricity Generator Levy receipts (CY 2023-2024), 2024 prices",
        "pre_crisis_v48.egl_receipts.total_2023_24_real_bn", basis="measured", period="2023-2024"),
    "welfare_net_tax_2002_24_gbp_bn": _m(
        "Wider-economy tax-excluded reconciliation (central less carbon price receipts, less domestic VAT, less "
        "HMRC Electricity Generator Levy, less net non-power gas cost), 2002-24",
        "headline - NZ1c_tax - wf_vat - egl - npg_net", basis="estimated"),
    # Ruling D4: Multi-parameter Combined Scenario Range
    "headline_combined_low_gbp_bn": _m(
        "Combined scenario low bound (coherent joint downside build: actual closures, no gen_nz_charge, kept_price=actual, "
        "RPI-X grid, NAO max balancing, high margin), 2002-24", "pre_crisis_v48.combined_range.low.headline_2002_24_real_bn"),
    "headline_combined_high_gbp_bn": _m(
        "Combined scenario high bound (coherent joint upside build: Krichene 1974-2004 feedback, full CM, low renewal, "
        "high balancing, cash-frozen 2001 CCL/OTR, low margin), 2002-24",
        "pre_crisis_v48.combined_range.high.headline_2002_24_real_bn"),
    "headline_combined_range_text": _m(
        "Combined scenario range formatted text (2002-24, 2024 prices)",
        "pre_crisis_v48.combined_range", units="text"),
}
DECLARED: dict = {}


def values(run: dict) -> dict:
    from tools.figures_keys import core, non_power_gas as npg_keys
    DECLARED.clear()
    b = run.get("pre_crisis_v48")
    npg_g = npg_keys.gross_and_lng_2024(run)
    if b is None or npg_g is None or "gap" not in run:
        return {}
    DECLARED.update(_SPECS)
    bn = lambda v: to_2024(v * 1e3, run) / 1e3  # noqa: E731
    gap_y = {y: bn(run["gap"][y]["national_gbp_bn_real"]) for y in Y02_24}
    gap_25 = bn(run["gap"]["2025"]["national_gbp_bn_real"])
    npg_g_y = npg_g["gross_by_year"]
    npg_g_25 = npg_g["gross_2025p"]
    web_y = {y: gap_y[y] - npg_g_y[y] for y in Y02_24}
    elec_02_24 = sum(gap_y.values())
    lng_gross_02_24 = npg_g["lng_gross_2002_24"]
    lng_gross_22 = npg_g["lng_gross_2022"]

    uk_u = b["uk_unilateral_policy"]
    nz1c = b["nz1c_breakdown"]["totals_2002_24_real_bn"]
    egl_23_24 = bn(b["egl_receipts"]["total_2023_24_real_bn"])
    cr = b["combined_range"]
    cr_lo = bn(cr["low"]["headline_2002_24_real_bn"])
    cr_hi = bn(cr["high"]["headline_2002_24_real_bn"])

    cv = core.values(run)
    npg_net = npg_keys.values(run)["npg_estimate_2002_24_central_gbp_bn"]
    welfare = elec_02_24 - cv["carbon_price_receipts_2002_24_gbp_bn"] - cv["wf_vat_gbp_bn"] - egl_23_24 - npg_net

    lng49 = (run.get("pre_crisis_v49") or {}).get("lng_bottleneck_consistent")
    web_lng_02_24 = bn(lng49["whole_energy_bill_2002_24_real_bn"]) if lng49 else elec_02_24 - lng_gross_02_24
    web_lng_22 = bn(lng49["whole_energy_bill_2022_real_bn"]) if lng49 else gap_y["2022"] - lng_gross_22

    return {
        "whole_energy_bill_2002_24_gbp_bn": sum(web_y.values()),
        "whole_energy_bill_2022_gbp_bn": web_y["2022"],
        "whole_energy_bill_2024_gbp_bn": web_y["2024"],
        "whole_energy_bill_2025p_gbp_bn": gap_25 - npg_g_25,
        "whole_energy_bill_negative_years": [int(y) for y in Y02_24 if web_y[y] < 0],
        "npg_lng_bottleneck_2022_23_gross_2002_24_gbp_bn": lng_gross_02_24,
        "whole_energy_bill_lng_bottleneck_2022_24_gbp_bn": web_lng_02_24,
        "whole_energy_bill_lng_bottleneck_2022_gbp_bn": web_lng_22,
        "uk_unilateral_policy_2002_24_gbp_bn": bn(uk_u["headline_2002_24_real_bn"]),
        "uk_unilateral_policy_whole_energy_bill_2002_24_gbp_bn": bn(uk_u["whole_energy_bill_2002_24_real_bn"]),
        "uk_unilateral_policy_change_gbp_bn": bn(uk_u["change_vs_central_2002_24_real_bn"]),
        "nz1c_eu_ets_2002_24_gbp_bn": bn(nz1c["eu_ets"]),
        "nz1c_uk_ets_2002_24_gbp_bn": bn(nz1c["uk_ets"]),
        "nz1c_cps_2002_24_gbp_bn": bn(nz1c["cps"]),
        "egl_receipts_2023_24_gbp_bn": egl_23_24,
        "welfare_net_tax_2002_24_gbp_bn": welfare,
        "headline_combined_low_gbp_bn": cr_lo,
        "headline_combined_high_gbp_bn": cr_hi,
        "headline_combined_range_text": f"£{cr_lo:.1f}bn to £{cr_hi:.1f}bn",
    }
