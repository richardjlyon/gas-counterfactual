"""v4-s47 (aios-harness#311; report-series ADR 0296): power stations' share of the high-voltage grid charge on the
onshore network alone, by charging year 2010/11 to 2025/26, the share taken off the normal system's grid.

Seam: `gascf.onshore_share`' public functions. Every expected value is typed by hand from the saved files (£m
nominal; G the generators' part, T the total the whole share is of, O offshore local tariffs' revenue, Off the
offshore row of the total), never from the module:

| FY | G | T | O | Off | file and printed words |
|---|---|---|---|---|---|
| 2010/11 | 27% x T | 1,562 | 75% x Off | 15 | 50676 "Revenues for Offshore TOs 15 100 100", "Total TNUoS revenue 1562 1723 1948" |
| 2011/12 | 27% x T | 1,723 | 75% x Off | 100 | 50676, the same rows |
| 2012/13 | 27% x T | 1,948 | 78 | 100 | 50676 "which has fallen to £78m (compared to an OFTO revenue of £100m)" |
| 2013/14 | 27% x T | 2,153 | 131 | 55 + 110 | 50671 "TNUoS Charges 1,949 2,153", "Existing Offshore TOs 31 55", "New Offshore TOs 69 110", "Revenue from offshore local tariffs E 78 131" |
| 2014/15 | 669 | 2,477 | 160.0 | 218.4 | 50181 "G.R (£m) ... 669", "R (£m) Total TNUoS revenue 2,477", "O (£m) ... 160.0", "Offshore 218.4 ..." |
| 2015/16 | 611.7 | 2,636.7 | 186.6 | 248.4 | 50211 "MAR Total Revenue (£m) 2,636.7 2,708.7", "G.R ... 611.7 453.4", "O ... 186.6 200.6", "Offshore 248.4 ... 260.8" |
| 2016/17 | 453.4 | 2,708.7 | 200.6 | 260.8 | 50211, the same rows |
| 2017/18 | 14.8% x T | 2,631.5 | 208.5 | 270.2 | 50276 "G Proportion ... 14.8%", "Total to Collect from TNUoS ... 2,631.5", "O ... 208.5", "Offshore ... 270.2" |
| 2018/19 | 430.1 | 2,670 | 75% x Off | 317.9690733297505 | 114041 "£2,670m ... generation tariffs totalling £430.1m"; 2022-23 Tables T29 "Offshore Transmission Pass-Through (B7)", 2018/19 |
| 2019/20 | 403.5 | 2,837.4 | 289.0 | 390.6 | 137351 "G.MAR ... 403.5 403.5", "MAR Total Revenue (£m) 2,839.6 2,837.4", "O ... 289.0 289.0", "Offshore 388.4 390.6" |
| 2020/21 | 374.9 | 2,843.0 | 75% x Off | 431.5 | 163311 "Total Revenue (£m) 2,885.8 2,843.0", "Revenue recovered from generation (£m) 374.9 374.9", "Offshore (offset by IFA contribution) 433.9 431.5" |
| 2021/22 | 23.3% x T | 3,318.5 | 422.6 | 534.2 | 186176 "MAR Total Revenue (£m) ... 3,318.5", "G % ... 23.3%", "O ... 422.6", "Offshore Transmission Revenue (OFTOt) and [TICFt] ... 534.2" |
| 2022/23 | 841.954790054514 | 3,594.252621120687 | 455.2493336055791 | 594.5124612747035 | 2022-23 Tables T16!G12, T15!E17, T16!G20, T15!E14 |
| 2023/24 | 943.8396696624116 | 4,416.417554338838 | 599.1321529000435 | 584.7736523238384 | 2023-24 Tables T17!G12, T16!E17, T17!G20, T16!E14 |
| 2024/25 | 1,057.9547191779582 | 4,188.501107170469 | 693.8488199252938 | 880.0401036550279 | 2024-25 Tables (tests/test_fwd_stations_share.py) |
| 2025/26 | 1,129.3452566569988 | 5,086.969295179413 | 755.7356918678718 | 973.8448676870831 | 2025-26 Tables (the same) |

The rule for the four charging years that print no offshore local tariffs: doc 50211 line 612, "Typically 75% of
offshore revenues are recovered from offshore local tariffs." Share = (G - O) / (T - Off).
"""
from __future__ import annotations

import pytest

from gascf import onshore_share as O

