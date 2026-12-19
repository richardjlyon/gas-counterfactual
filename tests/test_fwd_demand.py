"""The route's demand, its parts and the cases (forward-spec.md 2.1 to 2.6, rulings C3 and C7).

Seam: `gascf.forward.demand`'s public functions. Expected values are hand sums typed from the sources' printed cells:

- The CCC's full dataset (`data/raw/forward/ccc_7cb/The-Seventh-Carbon-Budget-full-dataset.xlsx`), sheet
  `Subsector-level data`, variable "Energy: gross demand electricity", column H (value); sheet `Economy-wide data`,
  "Energy: final demand electricity" and "Energy: gross demand electricity", column F. Each cell's row is named
  beside its value.
- The delivery plan's Appendix C, Table 8 (printed p. 202-203), as its text copy prints it.
- UK FIRES, *Absolute Zero*, printed pp. 11 and 13; Figure 1.14's flows (items-1-16.md item 13).

A part is the sum over its subsectors of (Balanced Pathway less Baseline) where that is above nothing (2.4).
"""
from __future__ import annotations

import pytest

from gascf.forward.demand import Reading

# The readings of the demand as built at 8e08986 (rulings C19, C3, the design's 2.4): the things' starting point
# `whole_2025`, the plan's scaling of heat `off`, the route's demand `increases_only` (C43, C44, C45).
RB = Reading("whole_2025", "off", "increases_only")


@pytest.fixture(scope="module")
def D():
    from gascf.forward import demand
    return demand


# Subsector-level data, "Energy: gross demand electricity": (Balanced Pathway, Baseline), rows as printed.
HEAT_2026 = 2.820762827965965 - 0            # Heat in new homes, rows 30319 / 57671 (existing homes below baseline)
ROAD_2026 = ((0.5264515470735303 - 0.117373517042317)        # Bus 34427 / 59595
             + (13.10847853606922 - 4.741146825172451)       # Car 35155 / 59933
             + (0.1554437463810716 - 0)                      # HGV 35883 / 60271
             + (0.02047269867329034 - 0.007111956556635064)  # Motorcycle 36611 / 60609
             + (1.055456334878305 - 0.4600852479587848))     # Van 38795 / 61623
REST_2026 = ((0.4368716488978102 - 0.4167456866733456)       # Cement and lime 15759 / 50911
             + (16.52272079631452 - 15.64085442025782)       # Chemicals 16487 / 51249
             + (2.206865044352564 - 1.383702884362435)       # Iron and steel 18671 / 52263
             + (4.470093862986451 - 4.234034465845057)       # Non-ferrous metals 19399 / 52601
             + (0.0871065 - 0)                               # Non-road mobile machinery 20127 / 52939
             + (0.620123416695145 - 0)                       # Other surface transport 37339 / 60947
             + (4.47571525704736 - 4.468215444297026))       # Rail 38067 / 61285

HEAT_2050 = (108.8143093985908 - 19.96302) + (31.27685381533409 - 0)   # rows 29615/57357, 30343/57695
ROAD_2050 = ((4.846103225083631 - 0.0725332643539663) + (87.4278596479074 - 4.640630466725113)
             + (28.7560753240033 - 0) + (0.4295947987419992 - 0.006869870017312683)
             + (27.79822043704034 - 0.4486457863203069))     # Bus, Car, HGV, Motorcycle, Van: rows 34451.. 61647
REST_2050 = ((0.5084351961664101) + (4.123624764126122) + (14.1363188991595) + (0.7629597724609564)
             + (2.102074585374933) + (1.450906325843706 - 0.5163622693905213)
             + (32.86837564362493 - 21.48758102545381) + (18.76813870176174 - 13.40733576040536)
             + (7.042706445433358 - 5.60980052717828) + (1.966933358501622 - 1.005974382555313)
             + (9.158707504482166 - 5.844416815481823) + (4.466882) + (52.00746421488748 - 39.03839560532529)
             + (4.106265497302213 - 3.928947009153503) + (92.65880268068071 - 84.9879898697772)
             + (28.07197946822022 - 14.93103887732537) + (3.391608158275364) + (0.213589846186541)
             + (0.1272518393440506) + (2.837947195883724) + (10.74304503712049 - 6.618894338009946))

