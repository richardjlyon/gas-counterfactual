"""Figures keys for v4-s49 consolidated hardening pass:
- M-1: UK-unilateral combined low bound (`headline_uk_unilateral_combined_low_gbp_bn`);
- H2 / M-3: crisis regression wind/solar coefficients, 95% CI headline bounds, Shao-every-month headline,
  and `m9_ratio_mayon` headline;
- M-6: carbon pass-through sensitivity keys (gas-only marginal plant and 80% carbon pass-through);
- M-16: consistent 2022-23 LNG-bottleneck electricity gap and whole GB energy bill keys.
"""
from __future__ import annotations

from gascf.figures import PRICE_BASE_LABEL, to_2024


def _m(label, run_field, units="£bn, 2024 prices", basis="modelled", period="2002-2024", provisional=False, **extra):
    return {"label": label, "basis": basis, "provisional": provisional, "ticket": "v4-s49",
            "run_field": run_field, "units": units, "period": period, "price_base": PRICE_BASE_LABEL,
            "status": "SOURCED", "print": True, **extra}


_SPECS = {
    # M-1: UK-unilateral combined low bound
    "headline_uk_unilateral_combined_low_gbp_bn": _m(
        "UK-unilateral combined scenario low bound (EU ETS 2005-2020 retained in both worlds + joint downside switches "
        "including kept_price=actual), 2002-24",
        "pre_crisis_v48.combined_range.uk_unilateral_low.headline_2002_24_real_bn"),
    # H2 / M-3: Crisis regression coefficients and 95% CI / alternative MOE headlines
    "m9_wind_coef_gbp_mwh_per_gw": _m(
        "May 2021-Dec 2023 Prais-Winsten regression wind price coefficient",
        "pre_crisis_v49.m9_sensitivities.window.wind", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_wind_coef_ci_low": _m(
        "May 2021-Dec 2023 wind price coefficient, lower 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.wind_lo", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_wind_coef_ci_high": _m(
        "May 2021-Dec 2023 wind price coefficient, upper 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.wind_hi", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_solar_coef_gbp_mwh_per_gw": _m(
        "May 2021-Dec 2023 Prais-Winsten regression solar price coefficient",
        "pre_crisis_v49.m9_sensitivities.window.solar", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_solar_coef_ci_low": _m(
        "May 2021-Dec 2023 solar price coefficient, lower 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.solar_lo", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_solar_coef_ci_high": _m(
        "May 2021-Dec 2023 solar price coefficient, upper 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.solar_hi", units="£/MWh per GW", period="May 2021-Dec 2023",
        price_base="nominal"),
    "m9_ratio_r": _m(
        "May 2021-Dec 2023 crisis-to-Shao merit-order uplift ratio R",
        "pre_crisis_v49.m9_sensitivities.window.R", units="ratio", period="May 2021-Dec 2023",
        price_base="dimensionless"),
    "m9_ratio_r_ci_low": _m(
        "May 2021-Dec 2023 uplift ratio R, lower 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.R_lo", units="ratio", period="May 2021-Dec 2023",
        price_base="dimensionless"),
    "m9_ratio_r_ci_high": _m(
        "May 2021-Dec 2023 uplift ratio R, upper 95% CI bound",
        "pre_crisis_v49.m9_sensitivities.window.R_hi", units="ratio", period="May 2021-Dec 2023",
        price_base="dimensionless"),
    "headline_shao_every_month_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 using peer-reviewed Shao et al. (2022) merit-order uplift in every month (no M9 crisis uplift)",
        "pre_crisis_v49.m9_sensitivities.shao_every_month.headline_2002_24_real_bn"),
    "headline_m9_ratio_mayon_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 using M9 ratio rule (m9_ratio_mayon: Shao x R in May 2021-Dec 2023)",
        "pre_crisis_v49.m9_sensitivities.m9_ratio_mayon.headline_2002_24_real_bn"),
    "headline_m9_ci_low_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 at the upper 95% CI of the M9 crisis uplift (R_hi = 3.3874; lower headline bound)",
        "pre_crisis_v49.m9_sensitivities.m9_ci_95.low_headline_2002_24_real_bn"),
    "headline_m9_ci_high_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 at the lower 95% CI of the M9 crisis uplift (R_lo = 2.2445; higher headline bound)",
        "pre_crisis_v49.m9_sensitivities.m9_ci_95.high_headline_2002_24_real_bn"),
    # M-6: Carbon pass-through sensitivities
    "headline_carbon_gas_only_margin_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 with gas-only marginal plant carbon intensity in every month (M7 = 'gas')",
        "pre_crisis_v49.carbon_sensitivities.gas_only_marginal.headline_2002_24_real_bn"),
    "headline_carbon_gas_only_margin_change_gbp_bn": _m(
        "Change from central electricity headline under gas-only marginal plant carbon intensity, 2002-24",
        "pre_crisis_v49.carbon_sensitivities.gas_only_marginal.change_vs_central_real_bn"),
    "headline_carbon_passthrough_80pct_2002_24_gbp_bn": _m(
        "Electricity gap 2002-24 with 80% carbon pass-through into wholesale electricity prices",
        "pre_crisis_v49.carbon_sensitivities.passthrough_80pct.headline_2002_24_real_bn"),
    "headline_carbon_passthrough_80pct_change_gbp_bn": _m(
        "Change from central electricity headline under 80% carbon pass-through, 2002-24",
        "pre_crisis_v49.carbon_sensitivities.passthrough_80pct.change_vs_central_real_bn"),
    # M-16: Consistent LNG bottleneck on power-station + non-power gas
    "headline_lng_bottleneck_2022_23_gbp_bn": _m(
        "Electricity gap 2002-24 with 2022-23 NW Europe LNG bottleneck (e_s = 0, e = 0.169) applied to power-station gas",
        "pre_crisis_v49.lng_bottleneck_consistent.electricity_gap_2002_24_real_bn", basis="estimated"),
    "headline_lng_bottleneck_2022_23_change_gbp_bn": _m(
        "Change from central electricity headline when 2022-23 LNG bottleneck (e = 0.169) is applied to power-station gas, 2002-24",
        "pre_crisis_v49.lng_bottleneck_consistent.electricity_gap_change_vs_central_real_bn", basis="estimated"),
    "headline_lng_bottleneck_2022_gbp_bn": _m(
        "Electricity gap in 2022 with 2022-23 LNG bottleneck (e = 0.169) applied to power-station gas",
        "pre_crisis_v49.lng_bottleneck_consistent.electricity_gap_2022_real_bn", basis="estimated", period="2022"),
    "whole_energy_bill_lng_bottleneck_consistent_2002_24_gbp_bn": _m(
        "Whole GB energy bill gap 2002-24 with 2022-23 LNG bottleneck (e = 0.169) applied consistently to both power-station and non-power gas",
        "pre_crisis_v49.lng_bottleneck_consistent.whole_energy_bill_2002_24_real_bn", basis="estimated"),
    "whole_energy_bill_lng_bottleneck_consistent_2022_gbp_bn": _m(
        "Whole GB energy bill gap in 2022 with 2022-23 LNG bottleneck (e = 0.169) applied consistently to both power-station and non-power gas",
        "pre_crisis_v49.lng_bottleneck_consistent.whole_energy_bill_2022_real_bn", basis="estimated", period="2022"),
}
DECLARED: dict = {}


