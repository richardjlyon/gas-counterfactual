"""Fuel, yearly by case, in 2024 prices by CPIH (forward-spec.md P8, 8.1, 9.2; rulings C6, C9, C16).

Seam: `gascf.forward.fuel`. Printed cells used:
- conventions 1.0.2, `prices.desnz.<case>.natural_gas` (p/therm, 2024 prices): reference 2026 85.13660639312, 2050
  66.0557754328645; low 2026 51.9695750674801; high 2026 143.023878524045. `.coal` ($/tonne, 2024 prices): reference
  2026 98.6963832265968. `.crude_oil` ($/bbl): reference 2025 70.9719511157121, 2026 65.6616834069717.
  `exchange.usd_per_gbp` 2024 1.2783. Money factor to 2024 CPIH: 2025 1.0317848555617051 x 132.9 / 138.0; 2026 x
  1.0167208741615519 x 132.9 / 142.46449325 (as tests/test_fwd_money.py).
- DUKES 2026 Annexes A-J (`data/raw/forward/desnz_dukes2026/DUKES_2026_Annexes_A-J.txt`), "Standard conversion
  factors": 1 toe = 396.83 therms = 41.868 GJ = 11,630 kWh.
- DUKES 2026 Annex A, Table A.1.1, "Power stations [note 2]", 2025: 26.460576 GJ/t (gross; item 7).
- QEP 3.2.1 "Major power producers: Oil (pence per kWh)", 2025 Q1 to Q4: 5.497, 5.359, 5.531, 5.079 p/kWh.
- National Gas 2026/27 final charges: exit capacity 0.0356 p/kWh/day, GNTS commodity 0.0213 p/kWh (item 12).
- DUKES 5.10.C CCGT 2025 47.99%; coal 2015-2023 35.57, 34.98, 34.86, 34.1, 32.05, 33.24, 34.82, 36.46, 34.64.
"""
from __future__ import annotations

import pytest

F2025 = 1.0317848555617051 * 132.9 / 138.0
F2026 = 1.0317848555617051 * 1.0167208741615519 * 132.9 / 142.46449325
KWH_PER_THERM = 11630 / 396.83
MWH_PER_GJ = 11.630 / 41.868


@pytest.fixture(autouse=True)
def clean():
    from gascf.forward import conventions
    conventions.reset()
    yield
    conventions.reset()


@pytest.fixture
def F():
    from gascf.forward import fuel
    return fuel


def test_the_conversion_factors_are_read_from_dukes_annex_a(F):
    f = F.factors()
    assert f["kwh_per_therm"] == pytest.approx(11630 / 396.83, rel=1e-15)
    assert f["mwh_per_gj"] == pytest.approx(11.630 / 41.868, rel=1e-15)


def test_the_cases_are_the_conventions_files_own(F):
    assert F.cases() == ["high", "low", "reference"]


def test_gas_p_per_therm_to_pounds_per_mwh_in_2024_cpih_prices(F):
    assert F.gas_gbp_mwh(2026, "reference") == pytest.approx(85.13660639312 * 10 / KWH_PER_THERM * F2026, rel=1e-12)
    assert F.gas_gbp_mwh(2026, "low") == pytest.approx(51.9695750674801 * 10 / KWH_PER_THERM * F2026, rel=1e-12)
    assert F.gas_gbp_mwh(2026, "high") == pytest.approx(143.023878524045 * 10 / KWH_PER_THERM * F2026, rel=1e-12)


def test_after_2050_gas_takes_2050s_price(F):
    assert F.gas_gbp_mwh(2051, "reference") == pytest.approx(F.gas_gbp_mwh(2050, "reference"), rel=1e-12)


def test_coal_dollars_per_tonne_to_pounds_per_mwh_by_the_power_station_calorific_value(F):
    want = 98.6963832265968 / 1.2783 * F2026 / (26.460576 * MWH_PER_GJ)
    assert F.coal_cv_gj_t() == pytest.approx(26.460576, rel=1e-14)
    assert F.coal_gbp_mwh(2026, "reference") == pytest.approx(want, rel=1e-12)


def test_oil_is_no1s_2025_price_moved_with_desnzs_crude_path(F):
    """C16: No. 1's 2025 price (QEP, mean of the four quarters, cash of 2025) in 2024 prices, times crude(y) /
    crude(2025) of the same case, each restated as gas is."""
    p2025 = (54.97 + 53.59 + 55.31 + 50.79) / 4 * 132.9 / 138.0
    want = p2025 * (65.6616834069717 * F2026) / (70.9719511157121 * F2025)
    assert F.oil_gbp_mwh(2026, "reference") == pytest.approx(want, rel=1e-12)
    assert F.oil_gbp_mwh(2025, "reference") == pytest.approx(p2025, rel=1e-12)


def test_gas_transport_is_the_2026_27_charges_as_2025_money_held_flat_in_2024_prices(F):
    """C6: 2026/27 final charges treated as 2025 money, times No. 1's CPIH 2024 / 2025, the same every year."""
    t = F.transport()
    assert t.exit_capacity_p_kwh_day == pytest.approx(0.0356 * 132.9 / 138.0, rel=1e-12)
    assert t.commodity_p_kwh == pytest.approx(0.0213 * 132.9 / 138.0, rel=1e-12)
    assert t.commodity_gbp_mwh_gas == pytest.approx(0.213 * 132.9 / 138.0, rel=1e-12)


def test_the_indicative_transport_years_are_printed_beside_not_used(F):
    c = F.transport_indicative()
    assert sorted(c) == ["2027/28", "2028/29", "2029/30", "2030/31"]
    assert c["2030/31"]["exit_capacity_p_kwh_day"] == 0.0471


def test_existing_plant_efficiencies_are_no1s_dukes_5_10_held_at_2025(F):
    e = F.efficiencies()
    assert e["ccgt"] == pytest.approx(0.4799, rel=1e-12)
    assert e["coal"] == pytest.approx((35.57 + 34.98 + 34.86 + 34.1 + 32.05 + 33.24 + 34.82 + 36.46 + 34.64) / 9 / 100,
                                      rel=1e-12)
    assert e["other_gas"] == 0.30 and e["oil"] == 0.30          # No. 1's ETA_OTHER_GAS, ETA_OIL


def test_no_carbon_or_power_price_key_is_read(F):
    from gascf.forward import conventions
    for c in F.cases():
        for y in (2026, 2040, 2050):
            F.gas_gbp_mwh(y, c), F.coal_gbp_mwh(y, c), F.oil_gbp_mwh(y, c)
    conventions.assert_none_refused_read()
    assert not any(k.startswith("prices.desnz.carbon") or ".electricity_" in k for k in conventions.keys_read())


def test_a_planted_carbon_read_is_caught(F):
    """Planted fault (R7): a carbon key read stops before it is read."""
    from gascf.forward import conventions
    with pytest.raises(conventions.RefusedKey):
        conventions.get("prices.desnz.carbon.electricity_supply", 2030)
