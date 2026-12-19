"""Money in the forward model: every other basis restated to 2024 prices by CPIH (forward-spec.md §1.2, §9.2, B3).

Seam: `gascf.forward.money`'s public functions, one per rule. Expected values are hand sums typed from the frozen
conventions file 1.0.2's printed values (reference/conventions/conventions-1.0.2.json) and No. 1's stored CPIH file,
never the code's own formula:

- `prices.desnz.reference.gdp_deflator_growth` (sheet Reference, row 7): 2024 0.0402245088868096,
  2025 0.0317848555617051, 2026 0.0167208741615519, 2027 0.019753559454788, 2028 0.0197421510978468,
  2029 0.0189114990879038, 2030 0.019858296325326, 2031 0.0212546090696206, 2050 0.0230000000000024;
- `deflator.cpih` 2023 128.6, 2024 132.9, 2025 138.0; `deflator.cpih_forecast` 2026 142.46449325,
  2030 156.8685295, 2031 160.28246475;
- `exchange.usd_per_gbp` 2024 1.2783; `deflator.us_gdp` 2011 91.481, 2024 125.587;
- No. 1's CPIH (data/raw/ons/s20c-l522_mm23.csv, annual rows): 2024 132.9, 2025 138.0.
"""
from __future__ import annotations

import pytest

G = {2024: 0.0402245088868096, 2025: 0.0317848555617051, 2026: 0.0167208741615519, 2027: 0.019753559454788,
     2028: 0.0197421510978468, 2029: 0.0189114990879038, 2030: 0.019858296325326, 2031: 0.0212546090696206,
     2050: 0.0230000000000024}
# DESNZ 2024 prices -> cash of 2031, by hand: the six growth rates 2025 to 2031 multiplied out.
G_2024_2031 = 1.0317848555617051 * 1.0167208741615519 * 1.019753559454788 * 1.0197421510978468 \
    * 1.0189114990879038 * 1.019858296325326 * 1.0212546090696206


@pytest.fixture(autouse=True)
def clean():
    from gascf.forward import conventions
    conventions.reset()
    yield
    conventions.reset()


@pytest.fixture
def M():
    from gascf.forward import money
    return money


# -- a yearly figure in DESNZ's real 2024 prices (GDP deflator) -> 2024 prices by CPIH (deflator.rule_other_bases)

def test_desnz_2024_prices_in_2024_are_unchanged(M):
    assert M.desnz_real_to_cpih(100.0, 2024) == pytest.approx(100.0, rel=1e-15)


def test_desnz_2024_prices_in_2025_go_to_cash_by_desnz_growth_then_back_by_outturn_cpih(M):
    assert M.desnz_real_to_cpih(100.0, 2025) == pytest.approx(100.0 * 1.0317848555617051 * 132.9 / 138.0, rel=1e-12)


def test_desnz_2024_prices_in_2026_use_the_obr_cpih_forecast(M):
    want = 100.0 * 1.0317848555617051 * 1.0167208741615519 * 132.9 / 142.46449325
    assert M.desnz_real_to_cpih(100.0, 2026) == pytest.approx(want, rel=1e-12)


def test_desnz_2024_prices_in_2031_the_last_forecast_year(M):
    assert M.desnz_real_to_cpih(100.0, 2031) == pytest.approx(100.0 * G_2024_2031 * 132.9 / 160.28246475, rel=1e-12)


@pytest.mark.parametrize("year", [2032, 2040, 2050])
def test_after_2031_cpih_rises_at_desnz_growth_so_the_factor_holds_at_2031s(M, year):
    """deflator.rule_after_forecast: "After 2031 CPIH and CPI each rise every year at the growth of the GDP deflator
    in DESNZ's Annex M": cash and CPIH then grow alike, so the factor is 2031's in every later year."""
    assert M.desnz_real_to_cpih(100.0, year) == pytest.approx(100.0 * G_2024_2031 * 132.9 / 160.28246475, rel=1e-12)


def test_cpih_after_the_forecast_by_hand(M):
    assert M.cpih(2032) == pytest.approx(160.28246475 * 1.0226509218139221, rel=1e-12)
    assert M.cpih(2051) / M.cpih(2050) == pytest.approx(1.0230000000000024, rel=1e-12)   # 2050's growth after 2050


