"""The two price lists of the merit build (forward-spec.md 4.1, M2; rulings C4, C17), and EGC's levelised method as
`plant.py` reproduces it (spec.md §12.2 test 7).

Expected values are typed from the sources' printed cells: EGC 2025 Annex A, sheet `Technical and Cost Assumptions`
(rows as printed: 3 size, 4 load factor, 6 life, 7-9 pre-development, 13-18 its phasing, 19-21 construction, 25-30 its
phasing, 31-33 infrastructure, 34 fixed O&M, 36 insurance, 37 connection and use of system) and sheet `Additional
Estimates 2030` (the printed levelised costs); the CCC's methodology accompanying data, sheet `M12` (rows 7-30); the
conventions file 1.0.2's `prices.desnz.reference.gdp_deflator_growth` for 2024 (0.0402245088868096).
"""
import pytest

from gascf.forward import kit as K
from gascf.forward import money
from gascf.forward import price_list as PL

G2024 = 1 + 0.0402245088868096          # Annex M's GDP deflator growth, 2024 on 2023: CCC 2023 prices -> DESNZ 2024


def test_egc_2025_renewable_columns_are_read_as_printed():
    p = PL.egc2025_renewables()
    on = p[("onshore_wind", 2030)]
    assert (on.size_mw, on.net_load_factor, on.life_years) == (51.6, 0.36, 35)
    assert on.predev_gbp_kw["medium"] == 80 and on.construction_gbp_kw["medium"] == 1300
    assert on.infrastructure_gbp_k["medium"] == 16300
    assert (on.fixed_om_gbp_mw_yr, on.insurance_gbp_mw_yr, on.connection_uos_gbp_mw_yr) == (18400, 3800, 17700)
    assert on.variable_om_gbp_mwh == 0
    # pre-development 8 years (medium): Year 1-5 0.13 each, "Year 6+" 0.33 spread over years 6-8; printed shares sum
    # to 0.98 (rounded), so they are taken in proportion
    assert on.predev_phasing == pytest.approx(tuple(x / 0.98 for x in [0.13] * 5 + [0.11] * 3))
    assert on.construction_phasing == pytest.approx((0.57, 0.43))
    off = p[("fixed_offshore_wind", 2030)]
    assert off.net_load_factor == 0.48                 # printed "48%11" (note 11: the offshore load factor)
    assert off.infrastructure_gbp_k["medium"] == 0      # printed "N/A": not in capital cost (note 5)
    assert off.predev_phasing == pytest.approx((0.1, 0.1, 0.15, 0.15, 0.2, 0.15, 0.15))   # 7 years, "6+" 0.3
    assert off.connection_uos_gbp_mw_yr == 86700
    sol = p[("solar", 2030)]
    assert (sol.size_mw, sol.net_load_factor, sol.life_years) == (52, 0.12, 38)
    assert sol.construction_phasing == pytest.approx((0.8, 0.2))
    assert p[("onshore_wind", 2050)].construction_gbp_kw["medium"] == 1100


@pytest.mark.parametrize("tech,printed", [("onshore_wind", 58), ("solar", 60)])
def test_egc_method_reproduces_egcs_own_printed_levelised_cost(tech, printed):
    """Test 7 (spec.md §12.2) on a technology with no fuel and no carbon: Annex A's 2030 parameters at EGC's own
    medium rate (7.6%) give EGC's printed total (Additional Estimates 2030, "Total": onshore 58, solar 60, with
    decommissioning "<1" left out) within the 5% the engine's test 7 uses (`test_construction_row_reproduced`).
    EGC's own calculator (Annex B) says its "values may not exactly align with those in ... Annex A due to rounding
    of inputs". Ruling C33: judged on the total (onshore 3.2%, solar 3.4%); solar's construction row, 5.1% from
    EGC's printed 48, is left."""
    p = PL.egc2025_renewables()[(tech, 2030)]
    assert PL.levelised_gbp_mwh(p, 0.076) == pytest.approx(printed, rel=0.05)


def test_onshore_rows_reproduced():
    """Onshore 2030, row by row: fixed O&M (18,400 + 3,800 + 17,700) / 1000 / (8.76 x 0.36) = 12.65, printed 13;
    construction within 5% of printed 42."""
    p = PL.egc2025_renewables()[("onshore_wind", 2030)]
    rows = PL.levelised_rows_gbp_mwh(p, 0.076)
    assert rows["fixed"] == pytest.approx(39.9 / (8.76 * 0.36), rel=1e-12)
    assert round(rows["fixed"]) == 13
    assert rows["construction"] == pytest.approx(42, rel=0.05)


def test_kit_desnz_is_egc_2025_throughout():
    pl = PL.price_list("kit_desnz", 2030)
    assert pl.kit is K.forward_edition(2030)
    on = pl.renewables["onshore_wind"].plant
    assert on is PL.egc2025_renewables()[("onshore_wind", 2030)]
    assert pl.renewables["solar"].money_factor == pytest.approx(money.desnz_real_to_cpih(1.0, 2030))
    assert set(pl.renewables) == {"onshore_wind", "fixed_offshore_wind", "solar"}