HEAT_2037 = (59.09161650514324 - 20.10297) + (15.27034585017654 - 0)   # rows 29602/57344, 30330/57682
ROAD_2037 = ((3.062380689497863 - 0.05648126658450696) + (69.3944808122687 - 4.3551008645893)
             + (14.6040317809663 - 0) + (0.3503415649911941 - 0.006987260437540953)
             + (19.96351368475291 - 0.3721022778471883))

HEAT_2025 = 1.809755003158118                                           # Heat in new homes, row 30318
ROAD_2025 = ((0.3674026260268872 - 0.1213073632788139) + (9.379197876450135 - 4.825935092863759)
             + 0.02747425513886126 + (0.01205246153141402 - 0.007267639024945739)
             + (0.6549597085684946 - 0.4770546140695672))
REST_2025 = (2.168126502192787 - 1.417285689330966) + 0.5659313891917994   # Iron and steel; Other surface transport

# Economy-wide data, "Energy: final demand electricity", Baseline: 2025 row 1952, 2026 row 1953, 2037 row 1964,
# 2050 row 1977.
BASE_FINAL = {2025: 275.4062865109466, 2026: 275.9523584579913, 2037: 308.8611761298865, 2050: 356.5896969321593}


@pytest.mark.parametrize("year,heat,road,rest", [
    (2025, HEAT_2025, ROAD_2025, REST_2025), (2026, HEAT_2026, ROAD_2026, REST_2026),
    (2050, HEAT_2050, ROAD_2050, REST_2050)])
def test_the_parts_policy_adds_are_the_positive_differences_by_subsector(D, year, heat, road, rest):
    p = D.parts_twh(year)
    assert p["heat"] == pytest.approx(heat, rel=1e-12)
    assert p["road"] == pytest.approx(road, rel=1e-12)
    assert p["rest"] == pytest.approx(rest, rel=1e-12)


def test_a_year_between_the_ends_2037(D):
    p = D.parts_twh(2037)
    assert p["heat"] == pytest.approx(HEAT_2037, rel=1e-12)
    assert p["road"] == pytest.approx(ROAD_2037, rel=1e-12)


def test_a_subsector_below_its_baseline_adds_nothing(D):
    # 2026, "Heat in existing homes": pathway below baseline, so heat is new homes alone.
    assert D.parts_twh(2026)["heat"] == pytest.approx(2.820762827965965, rel=1e-12)


@pytest.mark.parametrize("year,heat,road,rest", [
    (2026, HEAT_2026, ROAD_2026, REST_2026), (2050, HEAT_2050, ROAD_2050, REST_2050)])
def test_route_a_demand_by_case(D, year, heat, road, rest):
    b = BASE_FINAL[year]
    assert D.route_a_demand_twh(year, "whole", reading=RB) == pytest.approx(b + heat + road + rest, rel=1e-12)
    assert D.route_a_demand_twh(year, "less_heat", reading=RB) == pytest.approx(b + road + rest, rel=1e-12)
    assert D.route_a_demand_twh(year, "less_road", reading=RB) == pytest.approx(b + heat + rest, rel=1e-12)
    assert D.route_a_demand_twh(year, "less_rest", reading=RB) == pytest.approx(b + heat + road, rel=1e-12)
    assert D.route_a_demand_twh(year, "less_all", reading=RB) == pytest.approx(b, rel=1e-12)


def test_route_a_2025_for_the_join(D):
    assert D.route_a_demand_twh(2025, "whole", reading=RB) == pytest.approx(
        BASE_FINAL[2025] + HEAT_2025 + ROAD_2025 + REST_2025, rel=1e-12)


def test_an_unknown_case_or_a_year_the_ccc_does_not_print_stops(D):
    with pytest.raises(KeyError):
        D.route_a_demand_twh(2030, "less_cars", reading=RB)
    with pytest.raises(KeyError):
        D.route_a_demand_twh(2051, "whole", reading=RB)


def test_the_heat_part_is_the_cccs_as_ruling_c3_has_it(D):
    """C3: the CCC prints no count of new homes with heat pumps by year (its method models new homes top-down; `M11`
    and chart 7.2.4 cover existing homes only), so there is no matching quantity and the heat part stays the CCC's,
    in the plan's years too. 2030: Heat in existing homes 25.60643767370794 less 20.43167, Heat in new homes
    7.050783061524437 (Subsector-level data, as printed)."""
    assert D.HEAT_PUMP_SCALING is None
    assert D.parts_twh(2030)["heat"] == pytest.approx((25.60643767370794 - 20.43167) + 7.050783061524437, rel=1e-12)


