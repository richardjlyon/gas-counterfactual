"""The merit build of wind and solar (forward-spec.md M1 to M9; rulings C14, C17).

Hand sums are typed from printed cells and pages: EGC 2025 Annex A (`Technical and Cost Assumptions`): onshore wind
2050, pre-development 80 £/kW over 8 years (0.13 x 5, "Year 6+" 0.33), construction 1,100 £/kW plus infrastructure
£16,300k for 51.6 MW over 2 years (0.57, 0.43), life 35, load factor 0.37, fixed O&M 14,800 + insurance 3,800 +
connection 17,700 £/MW/yr; Gas CCGT 93% Load Factor (every year alike): pre-development 20 £/kW (0.43, 0.57),
construction 1,000 £/kW plus £24,400k for 1,666 MW (0.35, 0.45, 0.2), life 25, load factor 0.86, efficiency 0.54,
fixed 16,000 + 2,500 + 4,400 £/MW/yr, variable 5 £/MWh; the CCC's `M12`: unabated gas capex 677 and fixed opex 18 (2023
prices). The conventions file 1.0.2: rates 7.6, 7.6, 8.9 and gas 8.9 per cent, merchant uplift 1.5 points; Annex M gas
2050 66.0557754328645 p/therm; GDP deflator growth 2024 0.0402245088868096. DUKES 2026 Annex A: 1 toe = 396.83 therms =
11,630 kWh. Energy Trends 6.1 (September 2026), sheets `Annual` and `Northern Ireland - Annual`.

The annuities were worked by a separate script typed from those cells (not the model's code): onshore wind 2050 at
9.1%, 59.029463543063045 £/MWh; the CCGT's yearly fixed cost at 8.9%, 138.84066052359498 £/kW (EGC) and
104.539084134117 £/kW (the CCC's capex and fixed opex), in DESNZ's real 2024 prices.
"""
import pytest

from gascf.forward import backup as B
from gascf.forward import conventions as C
from gascf.forward import merit as M
from gascf.forward import money

F2050 = money.desnz_real_to_cpih(1.0, 2050)        # stage 1's money step (tested there)
GAS_2050 = 66.0557754328645 / 100 / (11630 / 396.83 / 1000)


def test_the_rates_are_ceps_plus_the_merchant_uplift_and_gas_takes_none():
    """M3. Planted fault: wind and solar at the contract rate without the merchant uplift."""
    assert M.rate("onshore_wind") == pytest.approx(0.091, abs=1e-15)
    assert M.rate("solar") == pytest.approx(0.091, abs=1e-15)
    assert M.rate("fixed_offshore_wind") == pytest.approx(0.104, abs=1e-15)
    assert M.rate("ccgt") == pytest.approx(0.089, abs=1e-15)


def test_levelised_cost_of_onshore_wind_at_the_uplifted_rate():
    got = M.lcoe_gbp_mwh("onshore_wind", 2050, "kit_desnz")
    assert got == pytest.approx(59.029463543063045 * F2050, rel=1e-9)
    # at the contract rate it would be cheaper: the uplift is in
    assert got > 1.05 * M.lcoe_gbp_mwh("onshore_wind", 2050, "kit_desnz", rate=0.076)


def test_firm_cost_is_the_levelised_cost_plus_neas_rows_at_the_share():
    usd = 125.587 / 91.481 / 1.2783
    got = M.firm_cost_gbp_mwh("onshore_wind", 2050, "kit_desnz", share=0.10)
    assert got == pytest.approx(59.029463543063045 * F2050 + (4.05 + 7.63 + 2.95) * usd, rel=1e-9)


@pytest.mark.parametrize("setting,annual", [("kit_desnz", 138.84066052359498), ("central", 104.539084134117)])
def test_gas_cost_by_hand_with_no_carbon(setting, annual):
    """M4 without gas transport (the check beside, C32): a new baseload CCGT starting 2050 (gas after 2050 takes 2050's price, so its levelised fuel is 2050's),
    at gas_unabated with no uplift. Planted fault: gas weighed with a carbon cost."""
    C.reset()
    want = (annual / (8.76 * 0.86) + 5 + GAS_2050 / 0.54) * F2050
    assert M.gas_cost_no_transport_gbp_mwh(2050, setting, "reference") == pytest.approx(want, rel=1e-9)
    C.assert_none_refused_read()