def test_central_takes_every_parameter_m12_prints():
    pl = PL.price_list("central", 2030)
    g = pl.kit.plants["ccgt"].plant
    # M12 row 7, Unabated gas capex 677 (2023 prices) for pre-development + construction + infrastructure together
    total = g.predev_gbp_kw["medium"] + g.construction_gbp_kw["medium"] + g.infrastructure_gbp_k["medium"] / g.size_mw
    assert total == pytest.approx(677 * G2024, rel=1e-12)
    # spread by EGC's own split: EGC 2030 CCGT pre-development 20 of (20 + 1,000 + 24,400 / 1,666) £/kW
    assert g.predev_gbp_kw["medium"] / total == pytest.approx(20 / (20 + 1000 + 24400 / 1666), rel=1e-12)
    assert g.fixed_om_gbp_mw_yr == pytest.approx(18 * 1000 * G2024, rel=1e-12)      # M12 row 15, £/kW a year
    assert g.life_years == 25                                                        # M12 row 23
    egc = K.forward_edition(2030).plants["ccgt"].plant
    assert (g.net_load_factor, g.efficiency_gcv, g.variable_om_gbp_mwh) == (egc.net_load_factor, 0.54, 5)
    assert (g.insurance_gbp_mw_yr, g.connection_uos_gbp_mw_yr) == (2500, 4400)
    assert g.predev_phasing == egc.predev_phasing and g.construction_phasing == egc.construction_phasing
    # open-cycle plant and coal are EGC's (and PB 2012's), as in kit_desnz
    assert pl.kit.plants["ocgt"] == K.forward_edition(2030).plants["ocgt"]
    assert pl.kit.plants["coal"] == K.forward_edition(2030).plants["coal"]
    off = pl.renewables["fixed_offshore_wind"].plant
    assert off.predev_gbp_kw["medium"] + off.construction_gbp_kw["medium"] == pytest.approx(1500 * G2024)
    assert off.fixed_om_gbp_mw_yr == pytest.approx(49 * 1000 * G2024) and off.life_years == 30
    assert (off.insurance_gbp_mw_yr, off.connection_uos_gbp_mw_yr, off.net_load_factor) == (8900, 86700, 0.48)
    sol = pl.renewables["solar"].plant
    sol_total = sol.predev_gbp_kw["medium"] + sol.construction_gbp_kw["medium"] + sol.infrastructure_gbp_k[
        "medium"] / sol.size_mw
    assert sol_total == pytest.approx(403 * G2024) and sol.life_years == 35
    assert sol.fixed_om_gbp_mw_yr == pytest.approx(8 * 1000 * G2024)
    assert pl.renewables["onshore_wind"].plant is PL.egc2025_renewables()[("onshore_wind", 2030)]


def test_central_takes_the_nearest_printed_m12_year():
    # 2027 is nearer 2025 (offshore capex 2,296, with the CCC's 25% uplift) than 2030; 2028 is nearer 2030 (1,500)
    off27 = PL.price_list("central", 2027).renewables["fixed_offshore_wind"].plant
    off28 = PL.price_list("central", 2028).renewables["fixed_offshore_wind"].plant
    assert off27.predev_gbp_kw["medium"] + off27.construction_gbp_kw["medium"] == pytest.approx(2296 * G2024)
    assert off28.predev_gbp_kw["medium"] + off28.construction_gbp_kw["medium"] == pytest.approx(1500 * G2024)
    sol33 = PL.price_list("central", 2033).renewables["solar"].plant          # 2035: 339
    assert (sol33.predev_gbp_kw["medium"] + sol33.construction_gbp_kw["medium"]
            + sol33.infrastructure_gbp_k["medium"] / sol33.size_mw) == pytest.approx(339 * G2024)


def test_whose_figure_each_is_in_words():
    pl = PL.price_list("central", 2030)
    w = pl.words
    for tech in ("onshore_wind", "fixed_offshore_wind", "solar", "ccgt", "ocgt", "coal"):
        for par in PL.PARAMETERS:
            assert f"fwd.words.kit.{tech}.{par}" in w, (tech, par)
    assert "Climate Change Committee" in w["fwd.words.kit.ccgt.capex"]
    assert "pre-development" in w["fwd.words.kit.ccgt.capex"] and "weak point" in w["fwd.words.kit.ccgt.capex"]
    assert "Electricity Generation Costs 2025" in w["fwd.words.kit.onshore_wind.capex"]
    assert "Electricity Generation Costs 2025" in w["fwd.words.kit.fixed_offshore_wind.load_factor"]
    assert "Climate Change Committee" not in PL.price_list("kit_desnz", 2030).words["fwd.words.kit.ccgt.capex"]
    assert not any("cost of borrowing" in v for v in w.values())


def test_an_unknown_setting_stops():
    with pytest.raises(ValueError):
        PL.price_list("ccc", 2030)


# -- A-S11: EGC 2025 Annex A read through the forward model's checked reader, with its sha256. The file is not in
# data/FETCH.tsv; Report No. 1 pins it in its own source register, data/raw/SHA256SUMS (line
# "a6233e478d7d1b1c6471781a397e8ba2d3bed511e2eccfb597edb2011ecf20ea  ./desnz_egc/s18d-EGC2025_AnnexA_current.xlsx").

ANNEX_A = "data/raw/desnz_egc/s18d-EGC2025_AnnexA_current.xlsx"


def test_egc_2025_annex_a_is_checked_against_report_no_1s_pin():
    from gascf.forward import sources
    assert sources.checked(ANNEX_A).name == "s18d-EGC2025_AnnexA_current.xlsx"
    assert sources.pinned_sha256(ANNEX_A) == "a6233e478d7d1b1c6471781a397e8ba2d3bed511e2eccfb597edb2011ecf20ea"


@pytest.mark.parametrize("reader", ["price_list", "kit", "stations"])
def test_every_reader_of_annex_a_refuses_bytes_not_pinned(monkeypatch, reader):
    from gascf.forward import kit, price_list, sources, stations
    fn = {"price_list": price_list._egc_rows, "kit": kit._egc2025, "stations": stations.life_years}[reader]
    fn.cache_clear()
    monkeypatch.setattr(sources, "_no1_rows", lambda: {ANNEX_A: "0" * 64})
    try:
        with pytest.raises(sources.SourceError):
            fn()
    finally:
        fn.cache_clear()