# -- the plan's figures, printed beside as checks (2.2; C3)

def test_the_plans_heat_pumps_are_read_from_table_8_as_a_check(D):
    # "Cumulative heat pumps installed domestically", "Million installations": 0.3 0.5 2.5 9.3
    assert D.plan_table_8()["heat_pumps_million"] == {2023: 0.3, 2025: 0.5, 2030: 2.5, 2035: 9.3}


def test_the_plans_generation_is_read_from_table_8_as_a_check(D):
    # "Electricity generation a", "TWh": 270 274 316 434
    assert D.plan_table_8()["generation_twh"] == {2023: 270.0, 2025: 274.0, 2030: 316.0, 2035: 434.0}


def test_the_gross_against_final_gap(D):
    # Economy-wide data, Balanced Pathway: gross 2050 row 1197 692.0252594617826, final row 313 682.3951338738594;
    # 2037 rows 1184, 300.
    assert D.gross_final_gap_twh(2050) == pytest.approx(692.0252594617826 - 682.3951338738594, rel=1e-12)
    assert D.gross_final_gap_twh(2037) == pytest.approx(496.1989746829212 - 494.7319138129052, rel=1e-12)
    assert D.gross_final_gap_twh(2026) == pytest.approx(0.0, abs=1e-9)        # rows 1173, 289: equal


# -- case b's 2050 figure and FIRES's proportions (2.6; C7)

def test_fires_2050_supply_is_580_exactly(D):
    # "by 2050, the UK can be expected to generate around 580 TWh of electricity without emissions" (printed p. 11)
    assert D.fires_2050_twh() == 580


def test_fires_proportions_over_the_seven_uses_as_ruling_c7_has_them(D):
    s = D.fires_shares()
    assert s["heat"] == pytest.approx((227 + 240) / 883, rel=1e-15)
    assert s["road"] == pytest.approx(232 / 883, rel=1e-15)
    assert s["rest"] == pytest.approx((111 + 20 + 11 + 42) / 883, rel=1e-15)


def test_fires_proportions_with_losses_in_rest_are_given_beside(D):
    s = D.fires_shares(losses_in_rest=True)
    assert s["rest"] == pytest.approx(261 / 960, rel=1e-15)
    assert s["heat"] == pytest.approx(467 / 960, rel=1e-15)


def test_fires_flows_add_to_the_960_twh_its_text_prints(D):
    assert sum(D.fires_figure_1_14().values()) == 960


def test_every_quantity_has_its_unit_label_and_basis(D):
    for name, m in D.QUANTITIES.items():
        assert m["unit"] and m["label"] and m["basis"] in ("measured", "modelled", "estimated"), name


# -- volume by 2.3 (the route's whole case), from v4-s43's 2025 volume (run file years[2025].volume_twh 264.899257)

D_2025 = BASE_FINAL[2025] + HEAT_2025 + ROAD_2025 + REST_2025


def test_the_whole_volume_joins_v4_s43s_2025_exactly(D):
    assert D.route_a_volume_whole_twh(2025, reading=RB) == 264.899257


@pytest.mark.parametrize("year,d", [(2026, BASE_FINAL[2026] + HEAT_2026 + ROAD_2026 + REST_2026),
                                    (2050, BASE_FINAL[2050] + HEAT_2050 + ROAD_2050 + REST_2050)])
def test_the_whole_volume_grows_with_the_uks_demand(D, year, d):
    assert D.route_a_volume_whole_twh(year, reading=RB) == pytest.approx(264.899257 * d / D_2025, rel=1e-12)


# -- each case's volume (ruling C19): V_case(y) = V_2025 x D_case(y) / D(2025), D(2025) the route's whole 2025 demand

K_A = 264.899257 / D_2025          # run file years[2025].volume_twh over route a's whole 2025 demand


@pytest.mark.parametrize("case,removed", [("whole", 0.0), ("less_heat", HEAT_2050), ("less_road", ROAD_2050),
                                          ("less_rest", REST_2050), ("less_all", HEAT_2050 + ROAD_2050 + REST_2050)])