CELLS = {   # FY: (G, T, O, Off), the printed cells; G = share x T where the whole share is fixed or printed as a %
    2010: (0.27 * 1562, 1562.0, 0.75 * 15, 15.0),
    2011: (0.27 * 1723, 1723.0, 0.75 * 100, 100.0),
    2012: (0.27 * 1948, 1948.0, 78.0, 100.0),
    2013: (0.27 * 2153, 2153.0, 131.0, 165.0),
    2014: (669.0, 2477.0, 160.0, 218.4),
    2015: (611.7, 2636.7, 186.6, 248.4),
    2016: (453.4, 2708.7, 200.6, 260.8),
    2017: (0.148 * 2631.5, 2631.5, 208.5, 270.2),
    2018: (430.1, 2670.0, 0.75 * 317.9690733297505, 317.9690733297505),
    2019: (403.5, 2837.4, 289.0, 390.6),
    2020: (374.9, 2843.0, 0.75 * 431.5, 431.5),
    2021: (0.233 * 3318.5, 3318.5, 422.6, 534.2),
    2022: (841.954790054514, 3594.252621120687, 455.2493336055791, 594.5124612747035),
    2023: (943.8396696624116, 4416.417554338838, 599.1321529000435, 584.7736523238384),
    2024: (1057.9547191779582, 4188.501107170469, 693.8488199252938, 880.0401036550279),
    2025: (1129.3452566569988, 5086.969295179413, 755.7356918678718, 973.8448676870831),
}
ESTIMATED = {2010, 2011, 2018, 2020}
# the shares to the digit, as worked by hand in aios-harness#310 (its scratch test, typed from the same cells) and
# printed to two places in its measure (past-years-measure.md: 26.53, 24.04, 24.24, 22.65, 22.54, 17.80, 10.33, 7.66,
# 8.15, 4.68, 2.13, 12.59, 12.89, 9.00, 11.01, 9.08%)
SHARE = {2010: 0.26534583063994827, 2011: 0.2404251386321627, 2013: 0.22651408450704227,
         2016: 0.10327219249152335, 2018: 0.08147137558006795, 2019: 0.04679581494196501,
         2020: 0.021262699564586346, 2021: 0.12592411018927557, 2023: 0.089963348781209,
         2024: 0.11005295176995578, 2025: 0.09083351874596887}
PRINTED_2DP = {2010: 26.53, 2011: 24.04, 2012: 24.24, 2013: 22.65, 2014: 22.54, 2015: 17.80, 2016: 10.33,
               2017: 7.66, 2018: 8.15, 2019: 4.68, 2020: 2.13, 2021: 12.59, 2022: 12.89, 2023: 9.00, 2024: 11.01,
               2025: 9.08}


@pytest.mark.parametrize("fy", sorted(CELLS))
def test_every_cell_is_read_from_its_saved_file(fy):
    g, t, o, off = CELLS[fy]
    c = O.cells()[fy]
    assert c["generators"] == pytest.approx(g, rel=1e-12)
    assert c["total"] == pytest.approx(t, rel=1e-12)
    assert c["offshore_local"] == pytest.approx(o, rel=1e-12)
    assert c["offshore_row"] == pytest.approx(off, rel=1e-12)
    assert c["basis"] == ("estimated" if fy in ESTIMATED else "measured")


def test_the_charging_years_read_are_2010_to_2025():
    assert sorted(O.cells()) == list(range(2010, 2026))
    assert O.estimated_fy() == ESTIMATED


@pytest.mark.parametrize("fy", sorted(CELLS))
def test_each_charging_years_share_by_hand(fy):
    g, t, o, off = CELLS[fy]
    s = O.share_fy()[fy]
    assert s == pytest.approx((g - o) / (t - off), rel=1e-12)
    assert round(s * 100, 2) == PRINTED_2DP[fy]
    if fy in SHARE:
        assert s == pytest.approx(SHARE[fy], rel=1e-12)


def test_to_2009_10_there_is_nothing_offshore_and_the_share_is_the_whole_27_per_cent():
    s = O.share_fy()
    assert all(s[fy] == 0.27 for fy in range(2001, 2010))


def test_the_rule_is_read_from_nesos_sentence():
    r = O.rule()
    assert r["ratio"] == 0.75
    assert r["sentence"] == "Typically 75% of offshore revenues are recovered from offshore local tariffs."
    assert r["file"] == "data/raw/neso_s18b/neso_doc_50211.txt"