def test_gas_fuel_is_levelised_over_the_plants_life():
    """Starting 2030, the fuel is the discounted mean of the path's 25 years (2030 to 2054): between the path's
    lowest and highest prices over those years, and not 2030's alone unless the path is flat."""
    from gascf.forward import fuel
    lo = min(fuel.gas_gbp_mwh(t, "reference") for t in range(2030, 2055))
    hi = max(fuel.gas_gbp_mwh(t, "reference") for t in range(2030, 2055))
    f = M.gas_cost_parts_gbp_mwh(2030, "kit_desnz", "reference")["fuel"]
    assert lo / 0.54 <= f <= hi / 0.54
    assert f != pytest.approx(fuel.gas_gbp_mwh(2030, "reference") / 0.54, rel=1e-6)


def test_ceilings_are_britains_largest_one_year_additions():
    """M5, item 4: Great Britain (UK less Northern Ireland), Energy Trends 6.1."""
    c = M.ceilings_mw()
    assert c["onshore_wind"] == pytest.approx((12597.15 - 1182.37) - (10832.53 - 886.16), abs=0.01)   # 2017
    assert c["fixed_offshore_wind"] == pytest.approx(2592.00, abs=0.01)                                # 2022
    assert c["solar"] == pytest.approx((9601.22 - 105.82) - (5528 - 61.72), abs=0.01)                  # 2015


def test_the_most_that_passes_has_a_closed_form():
    """M7 with M6: firm cost = lcoe + b10 + (b30 - b10)(s - 0.1)/0.2 for s in 10-30%. Made-up: lcoe 50, NEA line 10
    to 20, gas 65: firm equals gas at s* = 0.1 + 0.2 x 5 / 10 = 0.2. From a share of 0.05, the room is 0.15 of a
    300 TWh volume, at a load factor of 0.4: 0.15 x 300e6 / (0.4 x 8760) MW."""
    room = lambda **k: M.room_mw(**{**dict(lcoe=50.0, line=(10.0, 20.0), gas=65.0, share=0.05, lf=0.4,  # noqa: E731
                                        volume_twh=300.0, ceiling_mw=1e9), **k})
    assert room() == pytest.approx(0.15 * 300e6 / (0.4 * 8760), rel=1e-12)
    assert room(ceiling_mw=2000.0) == 2000.0
    assert room(gas=59.0) == 0.0                                   # 50 + 10 >= 59: fails at any share
    assert room(gas=75.0) == pytest.approx(0.25 * 300e6 / (0.4 * 8760), rel=1e-12)    # passes to 30%, no further
    assert room(share=0.25) == 0.0                                 # already past s*
    assert room(line=None, flat=12.0) == pytest.approx(0.25 * 300e6 / (0.4 * 8760), rel=1e-12)   # option 3
    assert room(line=None, flat=16.0) == 0.0