def test_route_a_case_volumes_in_2050_divide_by_the_whole_2025_demand(D, case, removed):
    whole = BASE_FINAL[2050] + HEAT_2050 + ROAD_2050 + REST_2050
    assert D.volume_case_twh("a", 2050, case, reading=RB) == pytest.approx(K_A * (whole - removed), rel=1e-12)


def test_route_a_less_all_in_2025_takes_2025s_things_off(D):
    assert D.volume_case_twh("a", 2025, "less_all", reading=RB) == pytest.approx(K_A * BASE_FINAL[2025], rel=1e-12)
    assert D.volume_case_twh("a", 2025, "whole", reading=RB) == 264.899257


def test_the_parts_on_the_volume_basis(D):
    p = D.parts_volume_twh("a", 2026, reading=RB)
    assert p["heat"] == pytest.approx(HEAT_2026 * K_A, rel=1e-12)
    assert p["road"] == pytest.approx(ROAD_2026 * K_A, rel=1e-12)
    assert p["rest"] == pytest.approx(REST_2026 * K_A, rel=1e-12)


# -- case b (ruling C20): a straight line from the Balanced Pathway's 2025 final demand (Economy-wide data row 288,
# 278.6497560809311 TWh) to FIRES's 580 in 2050; its things are the line less the CCC baseline's final demand,
# split by C7's shares (467, 232, 184 of 883).

BP_2025 = 278.6497560809311


def test_case_b_starts_at_the_pathways_2025_final_demand_and_ends_at_580(D):
    assert D.demand_twh("b", 2025, "whole", reading=RB) == pytest.approx(BP_2025, rel=1e-15)
    assert D.demand_twh("b", 2050, "whole", reading=RB) == 580


def test_case_b_a_middle_year_by_hand(D):
    d = BP_2025 + (580 - BP_2025) * 12 / 25                       # 2037
    assert D.demand_twh("b", 2037, "whole", reading=RB) == pytest.approx(d, rel=1e-12)
    things = d - BASE_FINAL[2037]
    p = D.parts_twh_route("b", 2037, reading=RB)
    assert p["heat"] == pytest.approx(things * 467 / 883, rel=1e-12)
    assert p["road"] == pytest.approx(things * 232 / 883, rel=1e-12)
    assert p["rest"] == pytest.approx(things * 184 / 883, rel=1e-12)
    assert sum(p.values()) == pytest.approx(things, rel=1e-12)
    assert D.demand_twh("b", 2037, "less_all", reading=RB) == pytest.approx(BASE_FINAL[2037], rel=1e-12)
    assert D.demand_twh("b", 2037, "less_road", reading=RB) == pytest.approx(d - things * 232 / 883, rel=1e-12)


def test_under_whole_2025_case_b_volumes_divide_by_its_own_whole_2025_demand(D):
    """The things' starting point `whole_2025` (ruling C19, one of C43's two readings): every case of a route over the
    route's whole 2025 demand; case b's is the Balanced Pathway's 2025 final demand (C20)."""
    assert D.volume_case_twh("b", 2025, "whole", reading=RB) == pytest.approx(264.899257, rel=1e-15)
    assert D.volume_case_twh("b", 2050, "whole", reading=RB) == pytest.approx(264.899257 * 580 / BP_2025, rel=1e-12)
    assert D.volume_case_twh("b", 2050, "less_all", reading=RB) == pytest.approx(264.899257 * BASE_FINAL[2050] / BP_2025,
                                                                     rel=1e-12)


def test_route_a_through_the_route_door_is_route_a(D):
    assert D.demand_twh("a", 2050, "less_heat", reading=RB) == pytest.approx(BASE_FINAL[2050] + ROAD_2050 + REST_2050, rel=1e-12)
    assert D.parts_twh_route("a", 2050, reading=RB)["heat"] == pytest.approx(HEAT_2050, rel=1e-12)


def test_case_bs_start_words_give_the_three_candidates(D):
    """C20: the words give the three candidates and their sizes, made from the values read (lessons log 8)."""
    w = D.case_b_start_words(reading=RB)
    for s in ("278.6", "275.4", "283.5", "580"):
        assert s in w


