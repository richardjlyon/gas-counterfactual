"""v4-s47 (aios-harness#311; report-series ADR 0296, "a"; the conductor's rulings A1 and B4): way 1, the onshore-only
share wherever the normal system's grid net of power stations' share is used.

The normal grid GO5 with generators' share removed takes the onshore-only share (`gascf.onshore_share`), and the sum
taken off the normal power price (decision 0167, `bills._gen_nz_charge_series`) takes the same grid, so it rises by
exactly GO5's rise; the real system's grid NZ7, the share-included grid (the Subsidy Clock's) and the central
settings do not move.

Expected values typed by hand from the released v4-s43 run file (`out/v4/2026-10-24-s43.json`, whose past years
v4-s46 keeps): `bills[y].gasonly` GO5 `national_gbp_m_nominal` and `fleet[y].gen_nz_charge.tnuos_gbp_m`, £m cash; the
rises are aios-harness#310's hand sums on the cells (its measure, check (a): 2016 £102.683493m, 2023 £269.203058m,
2025 £326.852356m, equal to its scratch runs to the last digit).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from gascf import bills as B
from gascf import grid

ROOT = Path(__file__).resolve().parents[1]
RUN_S43 = ROOT / "out/v4/2026-10-24-s43.json"
GO5_S43 = {2016: 1361.2961964742683, 2023: 1764.975875569951, 2025: 1878.8393989736628}
D_TNUOS_S43 = {2016: 186.95889930824706, 2023: 423.8967574022997, 2025: 551.3931977637703}
RISE = {2016: 102.683493, 2023: 269.203058, 2025: 326.852356}


@pytest.fixture(scope="module")
def s43():
    return json.loads(RUN_S43.read_text())


def _gnc(go5, s=B.CENTRAL):
    nz6, nz7, go4 = B.balancing.nz6(B.YEARS, s.bsuos_gen), grid.nz7(B.YEARS, s.tnuos_gen), B.go4_line(s)
    return B._gen_nz_charge_series(s, nz6, nz7, go4, go5, B.v_monthly())


@pytest.fixture(scope="module")
def go5():
    return grid.go5(B.PRICE_BASE, B.YEARS, B.CENTRAL.go5_index, B.CENTRAL.tnuos_gen)


@pytest.fixture(scope="module")
def go5_whole_share(go5):
    """The grid as v4-s46 built it: the whole share off the normal grid too (a planted way)."""
    mp = pytest.MonkeyPatch()
    mp.setattr(grid, "tnuos_gen_share_normal_cy", grid.tnuos_gen_share_cy)
    try:
        return grid.go5(B.PRICE_BASE, B.YEARS, B.CENTRAL.go5_index, B.CENTRAL.tnuos_gen)
    finally:
        mp.undo()


def test_the_normal_grid_rises_by_the_hand_sums(go5):
    for y, rise in RISE.items():
        assert go5[y]["gbp_m"] - GO5_S43[y] == pytest.approx(rise, abs=5e-7), y


def test_the_planted_whole_share_grid_is_v4_s43s(go5_whole_share, s43):
    for y in B.YEARS:
        old = [ln for ln in s43["bills"][str(y)]["gasonly"] if ln["id"] == "GO5"][0]["national_gbp_m_nominal"]
        assert go5_whole_share[y]["gbp_m"] == pytest.approx(old, rel=1e-12), y


def test_the_normal_grid_takes_the_onshore_only_share_and_moves_from_2010_only(go5, go5_whole_share):
    from gascf import onshore_share
    s = onshore_share.share_cy()
    for y in B.YEARS:
        assert go5[y]["gen_share"] == s[y]
        if y < 2010:
            assert go5[y]["gbp_m"] == go5_whole_share[y]["gbp_m"], y
        else:
            assert go5[y]["gbp_m"] > go5_whole_share[y]["gbp_m"], y


@pytest.fixture(scope="module")
def gnc(go5):
    # v4-s48 M1-05 central is gen_nz_charge="bsuos_only" (tnuos_gbp_m == 0); pass "fossil_price" to test
    # the v4-s47 TNUoS pass-through parity, and check central bsuos_only separately below.
    return _gnc(go5, B.replace(B.CENTRAL, gen_nz_charge="fossil_price"))


def test_the_sum_off_the_normal_power_price_rises_by_exactly_the_grids_rise(gnc, go5, s43):
    for y, rise in RISE.items():
        assert gnc[y]["tnuos_gbp_m"] - D_TNUOS_S43[y] == pytest.approx(rise, abs=5e-7), y
    for y in B.YEARS:      # every year: D's grid part rises by GO5's rise (GO5 whole has no share in it)
        old_d = s43["fleet"][str(y)]["gen_nz_charge"]["tnuos_gbp_m"]
        old_go5 = [ln for ln in s43["bills"][str(y)]["gasonly"] if ln["id"] == "GO5"][0]["national_gbp_m_nominal"]
        assert gnc[y]["tnuos_gbp_m"] - old_d == pytest.approx(go5[y]["gbp_m"] - old_go5, abs=1e-6), y


def test_a_planted_grid_line_only_way_is_refused(go5_whole_share, go5, s43):
    """The old grid in the sum off the power price (the grid line alone moving): D does not rise with GO5."""
    planted = _gnc(go5_whole_share)
    bad = [y for y in RISE if abs((planted[y]["tnuos_gbp_m"] - D_TNUOS_S43[y]) - RISE[y]) > 5e-7]
    assert bad == sorted(RISE)


def test_the_real_systems_grid_does_not_move(s43):
    nz7 = grid.nz7(B.YEARS, B.CENTRAL.tnuos_gen)
    for y in B.YEARS:
        old = [ln for ln in s43["bills"][str(y)]["netzero"] if ln["id"] == "NZ7"][0]["national_gbp_m_nominal"]
        assert nz7[y]["gbp_m"] == pytest.approx(old, rel=1e-12), y
        assert nz7[y]["gen_share"] == grid.tnuos_gen_share_cy()[y]


def test_the_share_included_grid_is_the_clock_exports():
    c = json.loads((ROOT / "out/clock/v4-s46.json").read_text())["grid"]["years"]
    inc = grid.go5(B.PRICE_BASE, B.YEARS, "rpi", "included")
    for y in B.YEARS:
        assert inc[y]["gbp_m"] == pytest.approx(c[str(y)]["central_gbp"] / 1e6, rel=1e-9), y


def test_one_new_central_setting_the_share_off_the_normal_grid():
    """v4-s47 added `go5_stations_share="onshore_only"`; v4-s48 preserves it alongside its Phase 1A settings."""
    meta = json.loads((ROOT / "out/v4/2026-11-29-s46.json").read_text())["meta"]["central_settings"]
    assert all(k in vars(B.CENTRAL) for k in meta if k != "bal_choice")
    assert B.CENTRAL.go5_stations_share == "onshore_only"
    assert B.Settings().go5_stations_share == "onshore_only"
    assert grid.STATIONS_SHARE_OPTIONS == ("onshore_only", "whole")
    doc = " ".join(B.Settings.__doc__.split())
    assert ("go5_stations_share: the share of power stations taken off the normal grid GO5 when tnuos_gen is "
            "'removed': 'onshore_only' (central, from v4-s47;") in doc
    assert "'whole' (to v4-s46: the share of the whole charge, as the real grid NZ7)" in doc


def test_the_earlier_value_rebuilds_v4_s43s_grid_and_sum_to_the_last_digit():
    """The setting's earlier value, 'whole' (with gen_nz_charge='fossil_price'), gives the released v4-s43 run
    file's GO5 and the sum taken off the normal power price (its grid part) exactly."""
    s = B.replace(B.CENTRAL, go5_stations_share="whole", gen_nz_charge="fossil_price")
    g = grid.go5(B.PRICE_BASE, B.YEARS, s.go5_index, s.tnuos_gen, s.go5_stations_share)
    d = _gnc(g, s)
    for y in GO5_S43:
        assert g[y]["gbp_m"] == GO5_S43[y], y
        assert d[y]["tnuos_gbp_m"] == D_TNUOS_S43[y], y
        assert g[y]["gen_share"] == grid.tnuos_gen_share_cy()[y], y