def values(run: dict) -> dict:
    DECLARED.clear()
    b49 = run.get("pre_crisis_v49")
    b48 = run.get("pre_crisis_v48")
    if b49 is None or b48 is None:
        return {}
    DECLARED.update(_SPECS)
    bn = lambda v: to_2024(v * 1e3, run) / 1e3  # noqa: E731
    m9 = b49["m9_sensitivities"]
    w = m9["window"]
    cs = b49["carbon_sensitivities"]
    lng = b49["lng_bottleneck_consistent"]
    uk_lo = b48["combined_range"]["uk_unilateral_low"]["headline_2002_24_real_bn"]
    return {
        "headline_uk_unilateral_combined_low_gbp_bn": bn(uk_lo),
        "m9_wind_coef_gbp_mwh_per_gw": w["wind"],
        "m9_wind_coef_ci_low": w["wind_lo"],
        "m9_wind_coef_ci_high": w["wind_hi"],
        "m9_solar_coef_gbp_mwh_per_gw": w["solar"],
        "m9_solar_coef_ci_low": w["solar_lo"],
        "m9_solar_coef_ci_high": w["solar_hi"],
        "m9_ratio_r": w["R"],
        "m9_ratio_r_ci_low": w["R_lo"],
        "m9_ratio_r_ci_high": w["R_hi"],
        "headline_shao_every_month_2002_24_gbp_bn": bn(m9["shao_every_month"]["headline_2002_24_real_bn"]),
        "headline_m9_ratio_mayon_2002_24_gbp_bn": bn(m9["m9_ratio_mayon"]["headline_2002_24_real_bn"]),
        "headline_m9_ci_low_2002_24_gbp_bn": bn(m9["m9_ci_95"]["low_headline_2002_24_real_bn"]),
        "headline_m9_ci_high_2002_24_gbp_bn": bn(m9["m9_ci_95"]["high_headline_2002_24_real_bn"]),
        "headline_carbon_gas_only_margin_2002_24_gbp_bn": bn(cs["gas_only_marginal"]["headline_2002_24_real_bn"]),
        "headline_carbon_gas_only_margin_change_gbp_bn": bn(cs["gas_only_marginal"]["change_vs_central_real_bn"]),
        "headline_carbon_passthrough_80pct_2002_24_gbp_bn": bn(cs["passthrough_80pct"]["headline_2002_24_real_bn"]),
        "headline_carbon_passthrough_80pct_change_gbp_bn": bn(cs["passthrough_80pct"]["change_vs_central_real_bn"]),
        "headline_lng_bottleneck_2022_23_gbp_bn": bn(lng["electricity_gap_2002_24_real_bn"]),
        "headline_lng_bottleneck_2022_23_change_gbp_bn": bn(lng["electricity_gap_change_vs_central_real_bn"]),
        "headline_lng_bottleneck_2022_gbp_bn": bn(lng["electricity_gap_2022_real_bn"]),
        "whole_energy_bill_lng_bottleneck_consistent_2002_24_gbp_bn": bn(lng["whole_energy_bill_2002_24_real_bn"]),
        "whole_energy_bill_lng_bottleneck_consistent_2022_gbp_bn": bn(lng["whole_energy_bill_2022_real_bn"]),
    }