# -- the things' starting point `as_written` (ruling C43): design 2.3 to the letter, each case over its own 2025 demand,
# V_case(y) = V_2025 x D_case(y) / D_case(2025), so every case's 2025 volume is v4-s43's 264.899257 TWh.

AW = Reading("as_written", "off", "increases_only")
D_2026 = BASE_FINAL[2026] + HEAT_2026 + ROAD_2026 + REST_2026
D_2050 = BASE_FINAL[2050] + HEAT_2050 + ROAD_2050 + REST_2050


@pytest.mark.parametrize("route", ["a", "b"])
def test_as_written_every_cases_2025_volume_is_v4_s43s(D, route):
    for case in D.CASES:
        assert D.volume_case_twh(route, 2025, case, reading=AW) == pytest.approx(264.899257, rel=1e-15), case


def test_as_written_route_a_2026_the_things_by_hand(D):
    """2026: whole 264.899257 x D(2026) / D(2025); less_all 264.899257 x 275.9523584579913 / 275.4062865109466
    (the baseline's final demand, rows 1953 and 1952) = 265.42; the things 6.43 TWh (the checker's sum: 271.86 less
    265.42), against 14.05 under whole_2025."""
    whole = 264.899257 * D_2026 / D_2025
    less_all = 264.899257 * BASE_FINAL[2026] / BASE_FINAL[2025]
    assert D.volume_case_twh("a", 2026, "whole", reading=AW) == pytest.approx(whole, rel=1e-12)
    assert D.volume_case_twh("a", 2026, "less_all", reading=AW) == pytest.approx(less_all, rel=1e-12)
    assert less_all == pytest.approx(265.42, abs=0.005)
    assert whole - less_all == pytest.approx(6.43, abs=0.005)
    assert D.things_volume_twh("a", 2026, reading=AW) == pytest.approx(whole - less_all, rel=1e-12)
    assert D.things_volume_twh("a", 2026, reading=RB) == pytest.approx(14.05, abs=0.005)


def test_as_written_route_a_2050_a_case_with_one_part_removed_over_its_own_2025(D):
    v = 264.899257 * (D_2050 - HEAT_2050) / (D_2025 - HEAT_2025)
    assert D.volume_case_twh("a", 2050, "less_heat", reading=AW) == pytest.approx(v, rel=1e-12)


def test_as_written_a_parts_volume_is_how_far_the_years_volume_falls_without_it(D):
    """Design 2.8's own measure of a part's energy, "the year's energy falls by the part's energy": under
    `as_written` no factor turns a part's UK TWh into Great Britain's volume, so a part on the volume basis is the
    whole case's volume less the case without that part."""
    whole = 264.899257 * D_2050 / D_2025
    want = {"heat": whole - 264.899257 * (D_2050 - HEAT_2050) / (D_2025 - HEAT_2025),
            "road": whole - 264.899257 * (D_2050 - ROAD_2050) / (D_2025 - ROAD_2025),
            "rest": whole - 264.899257 * (D_2050 - REST_2050) / (D_2025 - REST_2025)}
    got = D.parts_volume_twh("a", 2050, reading=AW)
    for p in want:
        assert got[p] == pytest.approx(want[p], rel=1e-12), p


def test_as_written_case_b_each_case_over_its_own_2025(D):
    """Case b, less_all: the baseline's final demand over its own 2025 (275.4062865109466), not over 278.65."""
    assert D.volume_case_twh("b", 2050, "less_all", reading=AW) == pytest.approx(
        264.899257 * BASE_FINAL[2050] / BASE_FINAL[2025], rel=1e-12)
    assert D.volume_case_twh("b", 2050, "whole", reading=AW) == pytest.approx(264.899257 * 580 / BP_2025, rel=1e-12)


