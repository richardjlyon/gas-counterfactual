"""The year's run, the stand-in price and the payments (forward-spec.md P1 to P4, P10, P11, M8 inputs, R4, R7).

Seams: `gascf.forward.dispatch.new_block(...)` (No. 1's strips, `fossil_fleet.cost_fossil_year`, carried beside it
because it cannot run after 2025) and `dispatch.run_year(...)` (one year).

Numbers marked "made up" are small fleets, kits and curves for testing an order or a rule; their expected values are
hand sums written out in the test. The join test compares with No. 1's own function on a 2025 shortfall.
"""
from __future__ import annotations

import dataclasses
from datetime import date, timedelta

import pytest

from gascf.official import Plant

DER = {"ccgt": 0.9047928565664226, "ocgt": 0.9296726492952627}      # ECR 2026 Figure A10 (capacity.read_derating)


@pytest.fixture(autouse=True)
def clean():
    from gascf.forward import conventions
    conventions.reset()
    yield
    conventions.reset()


@pytest.fixture
def D():
    from gascf.forward import dispatch
    return dispatch


def plant(name, fixed_gbp_kw_yr, vom, eta, life=25):
    """Made up: no capital, so the yearly fixed cost is the fixed O&M alone."""
    one = {"low": 0.0, "medium": 0.0, "high": 0.0}
    return Plant(name=name, commissioning=2030, size_mw=1000.0, net_load_factor=0.9, efficiency_gcv=eta,
                 life_years=life, predev_gbp_kw=one, predev_phasing=(1.0,), construction_gbp_kw=one,
                 construction_phasing=(1.0,), infrastructure_gbp_k=one, fixed_om_gbp_mw_yr=fixed_gbp_kw_yr * 1000,
                 variable_om_gbp_mwh=vom, insurance_gbp_mw_yr=0.0, connection_uos_gbp_mw_yr=0.0,
                 hurdle={"low": 0.08, "medium": 0.08, "high": 0.08})


def made_up_kit(fc=None, vom=None, eta=None):
    """Made up: CCGT 60 £/kW/yr, 2 £/MWh, 0.5; OCGT 30, 4, 0.25; coal 200, 1, 0.4; the NOx retrofit nil."""
    from gascf.forward import kit
    fc = fc or {"ccgt": 60.0, "ocgt": 30.0, "coal": 200.0}
    vom = vom or {"ccgt": 2.0, "ocgt": 4.0, "coal": 1.0}
    eta = eta or {"ccgt": 0.5, "ocgt": 0.25, "coal": 0.4}
    k = kit.forward_edition(2026)
    plants = {t: dataclasses.replace(k.plants[t], plant=plant(t, fc[t], vom[t], eta[t]), money_factor=1.0)
              for t in ("ccgt", "ocgt", "coal")}
    nox = dataclasses.replace(k.coal_nox, plant=plant("nox", 0.0, 0.0, 1.0), money_factor=1.0)
    return dataclasses.replace(k, plants=plants, coal_nox=nox)


# ---------------------------------------------------------------- new plant: No. 1's strips


def test_new_block_strips_by_hand_on_a_made_up_shortfall(D):
    """Made up: 10 hours, shortfall 100 MW in 2 hours and 50 MW in 8 (50 MW strips). Gas 20 £/MWh, coal 100 (so coal
    never wins), no transport. Strip 0-50 runs every hour (share 1): CCGT 60 x 50,000 + (20/0.5 + 2) x 50 x 10 =
    3,021,000 against OCGT 30 x 50,000 + (20/0.25 + 4) x 50 x 10 = 1,542,000: OCGT. Strip 50-100 runs 2 of 10 hours:
    OCGT again. So 100 MW of OCGT, and spare = 100 x (1 - 0.92967...)/0.92967... for its own de-rating, OCGT."""
    short = [100.0, 100.0] + [50.0] * 8
    k = made_up_kit()
    nb = D.new_block(short, kit=k, prices={"gas": 20.0, "coal": 100.0}, transport=None, derating=DER)
    assert nb["ocgt_mw"] == pytest.approx(100.0, abs=1e-9)
    assert nb["ccgt_mw"] == 0.0 and nb["coal_mw"] == 0.0
    spare = (100.0 - 100.0 * DER["ocgt"]) / DER["ocgt"]
    assert nb["spare_mw"] == pytest.approx(spare, rel=1e-12)
    assert nb["fixed_gbp_m"] == pytest.approx(30 * 1000 * (100 + spare) / 1e6, rel=1e-12)
    mwh = 100 * 2 + 50 * 8
    assert nb["gen_mwh"]["ocgt"] == pytest.approx(mwh, rel=1e-12)
    assert nb["fuel_gbp_m"] == pytest.approx(mwh / 0.25 * 20 / 1e6, rel=1e-12)
    assert nb["vom_gbp_m"] == pytest.approx(mwh * 4 / 1e6, rel=1e-12)
    assert nb["gas_burn_mwh"] == pytest.approx(mwh / 0.25, rel=1e-12)


