"""Keeping or closing a station the country has (forward-spec.md P6, P7; R7).

Seam: `gascf.forward.keep_close.step(...)`: last year's survivors in, this year's results and next year's survivors
out. Fleets, kits and curves are made up (24-hour "years") for testing the rule's order; expected values are hand
sums written out in each test. The life-extension figure is No. 1's file's: CEPA and GHD (May 2025), Table 2.2,
option 1B, "£81/kW (2024 values)" for 5 years (`life_extension.py`), so 81 / 5 = 16.2 £/kW a year."""
from __future__ import annotations

import dataclasses

import pytest

from test_fwd_dispatch import DER, ETA, made_up_kit, st

LIFE_EXT = 81 / 5


@pytest.fixture(autouse=True)
def clean():
    from gascf.forward import conventions
    conventions.reset()
    yield
    conventions.reset()


@pytest.fixture
def KC():
    from gascf.forward import keep_close
    return keep_close


def kit_small(ocgt_capital=0.0):
    """Made up: yearly fixed and keep-open costs CCGT 1, OCGT 0.5, coal 2 £/kW; variable 2, 4, 1 £/MWh; OCGT with
    `ocgt_capital` £/kW of construction cost (so a new OCGT's yearly fixed cost is above its keep-open cost)."""
    k = made_up_kit(fc={"ccgt": 1.0, "ocgt": 0.5, "coal": 2.0})
    if ocgt_capital:
        p = dataclasses.replace(k.plants["ocgt"].plant, construction_gbp_kw={"low": ocgt_capital,
                                                                             "medium": ocgt_capital,
                                                                             "high": ocgt_capital})
        k = dataclasses.replace(k, plants={**k.plants, "ocgt": dataclasses.replace(k.plants["ocgt"], plant=p)})
    return k


def step(KC, demand, survivors, prices, listed_gw=0.0, kit=None, order="existing_first", **kw):
    n = len(demand)
    return KC.step(2030, demand, kept_mw={"imports": [0.0] * n}, hydro_mw=[0.0] * n, survivors=survivors,
                   kit=kit or kit_small(), prices=prices, transport=None, listed_required_gw=listed_gw, eta=ETA,
                   derating=DER, order=order, **kw)


def rows(r):
    return {(x["name"], x["unit"]): x for x in r["keep_close"]}


def test_a_station_whose_margin_covers_its_cost_stays_unpaid_and_one_not_needed_closes_the_year_after(KC):
    """CCGT C 1,000 MW (commissioned 2010, life to 2035): 12 hours at 1.2 GW priced by the oil at 40/0.25 + 4 = 164,
    margin (164 - 42) x 904.79 x 12 = £1.32m, cost of staying 1 £/kW x 1,000,000 kW = £1m: it covers. Oil O 500 MW
    sets the price, margin nil, cost £0.25m; the standard needs nothing (0 GW): O closes.
    Planted fault (R7): a closing applied within the same year's run: O still runs this year."""
    survivors = [st("C", "ccgt", 1000.0, commissioned=2010), st("O", "oil", 500.0, commissioned=2010)]
    r, nxt = step(KC, [0.5] * 12 + [1.2] * 12, survivors, {"gas": 20.0, "oil": 40.0, "coal": 10.0})
    k = rows(r)
    assert k[("C", "all")]["margin_gbp_m"] == pytest.approx((164 - 42) * 1000 * DER["ccgt"] * 12 / 1e6, rel=1e-12)
    assert k[("C", "all")]["cost_of_staying_gbp_m"] == pytest.approx(1.0, rel=1e-12)
    assert k[("C", "all")]["decision"] == "covers" and k[("C", "all")]["paid_gbp_m"] == 0.0
    assert k[("O", "all")]["decision"] == "closed"
    assert r["existing"]["oil"]["mwh"] == pytest.approx(12 * (1200 - 1000 * DER["ccgt"]), rel=1e-12)
    assert [s.name for s in nxt] == ["C"]
    assert r["closed_mw"] == {"coal": 0.0, "ccgt": 0.0, "other_gas": 0.0, "oil": 500.0}
    assert r["cost"]["shortfall_paid_gbp_m"] == 0.0