def test_as_written_the_three_parts_do_not_add_to_the_things(D):
    """Under `as_written` the parts on the volume basis do not add to the things' volume (route a, 2050, by hand from
    the typed rows: the parts 318.93 TWh against the things' 324.95, 1.85% short), so C24's "in every hour the three
    parts add to the things" holds under `whole_2025` only; the demand's own identity (the parts add to whole less
    less_all, UK TWh) holds under both."""
    V = 264.899257
    whole = V * D_2050 / D_2025
    parts = sum(whole - V * (D_2050 - p50) / (D_2025 - p25)
                for p50, p25 in ((HEAT_2050, HEAT_2025), (ROAD_2050, ROAD_2025), (REST_2050, REST_2025)))
    things = whole - V * BASE_FINAL[2050] / BASE_FINAL[2025]
    assert parts / things - 1 == pytest.approx(-0.0185, abs=0.0005)
    assert sum(D.parts_volume_twh("a", 2050, reading=AW).values()) == pytest.approx(parts, rel=1e-12)
    assert D.things_volume_twh("a", 2050, reading=AW) == pytest.approx(things, rel=1e-12)
    uk = D.parts_twh_route("a", 2050, reading=AW)
    assert sum(uk.values()) == pytest.approx(D.demand_twh("a", 2050, "whole", reading=AW)
                                             - D.demand_twh("a", 2050, "less_all", reading=AW), rel=1e-12)


# -- the route's demand (ruling C45): three readings; the parts are the increases in all three. The fixer's own sum
# straight from the saved dataset (`/srv/aios/staging/w301/fixer/negsum.py`, not through gascf), Subsector-level data,
# "Energy: gross demand electricity", UK, Balanced Pathway less Baseline, every subsector: the increases and the
# decreases (the conductor's: 8.136 / 67.151 / 358.355 and -4.893 / -17.854 / -22.793 in 2025 / 2030 / 2050).
INC = {2025: 8.136049423690444, 2030: 67.15050331458656, 2050: 358.3545979140647}
DEC = {2025: -4.8925798537060565, 2030: -17.854286835456627, 2050: -22.792668579141328}
BASE_FINAL_2030 = 283.7438934283126           # Economy-wide data, Baseline, final demand, 2030
PATH = {2050: (682.3951338738594, 692.0252594617826)}      # Balanced Pathway final and gross demand, 2050
RP = Reading("whole_2025", "off", "route_at_pathway")
NET = Reading("whole_2025", "off", "net")


@pytest.mark.parametrize("year", [2025, 2030, 2050])
def test_the_decreases_left_out_of_the_things(D, year):
    assert D.decreases_twh(year) == pytest.approx(DEC[year], rel=1e-12)
    assert sum(D.parts_twh(year).values()) == pytest.approx(INC[year], rel=1e-12)


@pytest.mark.parametrize("reading", [RB, RP, NET])
def test_the_parts_are_the_increases_under_every_reading(D, reading):
    assert sum(D.parts_twh_route("a", 2030, reading=reading).values()) == pytest.approx(INC[2030], rel=1e-12)


def test_route_at_pathway_the_pathways_own_demand_and_the_things_in_full(D):
    whole = BASE_FINAL_2030 + INC[2030] + DEC[2030]
    assert D.demand_twh("a", 2030, "whole", reading=RP) == pytest.approx(whole, rel=1e-12)
    assert D.demand_twh("a", 2030, "less_all", reading=RP) == pytest.approx(whole - INC[2030], rel=1e-12)
    p = D.parts_twh(2030)
    assert D.demand_twh("a", 2030, "less_road", reading=RP) == pytest.approx(whole - p["road"], rel=1e-12)


def test_net_the_pathways_own_demand_without_the_things_the_baseline(D):
    whole = BASE_FINAL_2030 + INC[2030] + DEC[2030]
    assert D.demand_twh("a", 2030, "whole", reading=NET) == pytest.approx(whole, rel=1e-12)
    assert D.demand_twh("a", 2030, "less_all", reading=NET) == pytest.approx(BASE_FINAL_2030, rel=1e-12)
    p = D.parts_twh(2030)
    assert D.demand_twh("a", 2030, "less_heat", reading=NET) == pytest.approx(whole - p["heat"], rel=1e-12)
    things = (D.demand_twh("a", 2030, "whole", reading=NET) - D.demand_twh("a", 2030, "less_all", reading=NET))
    assert things == pytest.approx(INC[2030] + DEC[2030], rel=1e-12)
    assert things < sum(p.values())                  # the two-run figure smaller than the three parts' energy


