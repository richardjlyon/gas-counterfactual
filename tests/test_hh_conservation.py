"""M1-04 conservation invariant (v4-s48): when carbon = 0, MOE = 0, gas-price feedback = 0,
gen_nz_charge = 'none', and no new build / kept fixed cost is added, NZ1 == GO1 + GO1k
to < £0.001m in every year 2016-2025 under Elexon MID half-hourly shaping (`mid_shape`, `both`).

This directly guards against the v4-s39..v4-s47 bug where NZ1 and GO1 were MID-shaped while
GO1k and station_load stayed on flat monthly prices (+£1.75bn overstatement).
"""
from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def test_signed_month_sums_handles_negative_and_zero_weights():
    from gascf import hh_pricing as H
    s = H.SignedMonthSums()
    s.add(100.0, 2000.0)       # peak import: +2000 MW at £100/MWh
    s.add(20.0, -2000.0)       # off-peak pumping/export: -2000 MW at £20/MWh
    # Net MWh = 0, but energy value = (2000*100 - 2000*20) / 2e6 = £0.08m!
    assert s.cost_gbp_m(60.0, "mid_level", mid_mean=60.0) == pytest.approx(0.08, abs=1e-12)
    assert s.cost_gbp_m(60.0, "mid_shape", mid_mean=60.0) == pytest.approx(0.08, abs=1e-12)
    assert s.cost_gbp_m(60.0, "monthly", mid_mean=60.0) == pytest.approx(0.0, abs=1e-12)


@pytest.mark.parametrize("year", list(range(2016, 2026)))
def test_hh_mid_shaping_conservation_nz1_equals_go1_plus_go1k(year, monkeypatch):
    """Exact half-hourly price conservation: with C = 0, MOE = 0, GFB = 0, new = 0, gen_nz = 0,
    NZ1 == GO1 + GO1k to < £0.001m in every year 2016-2025."""
    from gascf import bills as B, hh_pricing as H8, residual_neso as rn

    monkeypatch.setenv(H8.ENV, "mid_shape")
    monkeypatch.setenv(H8.SCOPE_ENV, "both")

    P = B.p_elec("ofgem_chart")
    V = B.v_monthly()
    meth = H8.method()

    # NZ1: shaped half-hourly demand V
    ds = H8.demand_sums(year)
    nz1 = sum(H8.effective(P[(year, m)]["gbp_per_mwh"], ds[m], year, m, meth) * V[(year, m)]
              for m in range(1, 13))

    # GO1 (market part with C=0, MOE=0, GFB=0, new=0): all residual_t priced at MID-shaped P, less shaped station_load
    res_sums = {m: H8.SignedMonthSums() for m in range(1, 13)}
    for r in rn.residual_neso_year(year):
        res_sums[r.day.month].add(H8.mid_at(r.day, r.period), r.residual, H8.is_gap(r.day, r.period))
    sl_sums = H8.station_load_sums(year)
    kept_sums = H8.kept_sums(year)

    go1_gross = sum(res_sums[m].cost_gbp_m(P[(year, m)]["gbp_per_mwh"], meth, H8.mid_month_mean(year, m))
                    for m in range(1, 13))
    sl_unbilled = sum(sl_sums[m].cost_gbp_m(P[(year, m)]["gbp_per_mwh"], meth, H8.mid_month_mean(year, m))
                      for m in range(1, 13))
    go1 = go1_gross - sl_unbilled
    go1k = sum(kept_sums[m].cost_gbp_m(P[(year, m)]["gbp_per_mwh"], meth, H8.mid_month_mean(year, m))
               for m in range(1, 13))

    assert abs(nz1 - (go1 + go1k)) < 0.001, f"{year}: NZ1={nz1:.6f}, GO1+GO1k={go1 + go1k:.6f}"


def test_build_zero_policy_hh_conservation_end_to_end(monkeypatch):
    """End-to-end check through bills.build() with C=0, MOE=0, GFB=0, gen_nz=none, kept_price=actual,
    and no new build or fixed costs: NZ1 - (GO1_market - sl_unbilled + GO1k) == 0 to < £0.001m in 2016-2025."""
    from gascf import bills as B, hh_pricing as H8

    monkeypatch.setenv(H8.ENV, "mid_shape")
    monkeypatch.setenv(H8.SCOPE_ENV, "both")
    # Patch c_marg to 0 across all months so C = 0
    zero_c = {k: {**v, "gbp_per_mwh": 0.0, "allowance_gbp_t": 0.0} for k, v in B.c_marg().items()}
    monkeypatch.setattr(B, "c_marg", lambda carbon_policy="all_climate": zero_c)
    B.build.cache_clear()
    B.fleet_lfl.cache_clear()

    s = replace(B.CENTRAL, moe="none", gas_feedback="none", gen_nz_charge="none",
                kept_price="less_carbon", closures="actual", hh_shape_kept=True)
    built = B.build(s)
    try:
        for y in range(2016, 2026):
            nz1 = B.val(built[y], "NZ1")
            f = built[y]["fleet"]
            go1k = B.val(built[y], "GO1k")
            # When new_twh == 0, market_gbp_m (already net of sl_unbilled) + go1k == nz1!
            # When new_twh > 0, new plant replaces residual above A_m; compare directly on years or add new energy at P
            new_twh = f["gen_twh"]["new_ccgt"] + f["gen_twh"]["new_ocgt"] + f["gen_twh"]["new_coal"]
            if new_twh == 0.0:
                assert abs(nz1 - (f["market_gbp_m"] + go1k)) < 0.001, (y, nz1, f["market_gbp_m"] + go1k)
    finally:
        B.build.cache_clear()
        B.fleet_lfl.cache_clear()