def test_order_and_the_combined_share():
    """M7, M6. Made-up year: volume 100 TWh, start share 0.10. A: lcoe 40, line 10-20, LF 0.4, ceiling 1,000 MW;
    B: lcoe 46, line 5-15, LF 0.12, ceiling 10,000 MW; gas 60. Firm at the start share: A 50, B 51, so A first.
    A could reach s* = 0.3 but its ceiling binds: +1,000 x 0.4 x 8760 / 1e8 = 0.03504. B's s* = 0.1 + 0.2 x 9 / 10 =
    0.28, room (0.28 - 0.13504) x 1e8 / (0.12 x 8760) = 13,790 MW, ceiling 10,000 binds: +0.10512, share 0.24016.
    Planted fault: the share read per technology (B would start from its own nil share)."""
    techs = {"a": {"lcoe": 40.0, "line": (10.0, 20.0), "lf": 0.4, "ceiling_mw": 1000.0},
             "b": {"lcoe": 46.0, "line": (5.0, 15.0), "lf": 0.12, "ceiling_mw": 10000.0}}
    r = M.merit_order(techs, gas=60.0, share=0.10, volume_twh=100.0)
    assert r["order"] == ["a", "b"]
    assert r["added_mw"] == {"a": 1000.0, "b": 10000.0}
    assert r["share_end"] == pytest.approx(0.24016, rel=1e-12)
    assert r["firm_end"]["b"] == pytest.approx(46 + 5 + 10 * (0.24016 - 0.1) / 0.2, rel=1e-12)
    # with B's ceiling loose it stops where its firm cost meets gas, at the combined share 0.28
    techs["b"]["ceiling_mw"] = 1e9
    r = M.merit_order(techs, gas=60.0, share=0.10, volume_twh=100.0)
    assert r["share_end"] == pytest.approx(0.28, rel=1e-12)
    assert r["added_mw"]["b"] == pytest.approx((0.28 - 0.13504) * 1e8 / (0.12 * 8760), rel=1e-12)


def test_no_plant_before_2030_and_the_switch():
    r = M.build_year(2029, volume_twh=300.0, standing=(), setting="kit_desnz", fuel_case="reference")
    assert r["added_mw"] == {t: 0.0 for t in M.TECHS} and r["standing"] == ()
    r = M.build_year(2030, volume_twh=300.0, standing=(), setting="central", fuel_case="reference", merit_on=False)
    assert r["added_mw"] == {t: 0.0 for t in M.TECHS} and r["standing"] == ()


def test_a_plant_stays_for_its_life_and_its_replacement_is_tested():
    old = M.MeritPlant("onshore_wind", 2030, 500.0, 2, 0.36, 60.0, 1500.0)
    assert old.alive(2031) and not old.alive(2032)
    r = M.build_year(2032, volume_twh=300.0, standing=(old,), setting="kit_desnz", fuel_case="reference")
    assert old not in r["standing"]
    assert r["share_start"] == 0.0
    # every plant added passes M1 at the share it brings
    for t, mw in r["added_mw"].items():
        if mw:
            assert r["firm_end"][t] <= r["gas_cost_gbp_mwh"] + 1e-9


def test_a_built_year_passes_at_the_share_it_brings_and_stays_within_limits():
    r = M.build_year(2040, volume_twh=400.0, standing=(), setting="central", fuel_case="reference")
    assert r["share_end"] <= 0.30 + 1e-12
    for t, mw in r["added_mw"].items():
        assert mw <= M.ceilings_mw()[t] + 1e-9
        if mw:
            assert r["firm_end"][t] <= r["gas_cost_gbp_mwh"] + 1e-9
    new = [p for p in r["standing"] if p.start_year == 2040]
    assert {p.tech for p in new} == {t for t, mw in r["added_mw"].items() if mw}


