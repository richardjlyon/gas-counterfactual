"""Power stations' share of the high-voltage grid charge, the whole charge's and onshore only's (aios-harness#310).

Seam: `gascf.forward.stations_share`' public functions. Expected values are typed by hand from the saved NESO tariff
tables, January Final column (`data/raw/neso/tnuos/Final_TNUoS_Tariffs_<year>_Tables.xlsx`):

| charging year | quantity | cell | label as printed | £m |
|---|---|---|---|---|
| 2024/25 | generators' part | T17!G12 | "Revenue recovered from generation (£m)" (code G.R) | 1,057.9547191779582 |
| 2024/25 | total | T16!E17 | "Total to Collect from TNUoS" | 4,188.501107170469 |
| 2024/25 | offshore local | T17!G20 | "Revenue from Offshore Local tariffs" | 693.8488199252938 |
| 2024/25 | offshore row | T16!E14 | "Offshore (plus interconnector contribution / allowance)" | 880.0401036550279 |
| 2024/25 | onshore local circuit | T17!G18 | "Revenue from Onshore Local Circuit tariffs" | 44.16320416953709 |
| 2024/25 | onshore local substation | T17!G19 | "Revenue from Onshore Local Substation tariffs" | 12.449312039410003 |
| 2024/25 | offshore owners alone | T32!E38 ("2024/25") | "Offshore Transmission Pass-Through (B7)" | 879.806393655028 |
| 2025/26 | generators' part | T18!G12 | as above | 1,129.3452566569988 |
| 2025/26 | total | T17!E17 | as above | 5,086.969295179413 |
| 2025/26 | offshore local | T18!G20 | as above | 755.7356918678718 |
| 2025/26 | offshore row | T17!E14 | as above | 973.8448676870831 |
| 2025/26 | onshore local circuit | T18!G18 | as above | 47.51217142866103 |
| 2025/26 | onshore local substation | T18!G19 | as above | 12.943497504329994 |
| 2025/26 | offshore owners alone | T33!F39 ("2025/26") | "Offshore Transmission Pass-Through" | 1,010.9118554984863 |

By hand: whole share 2024/25 1,057.9547 / 4,188.5011 = 0.252586, 2025/26 0.222007, calendar 2025 (a quarter and
three quarters) 0.229652; onshore only (G.R less offshore local) / (total less the offshore row) 0.110053 and
0.090834, calendar 2025 0.095638; the other reading, offshore owners alone out of the total, 0.110045 and 0.091660,
calendar 0.096256; the bound (onshore local circuit and substation alone over the onshore total) 0.017111 and
0.014698, calendar 0.015302. The same pounds as today's generators pay less the offshore local tariffs, calendar
2025: 0.25 x 364.1059 + 0.75 x 373.6096 = 371.2336 £m cash, over the v4-s43 Clock export's share-included 2025 grid
(2,438,948,866.11 £) = 0.152211.
"""
from __future__ import annotations

import pytest

from gascf.forward import stations_share as S

CELLS = {
    2024: {"generators": 1057.9547191779582, "total": 4188.501107170469, "offshore_local": 693.8488199252938,
           "offshore_row": 880.0401036550279, "onshore_local_circuit": 44.16320416953709,
           "onshore_local_substation": 12.449312039410003, "offshore_owners": 879.806393655028},
    2025: {"generators": 1129.3452566569988, "total": 5086.969295179413, "offshore_local": 755.7356918678718,
           "offshore_row": 973.8448676870831, "onshore_local_circuit": 47.51217142866103,
           "onshore_local_substation": 12.943497504329994, "offshore_owners": 1010.9118554984863},
}


@pytest.mark.parametrize("fy", [2024, 2025])
def test_the_cells_are_read_by_their_printed_labels_january_final(fy):
    got = S.cells(fy)
    assert set(got) == set(CELLS[fy])
    for k, v in CELLS[fy].items():
        assert got[k] == pytest.approx(v, rel=1e-15), (fy, k)


def _sheets(**rows):
    hdr = (None, "Code", "Revenue", "Initial Forecast", "January Final")
    body = [(None, None, lab, 1.0, v) for lab, v in rows.items()]
    return {"T1": [hdr, *body], "T2": [(None, "2024/25"), ("Offshore Transmission Pass-Through (B7)", 5.0)]}


GOOD = {lab: 2.0 for lab in S.LABELS.values()}


def test_a_label_printed_twice_or_moved_away_is_refused(monkeypatch):
    S.cells.cache_clear()
    monkeypatch.setattr(S, "_grid", lambda fy: _sheets(**GOOD))
    assert S.cells(2024)["total"] == 2.0 and S.cells(2024)["offshore_owners"] == 5.0
    S.cells.cache_clear()
    twice = _sheets(**GOOD)
    twice["T3"] = [(None, None, "Total to Collect from TNUoS", 3.0, 3.0)]
    monkeypatch.setattr(S, "_grid", lambda fy: twice)
    with pytest.raises(S.LabelError, match="printed 2 times"):
        S.cells(2024)
    S.cells.cache_clear()
    moved = {k: v for k, v in GOOD.items() if k != "Revenue from Offshore Local tariffs"}
    moved["Revenue from offshore local tariffs"] = 2.0
    monkeypatch.setattr(S, "_grid", lambda fy: _sheets(**moved))
    with pytest.raises(S.LabelError, match="Offshore Local tariffs.*printed 0 times"):
        S.cells(2024)
    S.cells.cache_clear()
    no_final = _sheets(**GOOD)
    no_final["T1"][0] = (None, "Code", "Revenue", "Initial Forecast", "November Draft")
    monkeypatch.setattr(S, "_grid", lambda fy: no_final)
    with pytest.raises(S.LabelError, match="January Final"):
        S.cells(2024)
    S.cells.cache_clear()