@pytest.mark.parametrize("reading", [RP, NET])
def test_under_the_pathway_readings_the_two_routes_start_at_one_2025_demand_and_one_factor(D, reading):
    """Route a's 2025: 275.4062865109466 + 8.136049423690444 - 4.8925798537060565 = 278.6497560809310, the Balanced
    Pathway's own 2025 final demand, where case b's line starts (C20; Economy-wide data row 288)."""
    assert D.demand_twh("a", 2025, "whole", reading=reading) == pytest.approx(BP_2025, rel=1e-12)
    assert D.demand_twh("b", 2025, "whole", reading=reading) == pytest.approx(BP_2025, rel=1e-15)
    assert D.volume_factor("a", reading=reading) == pytest.approx(D.volume_factor("b", reading=reading), rel=1e-12)
    assert D.volume_factor("a", reading=reading) == pytest.approx(264.899257 / BP_2025, rel=1e-12)


@pytest.mark.parametrize("reading", [RB, RP, NET])
def test_case_b_is_the_same_under_every_route_demand_reading(D, reading):
    """Case b's line already starts at the Balanced Pathway's own 2025 demand (C20) and its things are the line less
    the baseline: C45's readings move route a only."""
    for case in D.CASES:
        assert D.volume_case_twh("b", 2040, case, reading=reading) == D.volume_case_twh("b", 2040, case, reading=RB)


def test_the_routes_whole_demand_beside_the_cccs_own(D):
    """2050: route a's whole demand under each reading beside the Balanced Pathway's final (682.40) and gross (692.03)
    demand: increases only 714.94 (the baseline plus the increases), the two pathway readings 692.15."""
    final, gross = PATH[2050]
    for reading, want in ((RB, BASE_FINAL[2050] + INC[2050]), (RP, BASE_FINAL[2050] + INC[2050] + DEC[2050]),
                          (NET, BASE_FINAL[2050] + INC[2050] + DEC[2050])):
        c = D.route_demand_against_ccc(2050, reading=reading)
        assert c["route_a_twh"] == pytest.approx(want, rel=1e-12)
        assert c["ccc_final_twh"] == pytest.approx(final, rel=1e-12)
        assert c["ccc_gross_twh"] == pytest.approx(gross, rel=1e-12)


# -- the plan's scaling of heat (ruling C44): `on` is design 2.2 as written. The CCC's matching quantity: the sum of
# M11's "Cumulative deployment" rows whose measure names a heat pump and whose "Baseline emissions source" is not a
# heat pump, four nations (CCC methodology accompanying data, sheet M11; the fixer's own sum straight from the saved
# workbook, `/srv/aios/staging/w301/fixer/m11sum.py`, 269 rows; item 8's figures agree): 2025 83,882; 2026 192,928;
# 2030 1,323,274; 2035 6,983,413. The plan's Table 8, "Cumulative heat pumps installed domestically", million: 2025
# 0.5, 2030 2.5, 2035 9.3, joined by straight lines (2026: 0.9). The ratio of additions since 2025, the last (2035's)
# held to 2037, the CCC's own from 2038.
HP = Reading("whole_2025", "on", "increases_only")
M11 = {2025: 83882, 2026: 192928, 2030: 1323274, 2035: 6983413}


@pytest.mark.parametrize("year,ratio", [
    (2030, (2.5 - 0.5) / ((1323274 - 83882) / 1e6)),        # 1.614 (item 8)
    (2035, (9.3 - 0.5) / ((6983413 - 83882) / 1e6)),        # 1.275 (item 8)
    (2026, (0.9 - 0.5) / ((192928 - 83882) / 1e6)),         # 3.668: both additions small
    (2036, (9.3 - 0.5) / ((6983413 - 83882) / 1e6)),        # 2035's held
    (2037, (9.3 - 0.5) / ((6983413 - 83882) / 1e6)),
    (2038, 1.0), (2050, 1.0), (2025, 1.0)])
def test_the_plans_ratio_of_heat_pumps_added_since_2025(D, year, ratio):
    assert D.heat_plan_ratio(year) == pytest.approx(ratio, rel=1e-12)


def test_the_ratios_are_item_8s():
    assert (2.5 - 0.5) / ((1323274 - 83882) / 1e6) == pytest.approx(1.614, abs=5e-4)
    assert (9.3 - 0.5) / ((6983413 - 83882) / 1e6) == pytest.approx(1.275, abs=5e-4)