def test_new_block_reproduces_no1s_cost_fossil_year_on_a_2025_shortfall(D):
    """The join: the same strips, run by No. 1's own `cost_fossil_year(2025, ...)` (coal allowed, no cap, margin 0,
    as `fossil_like_for_like._new_block` calls it) and by `new_block` with No. 1's 2025 kit and monthly prices, both
    in the same money (No. 1's cash of 2025 times 132.9 / 138.0, its CPIH 2024 / 2025, on every £ input), give the
    same plant and the same £ times 132.9 / 138.0. Shortfall made up: a load-duration shape over 2025's half-hours."""
    from gascf import bills as B
    from gascf import fossil_fleet as ff
    from gascf.forward import kit
    from gascf.gastransport import GasTransport

    @dataclasses.dataclass(frozen=True)
    class R:
        day: date
        residual: float

    rows = []
    d0 = date(2025, 1, 1)
    for i in range(17520):
        day = d0 + timedelta(days=i // 48)
        rows.append(R(day, max(0.0, 6000.0 * (1 - i / 9000) + 800.0 * ((i * 37) % 11) / 10)))
    tr = B.transport_for(2025)
    no1 = ff.cost_fossil_year(2025, rows, 0.0, DER, coal_cap_mw=float("inf"), transport=tr, coal_rule="allowed")
    k = 132.9 / 138.0
    gas = {m: ff.gas_price_month(2025, m)[0] * k for m in range(1, 13)}
    coal = {m: ff.coal_price_month(2025, m)[0] * k for m in range(1, 13)}
    tr24 = GasTransport(tr.gas_year, tr.exit_capacity_p_kwh_day * k, tr.commodity_p_kwh * k)
    nb = D.new_block([r.residual for r in rows], kit=kit.join_kit_2025(), prices={"gas": gas, "coal": coal},
                     transport=tr24, derating=DER, months=[r.day.month for r in rows], hours_per_row=0.5)
    assert nb["ccgt_mw"] == pytest.approx(no1.ccgt_gw * 1e3, rel=1e-12)
    assert nb["ocgt_mw"] == pytest.approx(no1.ocgt_gw * 1e3, rel=1e-12)
    assert nb["coal_mw"] == pytest.approx(no1.coal_gw * 1e3, abs=1e-9)
    assert nb["spare_mw"] == pytest.approx(no1.spare_gw * 1e3, rel=1e-12)
    assert nb["fixed_gbp_m"] == pytest.approx(no1.fixed_gbp_m * k, rel=1e-9)
    assert nb["fuel_gbp_m"] == pytest.approx(sum(no1.fuel_gbp_m.values()) * k, rel=1e-9)
    assert nb["vom_gbp_m"] == pytest.approx(no1.vom_gbp_m * k, rel=1e-9)
    for t in ("ccgt", "ocgt", "coal"):
        assert nb["gen_mwh"][t] == pytest.approx(no1.gen_twh[t] * 1e6, rel=1e-9, abs=1e-6)


# ---------------------------------------------------------------- one year: made-up fleets


def st(name, block, mw, cap_hours=None, filters=None, commissioned=2000, life=25):
    from gascf.forward.stations import Station
    return Station(name, "all", block, mw, mw, commissioned, life, filters, cap_hours)


ETA = {"ccgt": 0.5, "other_gas": 0.3, "oil": 0.25, "coal": 0.4}      # made up


def run(D, demand_gw, survivors, prices, listed_gw=0.0, kept=None, hydro=None, order="existing_first", kit=None,
        eta=None, **kw):
    """The tests written before C38 run under the design's order, `existing_first`."""
    n = len(demand_gw)
    return D.run_year(2030, demand_gw, kept_mw=kept or {"imports": [0.0] * n}, hydro_mw=hydro or [0.0] * n,
                      survivors=survivors, kit=kit or made_up_kit(), prices=prices, transport=None,
                      listed_required_gw=listed_gw, eta=eta or ETA, derating=DER, order=order, **kw)


def test_the_plant_britain_has_runs_before_new_plant_even_where_new_plant_is_cheaper(D):
    """Planted fault (R7): new plant run before the plant Britain has. Made up: CCGT 1,000 MW (running cost 20/0.5 + 2
    = 42 £/MWh) and oil 500 MW (40/0.25 + 4 = 164 £/MWh, dearer than a new CCGT's 42). 24 hours: 12 at 0.5 GW, 12 at
    1.2 GW. Available: CCGT 1,000 x 0.90479..., oil 500 x 0.92967...; 1.2 GW is below both, so no new plant runs
    and the oil does, setting the price at 164."""
    a_c, a_o = 1000 * DER["ccgt"], 500 * DER["ocgt"]
    r = run(D, [0.5] * 12 + [1.2] * 12, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)],
            {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    assert r["new"]["gen_mwh"] == {"coal": 0.0, "ccgt": 0.0, "ocgt": 0.0}
    assert r["existing"]["oil"]["mwh"] == pytest.approx(12 * (1200 - a_c), rel=1e-12)
    assert r["existing"]["ccgt"]["mwh"] == pytest.approx(12 * 500 + 12 * a_c, rel=1e-12)
    assert r["price_gbp_mwh"][:12] == [pytest.approx(42.0)] * 12
    assert r["price_gbp_mwh"][12:] == [pytest.approx(164.0)] * 12
    rev = 12 * 500 * 42 + 12 * 1200 * 164
    assert r["cost"]["existing_gbp_m"] == pytest.approx(rev / 1e6, rel=1e-12)
    # P11: the price weighted by the demand: (12 x 500 x 42 + 12 x 1,200 x 164) / (12 x 1,700)
    assert r["price_vw_gbp_mwh"] == pytest.approx(rev / (12 * 1700), rel=1e-12)


def test_new_plant_makes_what_is_left_and_sets_no1s_price_and_kept_output_is_paid_in_cost_kept_only(D):
    """Made up: as above with oil at 10 £/MWh (10/0.25 + 4 = 44 £/MWh) and 100 MW of imports every hour. 2 hours at
    1.7 GW: the fleet must make 1,600 MW, existing plant serves A = 1,369.63..., new plant the rest, all OCGT (no
    strip runs enough for a CCGT), so the price in those hours is the new OCGT's running cost, 20/0.25 + 4 = 84
    (No. 1's p1 step). The standard needs 2.0 GW of listed plant: existing A plus new OCGT de-rated (230.37 + its own
    spare, de-rated, = 230.37) = 1,600 MW, so 400 / 0.92967 MW of OCGT is bought at fixed cost only (30 £/kW/yr).
    Planted fault (R7): kept output's money in `cost.power`."""
    a = 1000 * DER["ccgt"] + 500 * DER["ocgt"]
    demand = [0.5] * 22 + [1.7] * 2
    r = run(D, demand, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)], {"gas": 20.0, "oil": 10.0, "coal": 100.0},
            listed_gw=2.0, kept={"imports": [100.0] * 24})
    short = 1600 - a
    assert r["new"]["ocgt_mw"] == pytest.approx(short, rel=1e-9)
    assert r["price_gbp_mwh"][22:] == [pytest.approx(84.0)] * 2
    assert r["price_gbp_mwh"][0] == pytest.approx(42.0)
    own_spare = (short - short * DER["ocgt"]) / DER["ocgt"]
    new_cost = (30 * 1000 * (short + own_spare) + 2 * short / 0.25 * 20 + 2 * short * 4) / 1e6
    assert r["cost"]["new_gbp_m"] == pytest.approx(new_cost, rel=1e-9)
    spare = (2000 - 1600) / DER["ocgt"]
    assert r["spare_mw"] == pytest.approx(spare, rel=1e-9)
    assert r["cost"]["spare_gbp_m"] == pytest.approx(30 * 1000 * spare / 1e6, rel=1e-9)
    existing = (22 * 400 * 42 + 2 * (1000 * DER["ccgt"] * 84 + 500 * DER["ocgt"] * 84)) / 1e6
    assert r["cost"]["existing_gbp_m"] == pytest.approx(existing, rel=1e-9)
    kept = (22 * 100 * 42 + 2 * 100 * 84) / 1e6
    assert r["cost"]["kept_gbp_m"] == pytest.approx(kept, rel=1e-12)
    assert r["cost"]["kept_interconnection_gbp_m"] == pytest.approx(kept, rel=1e-12)
    assert r["cost"]["power_gbp_m"] == pytest.approx(existing + new_cost + 30 * 1000 * spare / 1e6, rel=1e-9)


