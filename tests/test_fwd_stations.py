"""The stations the country has at the end of 2025 (forward-spec.md P1, P7, R2; rulings C2, C8).

Seam: `gascf.forward.stations`. Expected values are typed from the printed cells: v4-s43's run file
`fleet["2025"].existing_gw` (coal 8.401, ccgt 29.946, other_gas 2.5574000000000017, oil 0.99468; items-1-16.md item
14), DUKES 2026 Table 5.11 (`data/raw/DUKES_5.11.xlsx`, sheet "5.11 Full list"; item 5 and `stations.tsv`), the
closure register's kept-open coal (item 15), EGC 2025 Annex A "Operating lifetime" (25 years, every gas column) and
PB 2012's "Plant Operating Period" medium (35 years, `reference/cost_editions.yaml`)."""
from __future__ import annotations

import math

import pytest


@pytest.fixture(scope="module")
def S():
    from gascf.forward import stations
    return stations


@pytest.fixture(scope="module")
def fleet(S):
    return S.fleet_2025()


def by_name(fleet, name, unit=None):
    hits = [s for s in fleet if s.name == name and (unit is None or s.unit == unit)]
    assert len(hits) == 1, (name, unit, len(hits))
    return hits[0]


def test_the_blocks_are_v4_s43s_2025_existing_plant(S):
    b = S.blocks_2025_mw()
    want = {"coal": 8.401, "ccgt": 29.946, "other_gas": 2.5574000000000017, "oil": 0.99468}     # GW, as printed
    assert set(b) == set(want)
    for k in want:
        assert b[k] == pytest.approx(want[k] * 1e3, rel=1e-15), k


def test_each_block_is_its_stations_and_the_list_adds_to_the_block_exactly(S, fleet):
    """R2: the station list adds to each block. Counts and DUKES sums from item 5: 32 CCGTs (29,747 MW), 16 other gas
    stations without VPI Immingham B (1,925 MW), 14 oil (729.2 MW), the register's 8 kept coal entries (8,401 MW)."""
    want_n = {"ccgt": 32, "other_gas": 16, "oil": 14, "coal": 8}
    want_dukes = {"ccgt": 29747.0, "other_gas": 1925.0, "oil": 729.2, "coal": 8401.0}
    blocks = {"coal": 8401.0, "ccgt": 29946.0, "other_gas": 2557.4000000000017, "oil": 994.68}   # the GW x 1,000
    for k in want_n:
        st = [s for s in fleet if s.block == k]
        assert len(st) == want_n[k], k
        assert math.fsum(s.mw_source for s in st) == pytest.approx(want_dukes[k], abs=1e-9), k
        assert math.fsum(s.mw for s in st) == pytest.approx(blocks[k], abs=1e-9), k


def test_the_scaling_factors_are_check_quantities(S):
    """C8: CCGT 1.007, other gas 1.329, oil 1.364, coal 1.000 (block over list)."""
    f = S.scale_factors()
    assert f["ccgt"] == pytest.approx(29946 / 29747, rel=1e-12)
    assert f["other_gas"] == pytest.approx(2557.4 / 1925, rel=1e-12)
    assert f["oil"] == pytest.approx(994.68 / 729.2, rel=1e-12)
    assert f["coal"] == pytest.approx(1.0, rel=1e-12)


def test_a_station_opened_in_2026_and_northern_irelands_are_left_out(S, fleet):
    names = {s.name for s in fleet}
    assert "VPI Immingham B" not in names
    assert "EP Ballylumford CCGT" not in names and "EPNI" not in names


def test_each_station_is_scaled_in_proportion(fleet):
    s = by_name(fleet, "Keadby")                          # 732 MW, "1996" (stations.tsv)
    assert s.mw_source == 732
    assert s.mw == pytest.approx(732 * 29946 / 29747, rel=1e-12)
    assert s.commissioned == 1996


def test_commissioning_years_from_dukes_2026_for_the_stations_open_in_2026(fleet):
    assert by_name(fleet, "Peterhead").commissioned == 1980
    assert by_name(fleet, "Wilton International").commissioned == 1952
    assert by_name(fleet, "Bowmore").commissioned == 1946
    assert by_name(fleet, "Wilton International").block == "other_gas"
    assert by_name(fleet, "Bowmore").block == "oil"


def test_kept_coal_takes_the_registers_capacity_and_the_last_edition_listing_it(fleet):
    """stations.tsv: Ratcliffe (Steam) DUKES 2024 row 1259 "1967"; West Burton DUKES 2022 row 276 "1969"; Drax units
    5-6 DUKES 2022 row 742 "1974"; Drax unit 4 DUKES 2018 row 30 1974; Drax units 1-3 DUKES 2015 row 93 1974;
    Lynemouth DUKES 2015 row 270 1972."""
    r = by_name(fleet, "Ratcliffe-on-Soar", "all")
    assert (r.mw, r.commissioned, r.block) == (2021.0, 1967, "coal")
    assert by_name(fleet, "West Burton A", "all").commissioned == 1969
    assert by_name(fleet, "Lynemouth", "all").commissioned == 1972
    for u in ("unit 1 (first biomass conversion)", "unit 4 (fourth biomass conversion)",
              "units 5-6 (last coal units)"):
        assert by_name(fleet, "Drax", u).commissioned == 1974
    assert by_name(fleet, "Drax", "units 5-6 (last coal units)").mw == 1320.0


def test_kept_coal_carries_its_filters_and_its_2025_permit_hours(fleet):
    """Register `abatement_needed`; `reference/ied_hours_caps.json` "permits" reading, 1,500 hours (2025's rule)."""
    assert by_name(fleet, "West Burton A", "all").filters == "FGD+SCR"
    assert by_name(fleet, "Drax", "unit 1 (first biomass conversion)").filters == "SCR"
    assert by_name(fleet, "West Burton A", "all").cap_hours == 1500.0
    assert by_name(fleet, "Drax", "units 5-6 (last coal units)").cap_hours == 1500.0
    assert by_name(fleet, "Ratcliffe-on-Soar", "all").cap_hours is None
    assert by_name(fleet, "Keadby").filters is None


def test_lives_by_kind(S, fleet):
    """P7: CCGT and other gas 25 (EGC 2025 "Operating lifetime"), coal 35 (PB 2012 medium), oil OCGT's 25."""
    assert S.life_years() == {"ccgt": 25, "other_gas": 25, "oil": 25, "coal": 35}
    assert by_name(fleet, "Keadby").life_end == 1996 + 25
    assert by_name(fleet, "Ratcliffe-on-Soar", "all").life_end == 1967 + 35


def test_r2s_printed_check_the_real_2025_fleet_by_kind_with_wind_and_solar(S):
    """Sums of the Great Britain rows of the full list by Technology and Type (VPI Immingham B left out), as the
    workbook prints them: nuclear AGR 1,185 + 1,060 + 1,240 + 1,200 = 4,685; PWR 1,198; pumped hydro 1,800 + 360 + 440
    + 300 = 2,900; CCGT 29,747; and wind and solar are there."""
    r = S.real_2025_fleet_by_kind()
    assert r[("Nuclear", "AGR")] == pytest.approx(4685, abs=1e-9)
    assert r[("Nuclear", "PWR")] == pytest.approx(1198, abs=1e-9)
    assert r[("Pumped Hydro", "Pumped hydro")] == pytest.approx(2900, abs=1e-9)
    assert r[("Fossil Fuel", "CCGT")] == pytest.approx(29747, abs=1e-9)
    assert r[("Wind", "Offshore")] > 0 and r[("Wind", "Onshore")] > 0 and r[("Solar", "PV")] > 0