def test_a_changed_sentence_is_refused(monkeypatch):
    real = O._text

    def doctored(rel):
        t = real(rel)
        return t.replace("Typically 75% of offshore", "Typically 70% of offshore") if rel.endswith("50211.txt") else t
    O.clear()
    monkeypatch.setattr(O, "_text", doctored)
    with pytest.raises(O.SourceError, match="Typically"):
        O.rule()
    monkeypatch.setattr(O, "_text", lambda rel: real(rel).replace("Typically 75%", "Usually 75%")
                        if rel.endswith("50211.txt") else real(rel))
    O.clear()
    with pytest.raises(O.SourceError, match="printed 0 times"):
        O.rule()
    O.clear()


def test_a_moved_or_doubled_label_in_a_text_document_is_refused(monkeypatch):
    real = O._text
    O.clear()
    monkeypatch.setattr(O, "_text", lambda rel: real(rel) + " Total TNUoS revenue 1 2 3"
                        if rel.endswith("50676.txt") else real(rel))
    with pytest.raises(O.SourceError, match="printed 2 times"):
        O.cells()
    O.clear()
    monkeypatch.setattr(O, "_text", lambda rel: real(rel).replace("Revenue from offshore local tariffs E",
                                                                   "Revenue from offshore tariffs E")
                        if rel.endswith("50671.txt") else real(rel))
    with pytest.raises(O.SourceError, match="printed 0 times"):
        O.cells()
    O.clear()


def test_a_moved_or_doubled_label_in_a_workbook_is_refused(monkeypatch):
    from gascf.forward import stations_share as S
    real = S._sheets_at
    O.clear()

    def doubled(rel):
        sh = dict(real(rel))
        if "2022-23" in rel:
            sh["X"] = [("Revenue from Offshore Local tariffs", 1.0)]
        return sh
    monkeypatch.setattr(S, "_sheets_at", doubled)
    with pytest.raises(S.LabelError, match="printed 2 times"):
        O.cells()
    O.clear()


def test_the_reader_refuses_unless_g_over_t_is_the_models_whole_share(monkeypatch):
    from gascf import grid
    real = grid.tnuos_gen_share_fy()
    bent = {fy: dict(v) for fy, v in real.items()}
    bent[2016]["share"] += 1e-9
    O.clear()
    monkeypatch.setattr(grid, "tnuos_gen_share_fy", lambda: bent)
    with pytest.raises(ValueError, match="FY2016.*whole share"):
        O.cells()
    O.clear()


def test_the_forward_reader_and_this_one_give_the_same_cells_for_2024_and_2025():
    from gascf.forward import stations_share as S
    for fy in (2024, 2025):
        f, c = S.cells(fy), O.cells()[fy]
        for k in ("generators", "total", "offshore_local", "offshore_row"):
            assert c[k] == f[k], (fy, k)
        assert O.share_fy()[fy] == S.shares_fy()[fy]["onshore_only"]


def test_calendar_years_by_a_quarter_and_three_quarters():
    s, f = O.share_cy(), O.share_fy()
    assert sorted(s) == list(range(2002, 2026))
    for y in range(2002, 2026):
        assert s[y] == pytest.approx(0.25 * f[y - 1] + 0.75 * f[y], rel=1e-15)
    # past-years-measure.md's calendar table, printed plus estimated, to two places
    printed = {2009: 27.00, 2010: 26.65, 2011: 24.67, 2012: 24.19, 2013: 23.05, 2014: 22.56, 2015: 18.98,
               2016: 12.20, 2017: 8.33, 2018: 8.03, 2019: 5.55, 2020: 2.76, 2021: 9.98, 2022: 12.82, 2023: 9.97,
               2024: 10.50, 2025: 9.56}
    for y, v in printed.items():
        assert round(s[y] * 100, 2) == v, y
    # calendar 2025 is the forward check's onshore-only share (v4-s46's fwd.check.stations_share_2025.onshore_only)
    assert abs(s[2025] - 0.09563837700196559) <= 1e-12