# the second v4-s47 export (out/v4/2026-11-29-s47.json, 29 Nov 2026), its GO5 and the grid part of the sum, £m cash
GO5_S47 = {2016: 1463.9796893778005, 2023: 2034.1789334505654, 2025: 2205.691754962925}
D_TNUOS_S47 = {2016: 289.6423922117792, 2023: 693.099815282914, 2025: 878.2455537530327}


def test_the_central_value_gives_the_candidates_grid_and_sum_to_the_last_digit(go5, gnc):
    for y in GO5_S47:
        assert go5[y]["gbp_m"] == GO5_S47[y], y
        assert gnc[y]["tnuos_gbp_m"] == D_TNUOS_S47[y], y


def test_the_build_reads_the_setting():
    """`bills._build` hands `grid.go5` the setting itself (light: the build stops at the grid)."""
    seen = []

    def stop(*a, **k):
        seen.append((a, k))
        raise _Stop
    mp = pytest.MonkeyPatch()
    mp.setattr(grid, "go5", stop)
    try:
        for v in grid.STATIONS_SHARE_OPTIONS:
            with pytest.raises(_Stop):
                B._build.__wrapped__(B.replace(B.CENTRAL, go5_stations_share=v))
    finally:
        mp.undo()
    assert [a[4] for a, k in seen] == list(grid.STATIONS_SHARE_OPTIONS)
    with pytest.raises(ValueError):
        grid.go5(B.PRICE_BASE, B.YEARS, "rpi", "removed", "offshore")


