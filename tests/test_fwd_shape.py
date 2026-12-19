"""The year's hourly curve (forward-spec.md 2.7) and a curve with a part removed (2.8).

Seam: `gascf.forward.shape`'s public functions. Expected values are typed from the CCC's hourly results workbook
(`data/raw/forward/ccc_7cb/The-Seventh-Carbon-Budget-methodology-accompanying-data-electricity-supply-hourly-results.xlsx`,
sheet `Data`, column F "Electricity demand without electrolysis", GW), each cell named by its row, and from NESO's
FES 2025 data workbook, sheet `ED1`. Column sums are of the printed cells, by a separate read on 23 Nov 2026
(math.fsum over rows named), typed here.

One test file reads the hourly workbook once (about 500 MB at its peak on VM 113, about 10 s).
"""
from __future__ import annotations

import pytest

from gascf.forward.demand import Reading

# The readings of the demand as built at 8e08986 (rulings C19, C3, the design's 2.4): the things' starting point
# `whole_2025`, the plan's scaling of heat `off`, the route's demand `increases_only` (C43, C44, C45).
RB = Reading("whole_2025", "off", "increases_only")

# Data!F: weather 2012, year 2025 rows 6-8765; 2030 rows 8766-17525; 2050 rows 43806-52565.
H1 = {(2012, 2025): 33.52, (2012, 2030): 45.01, (2012, 2050): 94, (1987, 2025): 32.11, (2010, 2025): 36.28}
H4380 = {(2012, 2025): 31.44, (2012, 2030): 36.489999999999995}
PEAK = {(2012, 2025): (51.4, 8323), (2012, 2030): (61.01, 758), (1987, 2025): (53.73, 283),
        (2010, 2025): (52.89, 8179), (2012, 2050): (131.01, 757)}
SUM_GWH = {(2012, 2025): 307570.4, (2012, 2030): 367597.87, (1987, 2025): 307359.94, (2010, 2025): 308389.27}


@pytest.fixture(scope="module")
def S():
    from gascf.forward import shape
    return shape


@pytest.mark.parametrize("wy", [1987, 2010, 2012])
def test_every_printed_curve_has_8760_hours(S, wy):
    for y in (2025, 2030, 2035, 2040, 2045, 2050):
        assert len(S.ccc_curve_gw(wy, y)) == 8760


def test_a_printed_years_curve_is_the_cccs_own(S):
    c = S.ccc_curve_gw(2012, 2025)
    assert c[0] == 33.52 and c[4379] == 31.44 and max(c) == 51.4 and c.index(51.4) == 8322


def test_a_year_between_printed_ones_is_the_straight_line_hour_by_hour(S):
    c = S.ccc_curve_gw(2012, 2026)            # 4/5 of 2025's, 1/5 of 2030's
    assert c[0] == pytest.approx(0.8 * 33.52 + 0.2 * 45.01, rel=1e-12)
    assert c[4379] == pytest.approx(0.8 * 31.44 + 0.2 * 36.489999999999995, rel=1e-12)
    c = S.ccc_curve_gw(2012, 2028)
    assert c[0] == pytest.approx(0.4 * 33.52 + 0.6 * 45.01, rel=1e-12)


def test_a_year_the_ccc_does_not_reach_stops(S):
    with pytest.raises(KeyError):
        S.ccc_curve_gw(2012, 2051)
    with pytest.raises(KeyError):
        S.ccc_curve_gw(2011, 2030)


def test_the_curve_is_scaled_to_the_years_volume(S):
    c = S.scaled_curve_gw(2012, 2025, 264.899257)       # v4-s43's 2025 volume, TWh
    k = 264899.257 / 307570.4
    assert sum(c) == pytest.approx(264899.257, rel=1e-12)
    assert max(c) == pytest.approx(51.4 * k, rel=1e-12)
    assert c[0] == pytest.approx(33.52 * k, rel=1e-12)


def test_the_1987_and_2010_curves_on_the_same_scaling(S):
    c87 = S.scaled_curve_gw(1987, 2025, 264.899257)
    c10 = S.scaled_curve_gw(2010, 2025, 264.899257)
    assert max(c87) == pytest.approx(53.73 * 264899.257 / 307359.94, rel=1e-12)
    assert max(c10) == pytest.approx(52.89 * 264899.257 / 308389.27, rel=1e-12)


# -- 2.8's rest: no published peak, so its peak share is its energy share (kept for the 2.8 check, C24)

def test_rest_has_no_published_peak_so_its_peak_share_is_its_energy_share(S):
    assert S.part_peak_gw("rest", energy_twh=0.025, year=2040, curve_gw=[10.0, 20.0, 30.0, 40.0]) == \
        pytest.approx(10.0, rel=1e-12)     # 25 GWh of 100 GWh, times the 40 GW peak


# -- FES 2025's peak-to-energy ratios, from the pathway nearest the CCC's 2050 final demand