def test_a_station_past_its_life_is_tested_not_closed_and_bears_the_extension_cost(KC):
    """Planted fault (R7): a station closed at its life with no keep-or-close test. C (commissioned 1990, life 25, so
    past it in 2030) bears 1 + 16.2 £/kW = £17.2m; oil at 500 £/MWh sets 500/0.25 + 4 = 2,004 in 12 hours, so C's
    margin (2,004 - 42) x 904.79 x 12 = £21.30m covers it: C stays."""
    survivors = [st("C", "ccgt", 1000.0, commissioned=1990), st("O", "oil", 500.0, commissioned=2010)]
    r, nxt = step(KC, [0.5] * 12 + [1.2] * 12, survivors, {"gas": 20.0, "oil": 500.0, "coal": 10.0})
    c = rows(r)[("C", "all")]
    assert c["past_life"] is True
    assert c["cost_of_staying_gbp_m"] == pytest.approx((1 + LIFE_EXT) * 1e6 / 1e6, rel=1e-12)
    assert c["margin_gbp_m"] == pytest.approx((2004 - 42) * 1000 * DER["ccgt"] * 12 / 1e6, rel=1e-12)
    assert c["decision"] == "covers"
    assert "C" in [s.name for s in nxt]


def test_the_rest_are_kept_smallest_shortfall_per_derated_kw_first_while_the_standard_needs_them(KC):
    """C 1,000 MW CCGT (42 £/MWh), O 500 MW oil (10/0.25 + 4 = 44), G 200 MW other gas (20/0.3 + 4 = 70.67); 12 hours
    at 1.45 GW, so G runs 1,450 - 904.79 - 464.84 = 80.37 MW and sets 70.67. Margins: C (70.67 - 42) x 904.79 x 12,
    O (70.67 - 44) x 464.84 x 12, G nil; costs C £1m, O £0.25m, G £0.1m. Shortfall per de-rated kW: O 0.218, G 0.538,
    C 0.761, all below a new OCGT's (with 100 £/kW of capital). The standard needs 600 MW: O stays (need 135.2 MW
    left), G stays (need below nil after), C closes."""
    a = {"C": 1000 * DER["ccgt"], "O": 500 * DER["ocgt"], "G": 200 * DER["ocgt"]}
    p_g = 20 / 0.3 + 4
    survivors = [st("C", "ccgt", 1000.0, commissioned=2010), st("O", "oil", 500.0, commissioned=2010),
                 st("G", "other_gas", 200.0, commissioned=2010)]
    r, nxt = step(KC, [0.5] * 12 + [1.45] * 12, survivors, {"gas": 20.0, "oil": 10.0, "coal": 10.0}, listed_gw=0.6,
                  kit=kit_small(ocgt_capital=100.0))
    k = rows(r)
    m_c = (p_g - 42) * a["C"] * 12 / 1e6
    m_o = (p_g - 44) * a["O"] * 12 / 1e6
    assert k[("C", "all")]["margin_gbp_m"] == pytest.approx(m_c, rel=1e-9)
    assert k[("O", "all")]["shortfall_per_derated_kw"] == pytest.approx((0.25 - m_o) * 1e6 / (a["O"] * 1e3), rel=1e-9)
    assert k[("G", "all")]["shortfall_per_derated_kw"] == pytest.approx(0.1e6 / (a["G"] * 1e3), rel=1e-9)
    assert [k[(n, "all")]["decision"] for n in ("O", "G", "C")] == ["paid", "paid", "closed"]
    assert r["cost"]["shortfall_paid_gbp_m"] == pytest.approx((0.25 - m_o) + 0.1, rel=1e-9)
    assert r["cost"]["power_gbp_m"] == pytest.approx(r["cost"]["existing_gbp_m"] + r["cost"]["new_gbp_m"]
                                                     + r["cost"]["spare_gbp_m"] + (0.25 - m_o) + 0.1, rel=1e-12)
    assert sorted(s.name for s in nxt) == ["G", "O"]


def test_a_station_whose_shortfall_is_above_a_new_ocgts_fixed_cost_closes_even_where_needed(KC):
    """C past its life: cost £17.2m, margin as above (oil at 40: 164 sets the price), shortfall per de-rated kW about
    17.6 £/kW, above a new OCGT's yearly fixed cost per de-rated kW with 100 £/kW of capital (about 11): C closes,
    though the standard (3 GW) still needs it."""
    survivors = [st("C", "ccgt", 1000.0, commissioned=1990), st("O", "oil", 500.0, commissioned=2010)]
    r, nxt = step(KC, [0.5] * 12 + [1.2] * 12, survivors, {"gas": 20.0, "oil": 40.0, "coal": 10.0}, listed_gw=3.0,
                  kit=kit_small(ocgt_capital=100.0))
    c = rows(r)[("C", "all")]
    assert c["shortfall_per_derated_kw"] > r["ocgt_cap_gbp_kw_derated"]
    assert c["decision"] == "closed"
    assert rows(r)[("O", "all")]["decision"] == "paid"
    assert [s.name for s in nxt] == ["O"]


