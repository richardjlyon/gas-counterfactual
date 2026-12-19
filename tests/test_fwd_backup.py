"""The backup cost of wind and solar (forward-spec.md B1 to B6, M6; ruling C23).

Expected values are typed from the printed pages:
- NEA 2012, Table 4.6, United Kingdom (printed p. 128), USD/MWh, 10% / 30%: back-up 4.05 / 6.92 (onshore and offshore
  wind), 26.08 / 26.82 (solar); balancing 7.63 / 14.15 (all three); grid connection 3.96, 19.81, 15.55 (not counted,
  B2); grid reinforcement and extension 2.95 / 5.20, 2.57 / 4.52, 8.62 / 15.18.
- The conventions file 1.0.2: `deflator.us_gdp` 2011 91.481, 2024 125.587; `exchange.usd_per_gbp` 2024 1.2783.
- NESO ECR 2026 Data Workbook, Figure 24: Wind 0.15560851724057642 and Solar PV 0.03771700749945068 (2030/31).
- BEIS EGC 2020 Tables 7.2 and 7.3 (printed p. 46), £/MWh, columns B and D.
"""
import pytest

from gascf.forward import backup as B
from gascf.forward import conventions as C
from gascf.forward import kit as K
from gascf.forward import money

USD_TO_GBP = 125.587 / 91.481 / 1.2783          # B3: x us_gdp[2024] / us_gdp[2011] / usd_per_gbp[2024]


def test_nea_rows_as_printed_in_dollars():
    r = B.nea_rows_usd_mwh()
    assert r["onshore_wind"]["backup"] == (4.05, 6.92)
    assert r["fixed_offshore_wind"]["backup"] == (4.05, 6.92)
    assert r["solar"]["backup"] == (26.08, 26.82)
    assert r["solar"]["balancing"] == (7.63, 14.15)
    assert r["fixed_offshore_wind"]["reinforcement"] == (2.57, 4.52)
    assert r["solar"]["reinforcement"] == (8.62, 15.18)
    assert r["onshore_wind"]["connection"] == (3.96, 3.96)
    assert r["fixed_offshore_wind"]["connection"] == (19.81, 19.81)


def test_nea_rows_in_2024_pounds_by_hand():
    """Planted fault: NEA's rows unconverted (dollars read as pounds, or the price year skipped)."""
    g = B.nea_rows_gbp_mwh()
    assert g["onshore_wind"]["backup"][0] == pytest.approx(4.05 * USD_TO_GBP, rel=1e-12)
    assert g["solar"]["backup"][1] == pytest.approx(26.82 * USD_TO_GBP, rel=1e-12)
    assert g["onshore_wind"]["backup"][0] != pytest.approx(4.05, rel=1e-3)                  # dollars as pounds
    assert g["onshore_wind"]["backup"][0] != pytest.approx(4.05 / 1.2783, rel=1e-3)         # price year skipped


@pytest.mark.parametrize("tech,b10,b30", [
    ("onshore_wind", 4.05 + 7.63 + 2.95, 6.92 + 14.15 + 5.20),
    ("fixed_offshore_wind", 4.05 + 7.63 + 2.57, 6.92 + 14.15 + 4.52),
    ("solar", 26.08 + 7.63 + 8.62, 26.82 + 14.15 + 15.18),
])
def test_three_rows_in_connection_out(tech, b10, b30):
    """B2. Planted fault: grid connection counted for onshore wind (it would add 3.96)."""
    assert B.nea_cost_gbp_mwh(tech, 0.10)["total"] == pytest.approx(b10 * USD_TO_GBP, rel=1e-12)
    assert B.nea_cost_gbp_mwh(tech, 0.30)["total"] == pytest.approx(b30 * USD_TO_GBP, rel=1e-12)
    assert B.nea_cost_gbp_mwh("onshore_wind", 0.10)["total"] != pytest.approx(
        (4.05 + 7.63 + 2.95 + 3.96) * USD_TO_GBP, rel=1e-6)


def test_share_rule():
    """M6: the 10% figure up to 10%, a straight line to 30%, nothing beyond 30% (ruling C34: a share above 30% stops
    the run, kept, never capped)."""
    on = lambda s: B.nea_cost_gbp_mwh("onshore_wind", s)  # noqa: E731
    assert on(0.0)["backup"] == on(0.10)["backup"] == pytest.approx(4.05 * USD_TO_GBP)
    assert on(0.20)["backup"] == pytest.approx((4.05 + 6.92) / 2 * USD_TO_GBP, rel=1e-12)
    assert on(0.25)["balancing"] == pytest.approx((7.63 + 0.75 * (14.15 - 7.63)) * USD_TO_GBP, rel=1e-12)
    with pytest.raises(ValueError):
        B.nea_cost_gbp_mwh("onshore_wind", 0.31)