def test_the_fes_pathway_is_holistic_transition(S):
    # ED1 "GBFES System Demand: Total", 2050, GWh: Hydrogen Evolution 797,120; Electric Engagement 784,736;
    # Falling Behind 558,750; Holistic Transition 705,223. The CCC's Balanced Pathway 2050 final demand
    # 682.3951 TWh (Economy-wide data row 313): nearest is Holistic Transition (22.8 TWh off).
    assert S.fes_pathway() == "Holistic Transition"


def test_the_heat_parts_peak_by_fes_ratio(S):
    # ED1, Holistic Transition, 2050: "Residential Heat Pumps at Peak" 22.243 GW; "Residential Heat Pumps" 53,878.279 GWh.
    assert S.part_peak_gw("heat", energy_twh=100.0, year=2050) == pytest.approx(100e3 * 22.243 / 53878.279, rel=1e-12)


def test_the_road_parts_peak_by_fes_ratio(S):
    # ED1, Holistic Transition, 2030: EVs at peak, residential 0.5 + commercial 1.7 GW; EV demand, residential
    # 20,689.549 + commercial 11,511.9 GWh.
    want = 10e3 * (0.5 + 1.7) / (20689.549 + 11511.9)
    assert S.part_peak_gw("road", energy_twh=10.0, year=2030) == pytest.approx(want, rel=1e-12)


def test_every_quantity_has_its_unit_label_and_basis(S):
    for name, m in S.QUANTITIES.items():
        assert m["unit"] and m["label"] and m["basis"] in ("measured", "modelled", "estimated"), name


# -- a case's curve (ruling C24, with C19's volumes). less_all: the CCC's own printed 2025 curve of the same weather
# year scaled to the case's volume; one part removed: (1 - w) whole(h) + w less_all(h), w the part's share of the
# things' energy. Data!F, weather 2012: 2025 hour 1 33.52 (row 6), column sum 307,570.4 GWh; 2050 hour 1 94
# (row 43806), peak 131.01 (row 44562), column sum 767,331.96. Weather 1987, 2025: hour 1 32.11, sum 307,359.94.

ROUTES_YEARS = [("a", 2030), ("a", 2050), ("b", 2040), ("b", 2050)]


@pytest.mark.parametrize("route", ["a", "b"])
def test_the_whole_curve_is_the_cccs_shape_on_the_whole_volume(S, route):
    from gascf.forward import demand
    v = demand.volume_case_twh(route, 2050, "whole", reading=RB)
    c = S.case_curve_gw(route, 2050, "whole", 2012, reading=RB)
    assert sum(c) == pytest.approx(v * 1e3, rel=1e-12)
    assert max(c) == pytest.approx(131.01 * v * 1e3 / 767331.96, rel=1e-12)


@pytest.mark.parametrize("route,year", ROUTES_YEARS)
def test_every_cases_curve_sums_to_its_volume(S, route, year):
    from gascf.forward import demand
    for case in demand.CASES:
        assert sum(S.case_curve_gw(route, year, case, 2012, reading=RB)) == pytest.approx(
            demand.volume_case_twh(route, year, case, reading=RB) * 1e3, rel=1e-12), case


@pytest.mark.parametrize("route", ["a", "b"])
def test_hour_1_of_2050_case_by_case(S, route):
    from gascf.forward import demand
    v = {c: demand.volume_case_twh(route, 2050, c, reading=RB) * 1e3 for c in demand.CASES}
    p = demand.parts_volume_twh(route, 2050, reading=RB)
    whole_h1 = 94 * v["whole"] / 767331.96
    less_all_h1 = 33.52 * v["less_all"] / 307570.4          # the 2025 curve's hour 1
    assert S.case_curve_gw(route, 2050, "whole", 2012, reading=RB)[0] == pytest.approx(whole_h1, rel=1e-12)
    assert S.case_curve_gw(route, 2050, "less_all", 2012, reading=RB)[0] == pytest.approx(less_all_h1, rel=1e-12)
    for part in ("heat", "road", "rest"):
        w = p[part] / (p["heat"] + p["road"] + p["rest"])
        assert S.case_curve_gw(route, 2050, f"less_{part}", 2012, reading=RB)[0] == pytest.approx(
            (1 - w) * whole_h1 + w * less_all_h1, rel=1e-12), part


@pytest.mark.parametrize("route,year", ROUTES_YEARS)
def test_the_three_parts_add_hour_by_hour_to_the_things(S, route, year):
    whole = S.case_curve_gw(route, year, "whole", 2012, reading=RB)
    less_all = S.case_curve_gw(route, year, "less_all", 2012, reading=RB)
    things = [0.0] * len(whole)
    for part in ("heat", "road", "rest"):
        less = S.case_curve_gw(route, year, f"less_{part}", 2012, reading=RB)
        things = [t + w - x for t, w, x in zip(things, whole, less)]
    assert max(abs(t - (w - la)) for t, w, la in zip(things, whole, less_all)) < 1e-9