def test_each_charging_years_shares_by_hand():
    f = S.shares_fy()
    assert set(f) == {2024, 2025}
    want = {2024: {"whole": 0.2525855173744138, "onshore_only": 0.11005295176995578,
                   "owners_only": 0.11004517816810212, "onshore_local_only": 0.01711143524097544},
            2025: {"whole": 0.22200748444210291, "onshore_only": 0.09083351874596887,
                   "owners_only": 0.09165954364430476, "onshore_local_only": 0.014698234881712378}}
    for fy, w in want.items():
        assert f[fy] == pytest.approx(w, rel=1e-12), fy
    assert round(f[2024]["onshore_only"], 6) == 0.110053 and round(f[2025]["onshore_only"], 6) == 0.090834


def test_calendar_2025_by_a_quarter_and_three_quarters():
    s = S.shares_2025()
    assert round(s["whole"], 6) == 0.229652
    assert round(s["onshore_only"], 6) == 0.095638
    assert round(s["owners_only"], 6) == 0.096256
    assert round(s["onshore_local_only"], 6) == 0.015302
    assert s["onshore_only"] == pytest.approx(0.25 * 0.11005295176995578 + 0.75 * 0.09083351874596887, rel=1e-12)


def test_the_whole_share_is_report_no_1s_own_and_the_released_lines_agree():
    """The whole share read here is `grid.tnuos_gen_share_cy`'s for 2025 to 1e-12; and the released run file's GO5
    2025 (1,878.8393989736628 £m) over the v4-s43 Clock export's share-included 2025 (2,438,948,866.11 £) is
    1 - 0.229652 = 0.770348 to 1e-9."""
    from gascf import grid
    s = S.shares_2025()
    assert abs(s["whole"] - grid.tnuos_gen_share_cy(range(2025, 2026))[2025]) <= 1e-12
    assert 1878.8393989736628 / 2438.94886611 == pytest.approx(1 - s["whole"], rel=1e-9)
    assert S.clock_grid_2025_gbp_m() == pytest.approx(2438.94886611, rel=1e-15)


def test_the_read_stops_if_the_released_lines_do_not_agree(monkeypatch):
    S.shares_2025.cache_clear()
    monkeypatch.setattr(S, "clock_grid_2025_gbp_m", lambda: 2438.94886611 * (1 + 1e-6))
    with pytest.raises(ValueError, match="Clock export"):
        S.shares_2025()
    S.shares_2025.cache_clear()


def test_the_same_pounds_reading_by_hand():
    """F3: today's generators' pounds less the offshore local tariffs, calendar 2025, cash: 0.25 x (1,057.9547 -
    693.8488) + 0.75 x (1,129.3453 - 755.7357) = 371.2336 £m, 0.152211 of the Clock export's 2,438.9489 £m."""
    p = S.same_pounds_2025()
    assert p["gbp_m_nominal"] == pytest.approx(0.25 * (1057.9547191779582 - 693.8488199252938)
                                               + 0.75 * (1129.3452566569988 - 755.7356918678718), rel=1e-12)
    assert round(p["gbp_m_nominal"], 2) == 371.23
    assert round(p["share"], 6) == 0.152211


def test_the_run_records_each_files_fingerprint():
    """The two workbooks and the Clock export are among the files whose sha256 the block's meta records."""
    from gascf.forward import block
    f = block.source_files()
    for rel in (*S.WORKBOOKS.values(), "out/clock/v4-s43.json"):
        assert rel in f, rel


# -- the check's S2: weak point 2's direction rests on the printed cells, read here by hand (openpyxl, the saved
# tables, the January Final column and Table 2's zones), not through the module. The adjustment is negative for every
# generator: -1.529118 £/kW in every zone in 2024/25 and -1.75304 in 2025/26 (T2 column F), -126.83 and -155.56 £m in
# all (T17!G21, T18!G21). In every Scottish zone (1 to 11) the year-round not-shared tariff alone (at least 5.30 and
# 5.11 £/kW, Lothian and Borders) is above the adjustment and the shared one is positive, so an intermittent plant's
# wider charges there outweigh its part of the adjustment at any load factor; in the south the wider tariffs go below
# nil (West Devon and Cornwall's intermittent example -5.93 and -7.39 £/kW). NESO prints neither by kind of plant.

ADJ = {2024: (-1.529118, -126.82891202920852, "T17"), 2025: (-1.75304, -155.5587166516691, "T18")}


@pytest.mark.parametrize("fy", [2024, 2025])
def test_weak_point_2s_direction_rests_on_the_printed_cells(fy):
    import openpyxl

    from gascf.forward.sources import checked
    wb = openpyxl.load_workbook(checked(S.WORKBOOKS[fy]), read_only=True, data_only=True)
    try:
        t2 = [r for r in wb["T2"].iter_rows(values_only=True) if isinstance(r[0], int)]
        rev = {r[2]: r[6] for r in wb[ADJ[fy][2]].iter_rows(values_only=True) if isinstance(r[2], str)}
    finally:
        wb.close()
    tariff, total, _ = ADJ[fy]
    assert len(t2) == 27 and {r[5] for r in t2} == {tariff}                     # the same adjustment in every zone
    assert rev["Revenue from the adjustment element"] == pytest.approx(total, rel=1e-12) and total < 0
    scots = [r for r in t2 if r[0] <= 11]
    assert all(r[3] > 0 and r[4] > -tariff for r in scots), [r[1] for r in scots]
    assert min(r[4] for r in scots) == pytest.approx({2024: 5.302762, 2025: 5.112375}[fy], abs=1e-6)
    assert t2[26][1] == "West Devon and Cornwall" and t2[26][8] < 0