def test_coal_past_its_life_bears_no_extension_in_central_and_the_borrowed_gas_figure_under_coal_life_ext(KC):
    """Coal K 1,000 MW commissioned 1970 (life 35: past it). Keep-open 2 £/kW; with coal_life_ext, 2 + 16.2."""
    survivors = [st("K", "coal", 1000.0, commissioned=1970, life=35)]
    r, _ = step(KC, [0.5] * 24, survivors, {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=1.0)
    assert rows(r)[("K", "all")]["cost_of_staying_gbp_m"] == pytest.approx(2.0, rel=1e-12)
    r2, _ = step(KC, [0.5] * 24, survivors, {"gas": 20.0, "oil": 40.0, "coal": 10.0}, coal_lf_cap=1.0,
                 coal_life_ext=True)
    assert rows(r2)[("K", "all")]["cost_of_staying_gbp_m"] == pytest.approx(2.0 + LIFE_EXT, rel=1e-12)


def test_one_made_up_year_run_end_to_end_on_the_real_fleet_kit_fuel_and_kept_output(KC):
    """2026 on a made-up curve (8,760 hours, 30 GW mean, daily swing 8 GW, winter swing 7 GW), the real 2025 fleet,
    EGC 2025's kit, DESNZ's reference fuel, kept output (Sizewell B to 2035, named), No. 1's standard alone. R4's
    identity: the fleet's output + kept output + hydro = the demand within 0.5% (here exactly: no hour has kept output
    above demand); the cost parts add; kept output is paid in cost.kept only; no carbon key is read."""
    import math
    from gascf.forward import conventions, fuel, kept, kit, standard, stations
    y = 2026
    curve = [30 + 8 * math.sin(2 * math.pi * (h % 24 - 8) / 24) + 7 * math.cos(2 * math.pi * h / 8760)
             for h in range(8760)]
    km = kept.hourly_mw(y, curve, sizewell_b_close=2035)
    hydro = km.pop("hydro")
    kgw = [(km["nuclear"][h] + km["pumped_storage"][h]) / 1e3 for h in range(8760)]
    req = standard.requirement({2012: curve}, {2012: kgw}, 0.0, "no1", join=False)
    pr = {f: fuel.fuel_gbp_mwh(f, y, "reference") for f in ("gas", "coal", "oil")}
    r, nxt = KC.step(y, curve, kept_mw=km, hydro_mw=hydro, survivors=stations.fleet_2025(),
                     kit=kit.forward_edition(y), prices=pr, transport=fuel.transport(),
                     listed_required_gw=req["listed_required_gw"], order="existing_first")
    sup = (sum(v["mwh"] for v in r["existing"].values()) + sum(r["new"]["gen_mwh"].values())
           + sum(r["kept_mwh"].values()) + r["hydro_mwh"])
    assert sup == pytest.approx(sum(curve) * 1e3, rel=0.005)
    c = r["cost"]
    assert c["power_gbp_m"] == pytest.approx(c["existing_gbp_m"] + c["hydro_gbp_m"] + c["new_gbp_m"]
                                             + c["spare_gbp_m"] + c["shortfall_paid_gbp_m"], rel=1e-12)
    assert c["kept_gbp_m"] == pytest.approx(sum(c["kept_by_part_gbp_m"].values()), rel=1e-12)
    assert r["coal"]["mwh"] <= r["coal"]["limit_mwh"] * (1 + 1e-4)
    assert {b: v["mw"] for b, v in r["existing"].items()} == pytest.approx(
        {"coal": 8401.0, "ccgt": 29946.0, "other_gas": 2557.4, "oil": 994.68}, rel=1e-12)
    assert len(nxt) + sum(1 for x in r["keep_close"] if x["decision"] == "closed") == len(stations.fleet_2025())
    conventions.assert_none_refused_read()


def test_under_cheapest_first_a_station_that_never_runs_has_a_nil_margin_and_is_tested_as_any_other(KC):
    """C38: oil O never runs under cheapest_first (24 hours at 0.5 GW, below the old CCGT alone); its margin is nil,
    its cost of staying £0.25m; the standard needs nothing: it closes, with no error (C, at its own
    running cost all day, earns nil too and closes as well)."""
    survivors = [st("C", "ccgt", 1000.0, commissioned=2010), st("O", "oil", 500.0, commissioned=2010)]
    r, nxt = step(KC, [0.5] * 24, survivors, {"gas": 20.0, "oil": 40.0, "coal": 10.0}, order="cheapest_first")
    o = rows(r)[("O", "all")]
    assert r["existing"]["oil"]["mwh"] == 0.0
    assert o["margin_gbp_m"] == 0.0 and o["decision"] == "closed"
    assert "O" not in [s.name for s in nxt]