def test_the_1987_less_all_curve_is_the_cccs_1987_2025_curve(S):
    from gascf.forward import demand
    v = demand.volume_case_twh("a", 2040, "less_all", reading=RB) * 1e3
    assert S.case_curve_gw("a", 2040, "less_all", 1987, reading=RB)[0] == pytest.approx(32.11 * v / 307359.94, rel=1e-12)


@pytest.mark.parametrize("route", ["a", "b"])
def test_in_2025_every_case_is_close_to_the_whole(S, route):
    """2025's things are small (route a 8.1 TWh of 283.5; case b 3.2 of 278.6), and less_all has the whole's own shape
    in 2025, so each case differs from the whole by at most the things' share of the hour: under 3% (route a) and
    1.2% (case b) in every hour."""
    whole = S.case_curve_gw(route, 2025, "whole", 2012, reading=RB)
    bound = {"a": 0.03, "b": 0.012}[route]
    for case in ("less_heat", "less_road", "less_rest", "less_all"):
        c = S.case_curve_gw(route, 2025, case, 2012, reading=RB)
        assert max(abs(x - w) / w for x, w in zip(c, whole)) < bound, case


def test_a_planted_fault_the_2025_curve_unscaled_is_caught(S, monkeypatch):
    """R7: "the 2025 curve unscaled". less_all left as the CCC's raw 2025 GW stops the run on its sum."""
    real = S.scaled_curve_gw
    monkeypatch.setattr(S, "scaled_curve_gw",
                        lambda wy, y, v: S.ccc_curve_gw(wy, y) if y == 2025 else real(wy, y, v))
    with pytest.raises(ValueError, match="sum"):
        S.case_curve_gw("a", 2040, "less_all", 2012, reading=RB)


# -- the design's 2.8 figure for route a's less_all peak, kept as a check only (C24)

def test_the_2_8_check_peak_for_route_a_2050(S):
    from gascf.forward import demand
    p = demand.parts_volume_twh("a", 2050, reading=RB)
    pk = 131.01 * demand.volume_case_twh("a", 2050, "whole", reading=RB) * 1e3 / 767331.96
    whole_gwh = demand.volume_case_twh("a", 2050, "whole", reading=RB) * 1e3
    fall = (1e3 * p["heat"] * 22.243 / 53878.279 + 1e3 * p["road"] * (1.4 + 7.6) / (57586.5 + 68526)
            + pk * 1e3 * p["rest"] / whole_gwh)
    assert S.check_less_all_peak_design_2_8(2050, reading=RB) == pytest.approx(pk - fall, rel=1e-12)


def test_the_2_8_check_has_its_words(S):
    m = S.QUANTITIES["check.less_all_peak_design_2_8"]
    assert m["unit"] == "GW" and "not used" in m["label"]


# -- the things' starting point `as_written` (ruling C43): C24's curve with w = the part's share of the things'
# energy, each on the volume basis as design 2.8 measures a part (the year's volume less the case without it).

AW = Reading("as_written", "off", "increases_only")


@pytest.mark.parametrize("route,year", [("a", 2030), ("b", 2050)])
def test_as_written_every_cases_curve_sums_to_its_own_volume(S, route, year):
    from gascf.forward import demand
    for case in demand.CASES:
        assert sum(S.case_curve_gw(route, year, case, 2012, reading=AW)) == pytest.approx(
            demand.volume_case_twh(route, year, case, reading=AW) * 1e3, rel=1e-12), case



# -- the route's demand (ruling C45): under `net` the things' volume is smaller than the three parts' (2026: 7.78
# against 14.30 TWh), so road's `w` passes 1 in 2026 (1.17); each case's curve still sums to its volume and no hour
# goes below nothing.

@pytest.mark.parametrize("reading", [Reading("whole_2025", "off", "net"), Reading("whole_2025", "off", "route_at_pathway"),
                                     Reading("as_written", "off", "route_at_pathway")])
def test_under_the_pathway_readings_every_curve_sums_to_its_volume_and_stays_above_nothing(S, reading):
    from gascf.forward import demand
    for case in demand.CASES:
        c = S.case_curve_gw("a", 2026, case, 2012, reading=reading)
        assert sum(c) == pytest.approx(demand.volume_case_twh("a", 2026, case, reading=reading) * 1e3, rel=1e-12)
        assert min(c) > 0, case


def test_a_curve_below_nothing_in_any_hour_stops(S, monkeypatch):
    from gascf.forward import demand
    monkeypatch.setattr(demand, "things_volume_twh", lambda route, year, *, reading: 0.01)
    with pytest.raises(ValueError, match="below nothing"):
        S.case_curve_gw("a", 2030, "less_road", 2012, reading=RB)