def test_the_block_sits_flat_and_is_credited_by_neas_definition():
    """M8. Made-up: 1,000 MW onshore wind (LF 0.36, 50 £/MWh, 1,500 £/kW, started this year) and 2,000 MW solar (LF
    0.12, 60 £/MWh), fleet cc_mix 0.9 and LF_mix 0.45; volume 52.56 TWh, so the share is 600 x 8760 / 52.56e6 = 0.10.
    Credit: (1,000 x 0.9 x 0.36 / 0.45 + 2,000 x 0.9 x 0.12 / 0.45) / 1000 = 1.2 GW. Planted fault: the block credited
    at its average output (0.6 GW) while NEA's back-up row is paid."""
    on = M.MeritPlant("onshore_wind", 2035, 1000.0, 35, 0.36, 50.0, 1500.0)
    so = M.MeritPlant("solar", 2031, 2000.0, 38, 0.12, 60.0, 450.0)
    b = M.block(2035, (on, so), volume_twh=52.56, cc_mix=0.9, lf_mix=0.45)
    assert b["share"] == pytest.approx(0.10, rel=1e-12)
    assert b["mw_flat"] == pytest.approx(600.0, rel=1e-12)
    assert b["mwh"] == pytest.approx(600 * 8760, rel=1e-12)
    assert b["credit_gw"] == pytest.approx(1.2, rel=1e-12)
    assert b["credit_gw"] != pytest.approx(0.6, rel=1e-3)
    assert b["credit_per_kw"]["solar"] == pytest.approx(0.9 * 0.12 / 0.45, rel=1e-12)
    assert b["cost"]["merit_plant_gbp_m"] == pytest.approx((360 * 8760 * 50 + 240 * 8760 * 60) / 1e6, rel=1e-12)
    assert b["cost"]["merit_plant_spend_gbp_m"] == pytest.approx(1000 * 1000 * 1500 / 1e6, rel=1e-12)
    usd = 125.587 / 91.481 / 1.2783
    sys_ = (360 * 8760 * (4.05 + 7.63 + 2.95) + 240 * 8760 * (26.08 + 7.63 + 8.62)) * usd / 1e6
    assert b["cost"]["merit_system_gbp_m"] == pytest.approx(sys_, rel=1e-12)
    assert b["cost"]["backup_nea_gbp_m"] == pytest.approx((360 * 8760 * 4.05 + 240 * 8760 * 26.08) * usd / 1e6,
                                                          rel=1e-12)


def test_the_block_under_option_3_pays_beis_and_no_nea_row():
    on = M.MeritPlant("onshore_wind", 2031, 1000.0, 35, 0.36, 50.0, 1500.0)
    b = M.block(2036, (on,), volume_twh=100.0, cc_mix=0.9, lf_mix=0.45, backup="beis_high")
    f = money.other_body_real_to_cpih(1.0, 2031, 2018)
    assert b["cost"]["merit_system_gbp_m"] == pytest.approx(360 * 8760 * (7 + 10) * f / 1e6, rel=1e-12)
    assert b["cost"]["backup_nea_gbp_m"] == 0.0
    assert b["cost"]["merit_plant_spend_gbp_m"] == 0.0             # started 2031, not this year


def test_the_fleet_averages_for_2026_are_v4_s43s_2025():
    """M8 for 2026, from the run file's fleet[2025]: de-rated existing 37.99836329486132 GW plus the new block
    (ocgt_gw 7.4698711102539965 + spare_gw 0.565076584417374, OCGT 0.9296726492952627 by ECR Figure A10) over
    installed existing (8.401 + 29.946 + 2.5574000000000017 + 0.99468) plus new_gw 8.03494769467137; load factor
    energy_twh 207.58523440000002 over the same installed GW x 8.76."""
    inst = 8.401 + 29.946 + 2.5574000000000017 + 0.99468 + 8.03494769467137
    want_cc = (37.99836329486132 + (7.4698711102539965 + 0.565076584417374) * 0.9296726492952627) / inst
    m = M.fleet_averages_2025()
    assert m["derating"] == pytest.approx(want_cc, rel=1e-12)
    assert m["load_factor"] == pytest.approx(207.58523440000002 / (inst * 8.76), rel=1e-12)


def test_words_and_quantities():
    assert "the return investors need" in M.WORDS["fwd.words.merit.test"]
    assert not any("cost of borrowing" in v for v in M.WORDS.values())
    for q in ("merit.share", "merit.<tech>.firm_cost_gbp_mwh", "merit.gas_cost_gbp_mwh", "merit.<tech>.added_gw",
              "cost.merit_plant.real", "cost.merit_plant.spend.real", "cost.merit_system.real"):
        assert {"unit", "label", "basis"} <= set(M.QUANTITIES[q]), q


def test_no_carbon_or_power_price_key_is_read_in_a_year_built():
    C.reset()
    M.build_year(2035, volume_twh=350.0, standing=(), setting="kit_desnz", fuel_case="reference")
    C.assert_none_refused_read()