def test_a_year_before_2024_goes_back_by_desnz_growth(M):
    # 2023: cash of 2023 = value / (1 + g2024); CPIH 2023 128.6.
    assert M.desnz_real_to_cpih(100.0, 2023) == pytest.approx(100.0 / 1.0402245088868096 * 132.9 / 128.6, rel=1e-12)


def test_money_reads_only_the_keys_its_rules_name(M):
    from gascf.forward import conventions
    M.desnz_real_to_cpih(1.0, 2040)
    assert conventions.keys_read() <= {"prices.desnz.reference.gdp_deflator_growth", "deflator.cpih",
                                       "deflator.cpih_forecast", "price_base.year"}
    conventions.assert_none_refused_read()


# -- coal's path, $/tonne in 2024 prices (GDP deflator) -> £ at the 2024 rate, then the same step

def test_coal_dollars_go_to_pounds_at_the_2024_rate_then_to_cpih(M):
    # prices.desnz.reference.coal 2030: 93.77225782275 $/tonne (2024 prices).
    want = 93.77225782275 / 1.2783 * 1.0317848555617051 * 1.0167208741615519 * 1.019753559454788 \
        * 1.0197421510978468 * 1.0189114990879038 * 1.019858296325326 * 132.9 / 156.8685295
    assert M.coal_usd_2024_to_gbp_cpih(93.77225782275, 2030) == pytest.approx(want, rel=1e-12)


# -- a figure in US dollars of a stated year (NEA, B3: 2011)

def test_nea_dollars_of_2011_by_us_gdp_then_the_2024_rate(M):
    # NEA 2012 Table 4.6, UK, onshore wind back-up at 10%: 4.05 USD/MWh.
    assert M.usd_of_year_to_gbp_2024(4.05, 2011) == pytest.approx(4.05 * 125.587 / 91.481 / 1.2783, rel=1e-12)


def test_a_dollar_year_the_us_index_does_not_hold_stops_the_run(M):
    from gascf.forward.conventions import ConventionsError
    with pytest.raises(ConventionsError, match="no year 1999"):
        M.usd_of_year_to_gbp_2024(1.0, 1999)


# -- another body's real prices of a stated year by the GDP deflator (the CCC's 2023)

def test_ccc_2023_prices_for_2030_by_desnz_growth_then_cpih(M):
    # M12 "Capex", "Unabated gas", 2030: 677 £/kW (2023 prices, the CCC method pdf p. 63).
    want = 677 * 1.0402245088868096 * 1.0317848555617051 * 1.0167208741615519 * 1.019753559454788 \
        * 1.0197421510978468 * 1.0189114990879038 * 1.019858296325326 * 132.9 / 156.8685295
    assert M.other_body_real_to_cpih(677, 2030, price_year=2023) == pytest.approx(want, rel=1e-12)


def test_ccc_2023_prices_for_2023_by_cpih_alone(M):
    assert M.other_body_real_to_cpih(677, 2023, price_year=2023) == pytest.approx(677 * 132.9 / 128.6, rel=1e-12)


def test_desnz_real_is_the_other_body_rule_at_2024(M):
    assert M.other_body_real_to_cpih(55.0, 2037, price_year=2024) == pytest.approx(M.desnz_real_to_cpih(55.0, 2037),
                                                                                  rel=1e-15)


# -- a v4-s43 line in cash of 2025 -> 2024 prices by No. 1's own CPIH (1.2)

def test_a_v4_s43_2025_line_by_no1s_own_cpih(M):
    # bills["2025"] GO5 national_gbp_m_nominal 1,878.8393989736628 (item 14).
    assert M.s43_cash_2025_to_2024(1878.8393989736628) == pytest.approx(1878.8393989736628 * 132.9 / 138.0,
                                                                         rel=1e-12)


def test_the_v4_s43_step_reads_no1s_cpih_not_the_conventions_file(M):
    from gascf.forward import conventions
    M.s43_cash_2025_to_2024(1.0)
    assert conventions.keys_read() == set()