def test_nea_rows_carry_no_carbon_key_read():
    C.reset()
    B.nea_cost_gbp_mwh("solar", 0.15)
    C.assert_none_refused_read()


def test_check_own_sum_by_neas_definition():
    """B5 (i): per kW the gap cc_mix x LF_tech / LF_mix - EFC_tech, bought as new OCGT at EGC 2025's annualised fixed
    cost (82.9 £/kW/yr in EGC's real 2024 prices for 2030, the engine's test_fixed_costs_in_roast_range), over
    LF_tech x 8.76 MWh. Made-up fleet: cc_mix 0.9, LF_mix 0.45; onshore wind 0.36 (EGC 2030)."""
    fc = 82.9 * money.desnz_real_to_cpih(1.0, 2030)
    want = (0.9 * 0.36 / 0.45 - 0.15560851724057642) * fc / (0.36 * 8.76)
    assert B.check_own_sum_gbp_mwh("onshore_wind", 2030, cc_mix=0.9, lf_mix=0.45, lf_tech=0.36) == pytest.approx(
        want, rel=1e-3)
    want_s = (0.9 * 0.12 / 0.45 - 0.03771700749945068) * fc / (0.12 * 8.76)
    assert B.check_own_sum_gbp_mwh("solar", 2040, cc_mix=0.9, lf_mix=0.45, lf_tech=0.12) == pytest.approx(
        want_s * money.desnz_real_to_cpih(1.0, 2040) / money.desnz_real_to_cpih(1.0, 2030), rel=1e-3)
    assert B.efc("fixed_offshore_wind", 2035) == 0.15560851724057642      # one "Wind" figure for both, held
    assert B.efc("solar", 2028) == 0.04241369750833374                    # 2027/28 before 2030


def test_beis_columns_as_printed():
    t = B.beis_tables()
    assert t[2030]["onshore_wind"]["B"] == (-5, 7) and t[2030]["onshore_wind"]["D"] == (6, 10)
    assert t[2030]["solar"]["B"] == (8, 15) and t[2030]["solar"]["D"] == (0, 0)
    assert t[2030]["fixed_offshore_wind"]["B"] == (7, 17) and t[2030]["fixed_offshore_wind"]["D"] == (5, 13)
    assert t[2035]["onshore_wind"]["B"] == (1, 14) and t[2035]["onshore_wind"]["D"] == (6, 9)
    assert t[2035]["solar"]["B"] == (8, 19) and t[2035]["solar"]["A"] == 33
    assert t[2035]["fixed_offshore_wind"]["B"] == (12, 22) and t[2035]["fixed_offshore_wind"]["D"] == (5, 11)
    assert t[2025]["onshore_wind"]["B"] == (-8, 3)


def test_option_3_beis_b_plus_d_at_each_end():
    """B6 with C23: 2030 to 2034 from Table 7.2, from 2035 Table 7.3, restated from 2018 prices."""
    f = lambda y: money.other_body_real_to_cpih(1.0, y, 2018)  # noqa: E731
    assert B.beis_cost_gbp_mwh("onshore_wind", 2030, "low") == pytest.approx((-5 + 6) * f(2030), rel=1e-12)
    assert B.beis_cost_gbp_mwh("onshore_wind", 2034, "high") == pytest.approx((7 + 10) * f(2034), rel=1e-12)
    assert B.beis_cost_gbp_mwh("fixed_offshore_wind", 2035, "high") == pytest.approx((22 + 11) * f(2035), rel=1e-12)
    assert B.beis_cost_gbp_mwh("solar", 2050, "low") == pytest.approx(8 * f(2050), rel=1e-12)
    with pytest.raises(ValueError):
        B.beis_cost_gbp_mwh("solar", 2029, "low")


def test_words():
    w = B.WORDS
    s = w["fwd.words.source.backup"]
    for part in ("Redpoint, 2008", "ILEX, 2002", "no printed price year", "7% real", "profile", "Results are not easy "
                 "to compare", "carbon price of USD 30/tonne", "grid connection"):
        assert part in s, part
    assert "net zero" in w["fwd.words.check.beis"] and "nuclear" in w["fwd.words.check.beis"]
    assert "2018 prices" in w["fwd.words.option.8.3"]
    assert not any("cost of borrowing" in v for v in w.values())


def test_ocgt_cost_for_the_check_is_egc_2025():
    assert B.ocgt_fixed_gbp_kw_yr(2030) == pytest.approx(K.forward_edition(2030).fixed_gbp_kw_yr("ocgt"), rel=1e-12)