def test_heat_plan_on_scales_the_heat_part_and_nothing_else(D):
    r = (2.5 - 0.5) / ((1323274 - 83882) / 1e6)
    heat_2030 = (25.60643767370794 - 20.43167) + 7.050783061524437
    p = D.parts_twh_route("a", 2030, reading=HP)
    q = D.parts_twh(2030)
    assert p["heat"] == pytest.approx(heat_2030 * r, rel=1e-12)
    assert p["road"] == q["road"] and p["rest"] == q["rest"]
    assert D.demand_twh("a", 2030, "whole", reading=HP) == pytest.approx(
        D.demand_twh("a", 2030, "whole", reading=RB) + heat_2030 * (r - 1), rel=1e-12)
    assert D.parts_twh_route("a", 2038, reading=HP) == D.parts_twh(2038)


def test_heat_plan_on_leaves_2025_and_case_b_alone(D):
    assert D.demand_twh("a", 2025, "whole", reading=HP) == D.demand_twh("a", 2025, "whole", reading=RB)
    assert D.parts_twh_route("b", 2030, reading=HP) == D.parts_twh_route("b", 2030, reading=RB)


def test_the_words_follow_the_reading_in_force(D):
    on = D.reading_words(reading=Reading("as_written", "on", "net"))
    off = D.reading_words(reading=RB)
    assert set(on) == set(off) == {"fwd.words.reading.things_start", "fwd.words.reading.heat_plan",
                                   "fwd.words.reading.route_demand", "fwd.words.weak.parts",
                                   "fwd.words.weak.two_factors"}
    assert "1.61" in on["fwd.words.reading.heat_plan"] and "1.28" in on["fwd.words.reading.heat_plan"]
    assert "2026 to 2029" in on["fwd.words.reading.heat_plan"]
    assert "1.61" not in off["fwd.words.reading.heat_plan"]
    assert "own 2025" in on["fwd.words.reading.things_start"]
    assert "whole demand in 2025" in off["fwd.words.reading.things_start"]
    assert "less the decreases" in on["fwd.words.reading.route_demand"]
    assert "below its baseline stays" in off["fwd.words.reading.route_demand"]
    for w in (*on.values(), *off.values()):
        assert "_" not in w


@pytest.mark.parametrize("reading,says", [(RB, "raises"), (Reading("whole_2025", "off", "route_at_pathway"), "keeps"),
                                          (Reading("whole_2025", "off", "net"), "less the decreases")])
def test_the_weak_point_on_the_parts_is_true_of_the_reading_in_force(D, reading, says):
    """Weak point 11 rewritten (A-R5, C45): it gives the decreases' size from the check figures (UK TWh, 2025 4.9,
    2030 17.9, 2050 22.8) and says what they do to the total under the reading in force."""
    w = D.reading_words(reading=reading)["fwd.words.weak.parts"]
    assert says in w
    for size in ("4.9", "17.9", "22.8"):
        assert size in w
    assert "split more than the total" not in w


# -- the check of the release candidate, R2: the label of every `demand_twh` key is a printed word and follows the
# reading of the route's demand, as route a's words do; case b's runs carry the same label key, so it says case b's
# demand too (the straight line from the Balanced Pathway's 2025 final demand to UK FIRES's 2050 figure).

def test_the_demand_label_follows_the_routes_demand_and_says_case_bs(D):
    from gascf.forward.demand import Reading
    lab = {rd: D.labels(reading=Reading("as_written", "off", rd))["demand_twh"]["label"] for rd in D.ROUTE_DEMANDS}
    at_pathway = ("route a, the CCC Balanced Pathway's own demand, its baseline final demand plus what the pathway "
                  "adds less what it saves, subsector by subsector")
    assert at_pathway in lab["route_at_pathway"] and at_pathway in lab["net"]
    assert "less what it saves" not in lab["increases_only"]
    assert ("route a, the Climate Change Committee's baseline final demand plus the parts its Balanced Pathway adds"
            in lab["increases_only"])
    assert "without all three, the CCC's baseline" in lab["net"]
    assert "without all three" not in lab["route_at_pathway"] and "without all three" not in lab["increases_only"]
    for s in lab.values():
        assert s.startswith("Electricity used in the year across the UK, by the case's route: ")
        assert ("case b, a straight line from the CCC Balanced Pathway's 2025 final demand to UK FIRES's 2050 "
                "figure") in s
        assert "less any part the case removes" in s