def test_backup_rows_come_from_the_backup_module():
    assert M.backup_line("solar") == B.nea_line("solar")


@pytest.mark.parametrize("setting", ["central", "kit_desnz"])
def test_gas_cost_carries_gas_transport(setting):
    """Ruling C32: the gas cost of M4 carries gas transport as stage 2 gives it (C6, `fuel.transport()`: National
    Gas's 2026/27 charges held in 2024 prices, exit capacity 0.034284347826086956 p/kWh/day and commodity
    0.02051282608695652 p/kWh): commodity per MWh of gas burned over the efficiency 0.54, plus the exit capacity booked
    for full-load burn every day (x 24 / 0.54 x 365, £/kW a year) over the baseload plant's output, 8.76 x 0.86 MWh
    per kW. The figure without transport is kept as a check."""
    commodity = 0.02051282608695652 * 10 / 0.54
    exit_ = 0.034284347826086956 / 100 * 24 / 0.54 * 365 / (8.76 * 0.86)
    with_t = M.gas_cost_gbp_mwh(2030, setting, "reference")
    without = M.gas_cost_no_transport_gbp_mwh(2030, setting, "reference")
    assert with_t - without == pytest.approx(commodity + exit_, rel=1e-9)
    assert M.gas_cost_parts_gbp_mwh(2030, setting, "reference")["transport"] == pytest.approx(commodity + exit_,
                                                                                               rel=1e-9)
    assert "transport" in M.QUANTITIES["check.merit.gas_cost_no_transport"]["label"]
    assert "fwd.words.check.merit.gas_cost_no_transport" in M.WORDS


def test_m4s_fuel_levelised_by_hand_for_a_start_where_the_path_is_not_flat():
    """A-S10: a new CCGT starting 2030 lives 25 years (EGC 2025 Annex A, "Operating lifetime" 25): 2030 to 2054. Its
    fuel is the discounted mean of the yearly gas price at the gas rate (conventions 1.0.2,
    `discount.commercial.gas_unabated`, 8.9%), over its gross-CV efficiency (Annex A, 54%). The yearly price: DESNZ's
    reference path (`prices.desnz.reference.natural_gas`, p/therm, 2024 prices), as printed below, falling by
    0.5250272244434 p/therm a year from 71.306047677298 in 2030 to 66.0557754328645 in 2040 and flat to 2050; after
    2050 each year takes 2050's (the conventions rule); p/therm / 100 / (11,630 / 396.83 / 1,000) gives £/kWh x 1,000 =
    £/MWh (DUKES 2026 Annex A: 1 toe = 396.83 therms = 11,630 kWh); each year restated by stage 1's money step. The
    checker's own sum: £41.35 a MWh of electricity."""
    path = {2030: 71.306047677298, 2031: 70.7810204528546, 2032: 70.2559932284112, 2033: 69.7309660039678,
            2034: 69.2059387795244, 2035: 68.680911555081, 2036: 68.1558843306376, 2037: 67.6308571061946,
            2038: 67.1058298817513, 2039: 66.5808026573079}
    path.update({y: 66.0557754328645 for y in range(2040, 2055)})          # 2040 to 2050 as printed; after, 2050's
    kwh_per_therm = 11630 / 396.83
    num = den = 0.0
    for t in range(2030, 2055):
        w = 1.089 ** -(t - 2030)
        num += path[t] / 100 / (kwh_per_therm / 1000) * money.desnz_real_to_cpih(1.0, t) * w
        den += w
    want = num / den / 0.54
    got = M.gas_cost_parts_gbp_mwh(2030, "central", "reference")["fuel"]
    assert got == pytest.approx(want, rel=1e-9)
    assert got == pytest.approx(41.35, abs=0.005)
    assert M.gas_cost_parts_gbp_mwh(2030, "kit_desnz", "reference")["fuel"] == pytest.approx(want, rel=1e-9)