def test_kept_coal_held_to_2025s_energy_limit_by_no1s_cap_stack(D):
    """Made up: coal A 1,000 MW (uncapped) and B 500 MW held to 3 hours a year, CCGT 1,000 MW, oil 500 MW the
    dearest; 10 hours at 1.5 GW; the coal cap 50%. Limit = 0.5 x 1,000 x 10 + 3 x 500 = 6,500 MWh (No. 1's
    coal_energy_limit_mwh on the survivors). Uncapped, coal (cheapest, 10/0.4 + 1 = 26) would make 1,500 x 0.90479 x
    10 = 13,572 MWh; held, the block makes the limit to the bisection's tolerance."""
    r = run(D, [1.5] * 10, [st("A", "coal", 1000.0), st("B", "coal", 500.0, cap_hours=3.0), st("C", "ccgt", 1000.0),
                            st("O", "oil", 500.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=0.5)
    assert r["coal"]["limit_mwh"] == pytest.approx(6500.0, rel=1e-12)
    assert r["coal"]["running_cut"] == 1.0              # re-ordering alone meets it: no cut (C35 changes nothing here)
    assert 6500.0 * 0.995 < r["existing"]["coal"]["mwh"] <= 6500.0 * (1 + 1e-4)
    assert r["existing"]["coal"]["mwh"] + r["existing"]["ccgt"]["mwh"] + r["existing"]["oil"]["mwh"] == \
        pytest.approx(15000.0, rel=1e-12)


def test_fuel_burned_and_emissions_by_no1s_factors(D):
    """Made up: CCGT 1,000 MW alone, 10 hours at 0.5 GW: 5,000 MWh at 0.5 = 10,000 MWh of gas; CO2 0.18194 t per
    MWh of gas (No. 1's carbon.CO2_T_PER_MWH_GAS_GCV) = 1,819.4 t."""
    r = run(D, [0.5] * 10, [st("C", "ccgt", 1000.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    assert r["fuel_twh"]["gas"] == pytest.approx(10000 / 1e6, rel=1e-12)
    assert r["fuel_twh"]["coal"] == 0.0
    assert r["emissions_mtco2"] == pytest.approx(10000 * 0.18194 / 1e6, rel=1e-12)


def test_each_stations_margin_is_its_share_of_its_blocks(D):
    """Made up: two CCGTs of 600 and 400 MW in one block, 10 hours at 0.5 GW with oil setting no price: price 42 =
    the CCGT's own running cost, so the margin is nil; at 1.2 GW the oil sets 164 and the CCGT block earns (164 - 42)
    on 904.79 MW for 10 hours, split 0.6 / 0.4."""
    a_c = 1000 * DER["ccgt"]
    r = run(D, [1.2] * 10, [st("C1", "ccgt", 600.0), st("C2", "ccgt", 400.0), st("O", "oil", 500.0)],
            {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    m = r["station_margin_gbp_m"]
    assert m[("C1", "all")] == pytest.approx(0.6 * (164 - 42) * a_c * 10 / 1e6, rel=1e-12)
    assert m[("C2", "all")] == pytest.approx(0.4 * (164 - 42) * a_c * 10 / 1e6, rel=1e-12)
    assert m[("O", "all")] == pytest.approx(0.0, abs=1e-9)


def test_m8_inputs_the_fleets_average_de_rating_and_load_factor(D):
    """Made up: CCGT 1,000 MW and oil 500 MW, no new plant; 24 hours as the first test. De-rating (1,000 x 0.90479
    + 500 x 0.92967) / 1,500; load factor (12 x 500 + 12 x 1,200) / (1,500 x 24)."""
    r = run(D, [0.5] * 12 + [1.2] * 12, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)],
            {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    assert r["m8"]["derating"] == pytest.approx((1000 * DER["ccgt"] + 500 * DER["ocgt"]) / 1500, rel=1e-12)
    assert r["m8"]["load_factor"] == pytest.approx((12 * 500 + 12 * 1200) / (1500 * 24), rel=1e-12)


def test_oil_emissions_by_desnzs_2026_gas_oil_factor(D):
    """C26: DESNZ, GHG conversion factors 2026, full set, sheet "Fuels", "Gas oil", "kWh (Gross CV)", "kg CO2e of CO2
    per unit": 0.25359 (row 86), the column and edition of No. 1's natural gas 0.18194 (row 42). Made up: oil 500 MW
    alone, 10 hours at 0.4 GW: 4,000 MWh at 0.25 = 16,000 MWh of oil, 16,000 x 0.25359 t."""
    from gascf.forward import dispatch
    assert dispatch.oil_co2_t_per_mwh() == pytest.approx(0.25359, rel=1e-12)
    r = run(D, [0.4] * 10, [st("O", "oil", 500.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    assert r["fuel_twh"]["oil"] == pytest.approx(16000 / 1e6, rel=1e-12)
    assert r["emissions_mtco2"] == pytest.approx(16000 * 0.25359 / 1e6, rel=1e-12)
    assert r["emissions_by_fuel_mtco2"]["oil"] == pytest.approx(16000 * 0.25359 / 1e6, rel=1e-12)
    assert "emissions_note" not in r


def test_pumping_is_met_by_the_fleet_and_netted_in_cost_kept_at_the_hours_price(D):
    """C25, made-up day: CCGT 1,000 MW (42 £/MWh), oil 500 MW (164); 24 hours at 0.5 GW but hours 0-3 at 0.2 GW;
    imports 100 MW every hour; pumping 300 MW in hours 0-3 (a negative kept part). The fleet makes demand less imports
    plus pumping: 0.2 GW - 100 + 300 = 400 MW in hours 0-3, 400 MW in the rest; supply = demand + pumping hour by hour.
    cost.kept = imports 100 x 24 x 42 less pumping 300 x 4 x 42."""
    n = 24
    demand = [0.2] * 4 + [0.5] * 20
    pump = [-300.0] * 4 + [0.0] * 20
    r = run(D, demand, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0},
            kept={"imports": [100.0] * n, "pumping": pump})
    assert r["existing"]["ccgt"]["mwh"] == pytest.approx(400 * 24, rel=1e-12)
    sup = r["existing"]["ccgt"]["mwh"] + r["existing"]["oil"]["mwh"] + sum(r["kept_mwh"].values())
    assert sup == pytest.approx(sum(demand) * 1e3, rel=1e-12)
    assert r["cost"]["kept_by_part_gbp_m"]["pumping"] == pytest.approx(-300 * 4 * 42 / 1e6, rel=1e-12)
    assert r["cost"]["kept_gbp_m"] == pytest.approx((100 * 24 * 42 - 300 * 4 * 42) / 1e6, rel=1e-12)


# ---------------------------------------------------------------- C35: kept coal's limit when re-ordering cannot meet it


def full_stack(D, cap):
    """Made up: coal 1,000 MW (10/0.4 + 1 = 26 £/MWh), CCGT 1,000 MW (42), oil 500 MW (164); 10 hours at 3.0 GW,
    above the whole stack (available 1,000 x 0.90479 + 1,000 x 0.90479 + 500 x 0.92967 = 2,274.4 MW), so every block
    runs in every hour and moving coal to the top of the stack changes nothing."""
    return run(D, [3.0] * 10, [st("K", "coal", 1000.0), st("C", "ccgt", 1000.0), st("O", "oil", 500.0)],
               {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=cap)


def test_a_coal_limit_no_share_can_meet_leaves_no_empty_block_to_stop_the_walk(D):
    """The defect: the search on the share ends at nil, and a 0 MW coal block first in the stack stopped No. 1's walk,
    so the plant Britain has served nothing. After C35 it serves its running capacity in every hour."""
    r = full_stack(D, 0.5)
    for b in ("ccgt", "oil"):
        assert r["existing"][b]["mwh"] == pytest.approx(r["existing"][b]["derated_mw"] * 10, rel=1e-12), b
    assert r["existing"]["coal"]["mwh"] > 0


def test_c35_coals_running_capacity_is_cut_until_its_energy_meets_the_limit(D):
    """C35, by hand: limit 0.5 x 1,000 x 10 = 5,000 MWh; coal available 904.79 MW for 10 hours would make 9,047.9; the
    running share is cut to 5,000 / 9,047.9 = 0.5526 (to the search's tolerance, 1e-4 on the share, the lower side,
    as No. 1's). New plant makes what is left: 3,000 MW in every hour less the running existing plant; the standard
    still counts coal's whole de-rated capacity."""
    r = full_stack(D, 0.5)
    a_k, a_c, a_o = 1000 * DER["ccgt"], 1000 * DER["ccgt"], 500 * DER["ocgt"]
    assert r["coal"]["limit_mwh"] == pytest.approx(5000.0, rel=1e-12)
    assert 5000.0 * (1 - 2e-4) <= r["existing"]["coal"]["mwh"] <= 5000.0
    assert r["coal"]["running_cut"] == pytest.approx(5000.0 / (a_k * 10), abs=1e-4)
    supply = sum(r["existing"][b]["mwh"] for b in r["existing"]) + sum(r["new"]["gen_mwh"].values())
    assert supply == pytest.approx(3000.0 * 10, rel=1e-12)
    assert r["new"]["ocgt_mw"] + r["new"]["ccgt_mw"] + r["new"]["coal_mw"] == pytest.approx(
        3000.0 - a_c - a_o - r["existing"]["coal"]["mwh"] / 10, rel=1e-9)
    assert r["existing_derated_mw"] == pytest.approx(a_k + a_c + a_o, rel=1e-12)
    assert r["existing"]["coal"]["derated_mw"] == pytest.approx(a_k, rel=1e-12)


def test_c35_the_new_block_is_larger_by_what_coal_no_longer_makes_and_supply_meets_demand_every_hour(D):
    """Against the same year with the cap at 100% (limit 10,000 MWh, above the 9,047.9 coal can make: no cut)."""
    cut, free = full_stack(D, 0.5), full_stack(D, 1.0)
    assert free["coal"]["running_cut"] == 1.0
    lost = free["existing"]["coal"]["mwh"] - cut["existing"]["coal"]["mwh"]
    assert sum(cut["new"]["gen_mwh"].values()) - sum(free["new"]["gen_mwh"].values()) == pytest.approx(lost, rel=1e-9)
    assert cut["firm"]["derated_gw"] >= free["firm"]["derated_gw"]
    assert cut["existing_derated_mw"] == free["existing_derated_mw"]
    for h in range(10):
        assert cut["supply_mw"][h] == pytest.approx(3000.0, rel=1e-12)


def test_c35_who_sets_the_price_when_the_whole_stack_runs(D):
    """Every hour new plant runs (all OCGT: 10 hours at one level, the cheaper strip), so P2's price is the larger of
    the dearest existing block running (oil, 164) and the new OCGT's 20/0.25 + 4 = 84: the oil, in all 10 hours."""
    r = full_stack(D, 0.5)
    assert r["price_gbp_mwh"] == [pytest.approx(164.0)] * 10
    assert r["price_setter_hours"] == {"oil": 10}


# ---------------------------------------------------------------- C38: the order the stations run in


ETA_OLD = {**ETA, "ccgt": 0.4}           # made up: the old CCGT block at 0.4, so 20/0.4 + 2 = 52 £/MWh


def c38_day(D, order):
    """Made up: old CCGT 1,000 MW (52 £/MWh), old oil 500 MW (oil at 40 £/MWh, 40/0.25 + 4 = 164); a kit
    whose new CCGT has a yearly fixed cost of 10 £/kW (running cost 20/0.5 + 2 = 42) and new OCGT 30 (20/0.25 + 4 =
    84). 24 hours: 4 at 0.5 GW, 8 at 1.0 GW, 12 at 2.0 GW. The plant Britain has (available 904.79 + 464.84 =
    1,369.63 MW) leaves 630.37 MW short in the 12 hours at 2.0 GW; each 50 MW strip runs half the hours, so CCGT
    (10,000 + 42 x 0.5 x 24 = 10,504 £ per MW) beats OCGT (30,000 + 84 x 12 = 31,008): 630.37 MW of new CCGT and,
    for its own de-rating, 630.37 x (1 - 0.90479) / 0.92967 MW of new OCGT."""
    k = made_up_kit(fc={"ccgt": 10.0, "ocgt": 30.0, "coal": 200.0})
    demand = [0.5] * 4 + [1.0] * 8 + [2.0] * 12
    return run(D, demand, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)], {"gas": 20.0, "oil": 40.0, "coal": 100.0},
               kit=k, eta=ETA_OLD, order=order)


A_C, A_O = 1000 * 0.9047928565664226, 500 * 0.9296726492952627
SHORT = 2000 - A_C - A_O
OWN_SPARE = SHORT * (1 - 0.9047928565664226) / 0.9296726492952627


def test_the_order_has_no_default(D):
    with pytest.raises(TypeError):
        D.run_year(2030, [0.5], kept_mw={"imports": [0.0]}, hydro_mw=[0.0], survivors=[st("C", "ccgt", 1000.0)],
                   kit=made_up_kit(), prices={"gas": 20.0, "oil": 40.0, "coal": 10.0}, transport=None,
                   listed_required_gw=0.0, eta=ETA, derating=DER)
    with pytest.raises(ValueError, match="order"):
        run(D, [0.5], [st("C", "ccgt", 1000.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0}, order="merit")


def test_new_plant_is_sized_the_same_under_either_order(D):
    for order in ("existing_first", "cheapest_first"):
        r = c38_day(D, order)
        assert r["new"]["ccgt_mw"] == pytest.approx(SHORT, rel=1e-9), order
        assert r["new"]["ocgt_mw"] == 0.0 and r["new"]["spare_mw"] == pytest.approx(OWN_SPARE, rel=1e-9), order


def test_cheapest_first_runs_new_ccgt_before_the_dearer_old_ccgt_and_oil_only_when_all_cheaper_is_full(D):
    """Under cheapest_first, the new block in the order at its de-rated capacity (C40: new CCGT at ECR's CCGT
    factor, 630.37 x 0.90479 = 570.35 MW; its own spare OCGT at the OCGT factor, 64.56 x 0.92967 = 60.02 MW): 0.5 GW
    hours, new CCGT alone (500 MW), price 42; 1.0 GW hours, new CCGT 570.35 then old CCGT 429.65, price 52; 2.0 GW
    hours, new CCGT 570.35, old CCGT 904.79, new OCGT 60.02, then oil the rest (464.84, all it has), price 164. Not a
    fault here: R7's "new plant run before the plant Britain has" was written for the design's order (P1), which
    C38's remedy sets aside."""
    r = c38_day(D, "cheapest_first")
    n_c, n_o = SHORT * DER["ccgt"], OWN_SPARE * DER["ocgt"]
    oil_h = 2000 - n_c - A_C - n_o
    assert oil_h == pytest.approx(A_O, rel=1e-12)
    assert r["new"]["gen_mwh"]["ccgt"] == pytest.approx(4 * 500 + 8 * n_c + 12 * n_c, rel=1e-9)
    assert r["new"]["gen_mwh"]["ocgt"] == pytest.approx(12 * n_o, rel=1e-9)
    assert r["existing"]["ccgt"]["mwh"] == pytest.approx(8 * (1000 - n_c) + 12 * A_C, rel=1e-9)
    assert r["existing"]["oil"]["mwh"] == pytest.approx(12 * oil_h, rel=1e-9)
    assert r["price_gbp_mwh"] == [pytest.approx(42.0)] * 4 + [pytest.approx(52.0)] * 8 + [pytest.approx(164.0)] * 12
    assert r["price_setter_hours"] == {"new_ccgt": 4, "ccgt": 8, "oil": 12}
    for h, d in enumerate([0.5] * 4 + [1.0] * 8 + [2.0] * 12):
        assert r["supply_mw"][h] == pytest.approx(d * 1e3, rel=1e-12)


def test_c40_new_plant_never_runs_above_its_de_rated_capacity_under_cheapest_first(D):
    """C40 (B-R1): new combined-cycle plant's output in any hour is never above its capacity times ECR's CCGT
    de-rating factor (630.37 x 0.90479 = 570.35 MW on the made-up day), nor new open-cycle plant's above its
    capacity times the OCGT factor; at 8e08986 new CCGT ran at its full 630.37 MW in the 1.0 and 2.0 GW hours."""
    r = c38_day(D, "cheapest_first")
    assert r["new"]["gen_mwh"]["ccgt"] <= 24 * SHORT * DER["ccgt"] * (1 + 1e-12)
    assert max(r["new_hourly_mw"]) == pytest.approx(SHORT * DER["ccgt"] + OWN_SPARE * DER["ocgt"], rel=1e-9)
    lf = r["new"]["gen_mwh"]["ccgt"] / (SHORT * 24)
    assert lf == pytest.approx((4 * 500 + 20 * SHORT * DER["ccgt"]) / (SHORT * 24), rel=1e-9)
    assert lf < DER["ccgt"]


def test_existing_first_keeps_the_designs_order_on_the_same_day(D):
    """Planted fault (R7) caught under existing_first: the plant Britain has first. 0.5 GW: old CCGT 500, price 52;
    1.0 GW: old CCGT 904.79 and oil 95.21, price 164; 2.0 GW: both full, new plant the rest, price 164 (the oil is
    dearer than the new CCGT's 42)."""
    r = c38_day(D, "existing_first")
    assert r["new"]["gen_mwh"]["ccgt"] == pytest.approx(12 * SHORT, rel=1e-9)
    assert r["existing"]["oil"]["mwh"] == pytest.approx(8 * (1000 - A_C) + 12 * A_O, rel=1e-9)
    assert r["price_gbp_mwh"] == [pytest.approx(52.0)] * 4 + [pytest.approx(164.0)] * 20
    assert r["price_setter_hours"] == {"ccgt": 4, "oil": 20}


def test_new_plant_is_paid_its_sizings_fixed_cost_and_the_fuel_and_running_cost_of_what_it_makes(D):
    """Fixed: 10 x 1,000 x 630.37 + 30 x 1,000 x 64.56 (the sizing's, either order); fuel and running on output:
    CCGT x (20/0.5 + 2), OCGT x (20/0.25 + 4)."""
    fixed = (10 * 1000 * SHORT + 30 * 1000 * OWN_SPARE) / 1e6
    for order, ccgt_mwh, ocgt_mwh in (("existing_first", 12 * SHORT, 0.0),
                                      ("cheapest_first", 4 * 500 + 20 * SHORT * DER["ccgt"],
                                       12 * OWN_SPARE * DER["ocgt"])):
        r = c38_day(D, order)
        want = fixed + (ccgt_mwh * 42 + ocgt_mwh * 84) / 1e6
        assert r["cost"]["new_gbp_m"] == pytest.approx(want, rel=1e-9), order
        assert r["fuel_twh"]["gas"] == pytest.approx(
            (ccgt_mwh / 0.5 + ocgt_mwh / 0.25 + r["existing"]["ccgt"]["mwh"] / 0.4) / 1e6, rel=1e-9), order


def test_cheapest_first_pays_the_plant_britain_has_and_kept_output_the_price(D):
    r = c38_day(D, "cheapest_first")
    ex = (8 * (1000 - SHORT * DER["ccgt"]) * 52 + 12 * (A_C + A_O) * 164) / 1e6        # C40: new plant de-rated
    assert r["cost"]["existing_gbp_m"] == pytest.approx(ex, rel=1e-9)
    assert r["cost"]["power_gbp_m"] == pytest.approx(ex + r["cost"]["new_gbp_m"] + r["cost"]["spare_gbp_m"], rel=1e-12)


def test_cheapest_first_holds_kept_coal_to_its_limit_on_a_full_stack(D):
    """The full made-up stack of C35's tests (10 hours at 3.0 GW, coal cap 50%, limit 5,000 MWh) under
    cheapest_first: coal stays within its limit and supply meets demand every hour."""
    r = run(D, [3.0] * 10, [st("K", "coal", 1000.0), st("C", "ccgt", 1000.0), st("O", "oil", 500.0)],
            {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=0.5, order="cheapest_first")
    assert r["existing"]["coal"]["mwh"] <= 5000.0 * (1 + 1e-4)
    assert all(x == pytest.approx(3000.0, rel=1e-12) for x in r["supply_mw"])


def test_cheapest_first_moves_kept_coals_share_just_below_the_dearest_block_which_stays_last(D):
    """C38 as corrected: No. 1's device on the whole order (`_cap_stack`: "just below the dearest block, which stays
    last"). Made up: coal K 1,000 MW (26 £/MWh), CCGT 1,000 (42), other gas G 500 (20/0.3 + 4 = 70.67), oil 500
    (164); 5 hours at 2.2 GW and 5 at 0.5 GW; no new plant (2.2 GW is below the 2,739.3 MW available); cap 50%, limit
    5,000 MWh. Order: coal (share s), CCGT, other gas, the moved coal, oil. High hours: 2,200 - 904.79 - 464.84 =
    830.37 MW of coal in all (in place and moved), oil nil; low hours: coal 904.79 s, the rest CCGT. So 5 x 830.37 + 5
    x 904.79 s = 5,000 gives s = 0.18748, coal 169.63 MW in the low hours. The moved coal runs before the oil; the oil
    runs only when everything else is full (here never)."""
    a_k = 1000 * DER["ccgt"]
    r = run(D, [2.2] * 5 + [0.5] * 5, [st("K", "coal", 1000.0), st("C", "ccgt", 1000.0),
                                       st("G", "other_gas", 500.0), st("O", "oil", 500.0)],
            {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=0.5, order="cheapest_first")
    high = 2200 - a_k - 500 * DER["ocgt"]
    s = (5000 - 5 * high) / (5 * a_k)
    assert r["coal"]["scale"] == pytest.approx(s, abs=1e-4)
    assert 5000 * (1 - 1e-4) <= r["existing"]["coal"]["mwh"] <= 5000.0
    assert r["existing"]["oil"]["mwh"] == 0.0
    assert r["existing"]["other_gas"]["mwh"] == pytest.approx(5 * 500 * DER["ocgt"], rel=1e-9)
    assert r["price_gbp_mwh"][:5] == [pytest.approx(20 / 0.3 + 4)] * 5
    assert r["price_gbp_mwh"][5:] == [pytest.approx(42.0)] * 5


def test_where_the_dearest_block_is_the_coal_itself_the_moved_share_goes_last(D):
    """No. 1's `_cap_stack`: if the dearest block is the coal, the moved share goes after it."""
    st_ = D.cap_stack([("ccgt", 900.0, 42.0), ("coal", 800.0, 251.0)], 0.25)
    assert st_ == [("ccgt", 900.0, 42.0), ("coal", 200.0, 251.0), ("coal", 600.0, 251.0)]


def test_c40_new_coal_is_held_to_its_de_rated_capacity_under_cheapest_first(D):
    """C40 for new coal (the recheck's F4), made up: c38's day with coal at 10 £/MWh and a kit whose new coal has a
    yearly fixed cost of 10 £/kW (running cost 10/0.4 + 1 = 26), new OCGT 10 (84) and new CCGT 200 (42). Each 50 MW
    strip runs half the hours: coal 10,000 + 26 x 12 = 10,312 £ per MW beats OCGT's 10,000 + 84 x 12 = 11,008 and
    CCGT's 200,504, so the 630.37 MW short is new coal. Cheapest first it runs before everything, at no more than
    630.37 x 0.90479 = 570.35 MW (ECR's CCGT factor, as it is counted for the standard): 500 MW in the four 0.5 GW
    hours and 570.35 MW in the other twenty."""
    k = made_up_kit(fc={"ccgt": 200.0, "ocgt": 10.0, "coal": 10.0})
    demand = [0.5] * 4 + [1.0] * 8 + [2.0] * 12
    r = run(D, demand, [st("C", "ccgt", 1000.0), st("O", "oil", 500.0)], {"gas": 20.0, "oil": 40.0, "coal": 10.0},
            kit=k, eta=ETA_OLD, order="cheapest_first")
    assert r["new"]["coal_mw"] == pytest.approx(SHORT, rel=1e-9) and r["new"]["ccgt_mw"] == 0.0
    assert r["new"]["gen_mwh"]["coal"] == pytest.approx(4 * 500 + 20 * SHORT * DER["ccgt"], rel=1e-9)
    assert r["price_gbp_mwh"][:4] == [pytest.approx(26.0)] * 4