def test_the_four_estimated_years_are_a_declared_fallback_each_with_the_pounds_used():
    from gascf import fallbacks as fb
    with fb.isolated():
        O.record_fallbacks()
        got = {r["year"]: r for r in fb.recorded() if r["name"] == O.FALLBACK}
    assert set(got) == ESTIMATED
    for fy in ESTIMATED:
        assert got[fy]["size"] == pytest.approx(CELLS[fy][2], rel=1e-12)
        assert got[fy]["unit"] == "£m nominal (FY)"
    assert "Typically 75% of offshore revenues are recovered from offshore local tariffs" in fb.DECLARED[O.FALLBACK]


def test_every_file_is_read_through_its_fingerprint():
    from gascf.forward.sources import pinned_sha256
    files = O.source_files()
    assert len(files) == 11
    for rel in files:
        assert pinned_sha256(rel)


# ---------------------------------------------------------------------- the fixes after the separate check (#311)
# Typed from the saved files: doc 186176 (Final TNUoS 2021/22), Table 28 "Offshore Transmission Pass-Through (B7)
# 218.4 248.4 260.8 265.5 317.9 390.6 443.8 549.0" under "Regulatory Year 2014/15 ... 2021/22"; the 2022-23 Tables
# T29 and the 2023-24 Tables T32, the same row (2018/19 317.9690733297505, 2020/21 386.99275885569375, 2022/23
# 594.2670214193021, 2023/24 765.5646523238387); the 2024-25 Tables T32 (2024/25 879.806393655028) and the 2025-26
# Tables T33 "Offshore Transmission Pass-Through" (2025/26 1010.9118554984863).

def test_2020_21s_two_later_records_give_the_share_both_ways():
    """(374.9 - 0.75 x 443.8) / (2,843.0 - 443.8) = 1.75% and (374.9 - 0.75 x 386.99...) / (2,843.0 - 386.99...) =
    3.45%, either side of the 2.13% used."""
    O.clear()
    w = O.weak_points()
    hi, lo = w["later_offshore_history_2020"], w["later_offshore_history_low_2020"]
    assert lo["cell_gbp_m"] == 443.8 and lo["fy"] == 2020
    assert lo["share"] == pytest.approx((374.9 - 0.75 * 443.8) / (2843.0 - 443.8), rel=1e-12)
    assert round(lo["share"] * 100, 2) == 1.75 and round(hi["share"] * 100, 2) == 3.45
    assert lo["share"] < lo["used"] < hi["share"] and round(lo["used"] * 100, 2) == 2.13


def test_2018_19s_offshore_figure_is_printed_within_0_1_m_in_each_later_table():
    """The 2021/22 document prints 317.9 (one place), the 2022-23 and 2023-24 workbooks 317.9690733297505: no two
    differ by £0.1m (the checker's "printed the same" is so only to within £0.07m)."""
    O.clear()
    r = O.weak_points()["offshore_2018_records"]
    assert r == pytest.approx([317.9, 317.9690733297505, 317.9690733297505], abs=1e-12)
    assert max(r) - min(r) < 0.1 and O.RECORDS_2018_WITHIN == 0.1


def test_a_later_table_printing_2018_19_otherwise_is_refused(monkeypatch):
    real = O._text
    monkeypatch.setattr(O, "_text", lambda rel: real(rel).replace("265.5 317.9 390.6", "265.5 352.4 390.6")
                        if rel.endswith("186176.txt") else real(rel))
    O.clear()
    with pytest.raises(O.SourceError, match="2018/19"):
        O.weak_points()
    O.clear()


OWNERS = {2014: 218.4, 2015: 248.4, 2016: 260.8, 2017: 265.5, 2019: 390.6, 2021: 549.0, 2022: 594.2670214193021,
          2023: 765.5646523238387, 2024: 879.806393655028, 2025: 1010.9118554984863}


def test_the_offshore_row_less_the_offshore_owners_revenue_in_each_year_that_prints_both():
    """The interconnectors' term the offshore row carries, from 2014/15 (the first year a saved table prints the
    owners' revenue): 2023/24 -180.8, 2025/26 -37.1, 2021/22 -14.8, the rest under 5."""
    O.clear()
    g = O.owners_gap()
    assert set(g) == set(OWNERS)
    for fy, b7 in OWNERS.items():
        assert g[fy] == pytest.approx(CELLS[fy][3] - b7, abs=1e-9), fy
    assert round(g[2023], 1) == -180.8 and round(g[2025], 1) == -37.1 and round(g[2021], 1) == -14.8
    assert max(abs(v) for fy, v in g.items() if fy not in (2021, 2023, 2025)) < 5