def test_the_setting_is_no_row_of_any_table():
    """A corrected mistake, not a contested choice: no sensitivity, one-at-a-time, method, held or check row sets it
    off its central value."""
    rows = {**B.switch_settings(), **B.METHOD_SWITCHES, **B.HELD_SWITCHES, **B.V11_COAL_ROWS}
    assert rows
    for name, settings in rows.items():
        for s in settings:
            assert s.go5_stations_share == "onshore_only", name


def test_the_central_build_records_the_four_estimated_years():
    from gascf import fallbacks as fb
    with fb.isolated():
        B.record_netzero_fallbacks(B.CENTRAL)
        assert {r["year"] for r in fb.recorded() if r["name"] == "tnuos-onshore-share-offshore-local-75pct"} \
            == {2010, 2011, 2018, 2020}
    with fb.isolated():
        B.record_netzero_fallbacks(B.replace(B.CENTRAL, tnuos_gen="included"))
        assert not [r for r in fb.recorded() if r["name"] == "tnuos-onshore-share-offshore-local-75pct"]
    with fb.isolated():        # the earlier value of the share off the normal grid uses no estimated year
        B.record_netzero_fallbacks(B.replace(B.CENTRAL, go5_stations_share="whole"))
        assert not [r for r in fb.recorded() if r["name"] == "tnuos-onshore-share-offshore-local-75pct"]


class _Stop(Exception):
    pass


def test_the_past_bills_hand_the_sum_off_the_power_price_the_normal_grid_they_print(monkeypatch):
    """S4 of the separate check, at the bills' own seam: `bills._build` hands the sum taken off the normal power price
    (`_gen_nz_charge_series`) the very GO5 it prints (the one `grid.go5` gives for the central settings), whose rise
    over v4-s43 is the hand sums. Light: the build stops at that call. A planted "grid line only" in `_build` (the
    whole-share grid handed to the sum) fails here."""
    made, seen = [], {}
    real_go5 = grid.go5

    def go5_recorded(*a, **k):
        out = real_go5(*a, **k)
        made.append((a, k, out))
        return out

    def capture(s, nz6, nz7, go4, go5, V):
        seen["go5"] = go5
        raise _Stop
    monkeypatch.setattr(grid, "go5", go5_recorded)
    monkeypatch.setattr(B, "_gen_nz_charge_series", capture)
    with pytest.raises(_Stop):
        B._build.__wrapped__(B.CENTRAL)
    share = lambda a, k: a[3] if len(a) > 3 else k.get("gen_share", "removed")      # noqa: E731
    printed = [out for a, k, out in made if share(a, k) == B.CENTRAL.tnuos_gen]
    assert len(printed) == 1 and seen["go5"] is printed[0]
    for y, rise in RISE.items():
        assert seen["go5"][y]["gbp_m"] - GO5_S43[y] == pytest.approx(rise, abs=5e-7), y
