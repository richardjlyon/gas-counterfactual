"""v4-s47 (aios-harness#311; the conductor's ruling B5): the keys of power stations' share of the high-voltage grid
charge, `grid.stations_share.*` and `grid.words.stations_share.*`, written by `tools/figures_keys/stations_share.py`
from the run file's `stations_share` block (`gascf.onshore_share_block`), never worked out again in the writer.

Seams: the block (`onshore_share_block.block`) and the writer's `values(run)`. Expected values typed by hand from the
saved cells (tests/test_onshore_share.py's table) and #310's measure (past-years-measure.md, to two places).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gascf import onshore_share_block as SB  # noqa: E402
from tools import figures as F  # noqa: E402
from tools.figures_keys import stations_share as K  # noqa: E402
CY, FY = range(2002, 2026), range(2009, 2026)
PRINTED_FY = [2012, 2013, 2014, 2015, 2016, 2017, 2019, 2021, 2022, 2023, 2024, 2025]
EST_FY = {2010, 2011, 2018, 2020}
EST_CY = {2010, 2011, 2012, 2018, 2019, 2020, 2021}
RATIO = {2012: 78 / 100, 2013: 131 / 165, 2014: 160.0 / 218.4, 2015: 186.6 / 248.4, 2016: 200.6 / 260.8,
         2017: 208.5 / 270.2, 2019: 289.0 / 390.6, 2021: 422.6 / 534.2,
         2022: 455.2493336055791 / 594.5124612747035, 2023: 599.1321529000435 / 584.7736523238384,
         2024: 693.8488199252938 / 880.0401036550279, 2025: 755.7356918678718 / 973.8448676870831}
ONSHORE_FY_2DP = {2009: 27.00, 2010: 26.53, 2011: 24.04, 2012: 24.24, 2013: 22.65, 2014: 22.54, 2015: 17.80,
                  2016: 10.33, 2017: 7.66, 2018: 8.15, 2019: 4.68, 2020: 2.13, 2021: 12.59, 2022: 12.89, 2023: 9.00,
                  2024: 11.01, 2025: 9.08}
WHOLE_FY_2DP = {2009: 27.00, 2010: 27.00, 2011: 27.00, 2012: 27.00, 2013: 27.00, 2014: 27.01, 2015: 23.20,
                2016: 16.74, 2017: 14.80, 2018: 16.11, 2019: 14.22, 2020: 13.19, 2021: 23.30, 2022: 23.43, 2023: 21.37,
                2024: 25.26, 2025: 22.20}
NORMAL_CY_2DP = {2009: 27.00, 2010: 26.65, 2011: 24.67, 2012: 24.19, 2013: 23.05, 2014: 22.56, 2015: 18.98,
                 2016: 12.20, 2017: 8.33, 2018: 8.03, 2019: 5.55, 2020: 2.76, 2021: 9.98, 2022: 12.82, 2023: 9.97,
                 2024: 10.50, 2025: 9.56}
WHOLE_CY_2DP = {2009: 27.00, 2010: 27.00, 2014: 27.01, 2015: 24.15, 2016: 18.35, 2017: 15.28, 2018: 15.78,
                2019: 14.69, 2020: 13.45, 2021: 20.77, 2022: 23.39, 2023: 21.88, 2024: 24.29, 2025: 22.97}


@pytest.fixture(scope="module")
def run():
    return {"meta": {"engine_version": "test"}, "stations_share": json.loads(json.dumps(SB.block(None)))}


@pytest.fixture(scope="module")
def keys(run):
    return K.values(run)


def names() -> list[str]:
    return ([f"grid.stations_share.whole.cy.{y}" for y in CY] + [f"grid.stations_share.normal.cy.{y}" for y in CY]
            + [f"grid.stations_share.whole.fy.{y}" for y in FY] + [f"grid.stations_share.onshore.fy.{y}" for y in FY]
            + [f"grid.stations_share.offshore_local_ratio.fy.{y}" for y in PRINTED_FY]
            + ["grid.stations_share.offshore_local_ratio.printed_min",
               "grid.stations_share.offshore_local_ratio.printed_max", "grid.stations_share.rule_ratio",
               "grid.words.stations_share.rule", "grid.words.stations_share.estimated_years"]
            + ["grid.stations_share.weak.printed_generators.fy.2021",
               "grid.stations_share.weak.later_offshore_history.fy.2020", "grid.words.stations_share.weak_points"]
            + NEW_311)


# After the separate check (#311): 2020/21's lower later record, the four estimated years at each end of the printed
# ratio, the offshore row less the owners' revenue (2023/24, and the largest of the other years): 11 keys.
NEW_311 = (["grid.stations_share.weak.later_offshore_history_low.fy.2020"]
           + [f"grid.stations_share.weak.estimated_{e}.fy.{y}" for e in ("low", "high") for y in sorted(EST_FY)]
           + ["grid.stations_share.offshore_owners_gap.fy.2023", "grid.stations_share.offshore_owners_gap.others_max"])


def test_the_keys_are_these_113_by_name(keys):
    assert len(NEW_311) == 11
    assert len(names()) == 113 == len(set(names()))
    assert sorted(keys) == sorted(names()) == sorted(K.DECLARED)


def test_the_shares_by_charging_and_calendar_year(keys):
    for y, v in ONSHORE_FY_2DP.items():
        assert round(keys[f"grid.stations_share.onshore.fy.{y}"] * 100, 2) == v, y
    for y, v in WHOLE_FY_2DP.items():
        assert round(keys[f"grid.stations_share.whole.fy.{y}"] * 100, 2) == v, y
    for y, v in NORMAL_CY_2DP.items():
        assert round(keys[f"grid.stations_share.normal.cy.{y}"] * 100, 2) == v, y
    for y, v in WHOLE_CY_2DP.items():
        assert round(keys[f"grid.stations_share.whole.cy.{y}"] * 100, 2) == v, y
    for y in range(2002, 2010):
        assert keys[f"grid.stations_share.whole.cy.{y}"] == keys[f"grid.stations_share.normal.cy.{y}"] == 0.27


def test_the_ratio_of_offshore_local_tariffs_to_the_offshore_row(keys):
    for y, v in RATIO.items():
        assert keys[f"grid.stations_share.offshore_local_ratio.fy.{y}"] == pytest.approx(v, rel=1e-12), y
    assert keys["grid.stations_share.offshore_local_ratio.printed_min"] == pytest.approx(160.0 / 218.4, rel=1e-12)
    assert keys["grid.stations_share.offshore_local_ratio.printed_max"] == pytest.approx(131 / 165, rel=1e-12)
    assert keys["grid.stations_share.rule_ratio"] == 0.75


def test_the_rule_and_the_estimated_years_in_words(keys):
    w = keys["grid.words.stations_share.rule"]
    assert "Typically 75% of offshore revenues are recovered from offshore local tariffs." in w
    assert "2016/17" in w
    e = keys["grid.words.stations_share.estimated_years"]
    assert "2010/11, 2011/12, 2018/19 and 2020/21" in e and "75%" in e


def test_the_weak_points_by_hand(keys):
    """(a) 2021/22 on NESO's printed £774.0m for generators (doc 186176, G.R, January Final) in place of 23.3% x
    3,318.5: (774.0 - 422.6) / (3,318.5 - 534.2) = 12.62%, above the 12.59% used. (c) 2020/21 on the later history's
    offshore figure (2022-23 Tables T29, B7, 2020/21: 386.99275885569375) in place of its own document's 431.5:
    (374.9 - 0.75 x 386.99275885569375) / (2,843.0 - 386.99275885569375) = 3.45%, above the 2.13% used."""
    a = keys["grid.stations_share.weak.printed_generators.fy.2021"]
    c = keys["grid.stations_share.weak.later_offshore_history.fy.2020"]
    assert a == pytest.approx((774.0 - 422.6) / (3318.5 - 534.2), rel=1e-12)
    assert c == pytest.approx((374.9 - 0.75 * 386.99275885569375) / (2843.0 - 386.99275885569375), rel=1e-12)
    w = keys["grid.words.stations_share.weak_points"]
    for s in ("12.62%", "12.59%", "3.45%", "2.13%", "2018/19", "higher"):
        assert s in w, s


# the cells (G, T, Off) of the four estimated years, typed (tests/test_onshore_share.py's table), and the printed
# ratio's ends: highest 2013/14's 131 / 165, lowest 2014/15's 160.0 / 218.4
EST_CELLS = {2010: (0.27 * 1562, 1562.0, 15.0), 2011: (0.27 * 1723, 1723.0, 100.0),
             2018: (430.1, 2670.0, 317.9690733297505), 2020: (374.9, 2843.0, 431.5)}
HI, LO = 131 / 165, 160.0 / 218.4


def test_2020_21s_lower_later_record_by_hand(keys):
    """The 2021/22 document's Table 28 record for 2020/21, 443.8: (374.9 - 0.75 x 443.8) / (2,843.0 - 443.8)."""
    v = keys["grid.stations_share.weak.later_offshore_history_low.fy.2020"]
    assert v == pytest.approx((374.9 - 0.75 * 443.8) / (2843.0 - 443.8), rel=1e-12)
    assert round(v * 100, 2) == 1.75


def test_the_four_estimated_years_at_each_end_of_the_printed_ratio_by_hand(keys):
    """The checker's sums, each worked here: 2010/11 26.49% to 26.55%; 2011/12 23.77% to 24.15%; 2018/19 7.55% to
    8.38%; 2020/21 1.34% to 2.44%."""
    two = {2010: (26.49, 26.55), 2011: (23.77, 24.15), 2018: (7.55, 8.38), 2020: (1.34, 2.44)}
    for y, (g, t, off) in EST_CELLS.items():
        lo, hi = keys[f"grid.stations_share.weak.estimated_low.fy.{y}"], keys[f"grid.stations_share.weak.estimated_high.fy.{y}"]
        assert lo == pytest.approx((g - HI * off) / (t - off), rel=1e-12), y
        assert hi == pytest.approx((g - LO * off) / (t - off), rel=1e-12), y
        assert (round(lo * 100, 2), round(hi * 100, 2)) == two[y], y
        assert lo < keys[f"grid.stations_share.onshore.fy.{y}"] < hi, y
        assert K.DECLARED[f"grid.stations_share.weak.estimated_low.fy.{y}"]["basis"] == "estimated"


def test_the_offshore_row_less_the_owners_revenue_by_hand(keys):
    """2023/24: 584.7736523238384 - 765.5646523238387 = -180.79; the largest of the other years from 2014/15 either
    way, 2025/26: 973.8448676870831 - 1010.9118554984863 = -37.07 (2021/22 534.2 - 549.0 = -14.8 next)."""
    assert keys["grid.stations_share.offshore_owners_gap.fy.2023"] == pytest.approx(
        584.7736523238384 - 765.5646523238387, abs=1e-9)
    assert keys["grid.stations_share.offshore_owners_gap.others_max"] == pytest.approx(
        1010.9118554984863 - 973.8448676870831, abs=1e-9)
    assert "2025/26" in K.DECLARED["grid.stations_share.offshore_owners_gap.others_max"]["label"]


WEAK_POINTS = (
    "In six charging years (2010/11 to 2013/14, 2017/18 and 2021/22) power stations' part is the printed share times "
    "the whole charge, so that the share taken off the real system's grid and the share taken off the normal "
    "system's grid start from one number. For 2021/22 NESO also prints power stations' revenue, £774.0m; on it the "
    "onshore-only share would be 12.62%, not 12.59%: higher, so the normal system's grid would be a little cheaper. "
    "The offshore revenue of 2018/19 is a later table's record of the forecast made when that year's tariffs were "
    "set; every later table that prints it gives it within £0.1m, so no second figure sizes it; a larger figure "
    "would make the share lower. The offshore revenue of 2020/21 is that year's own document's, £431.5m, net of an "
    "interconnector's contribution; the later tables' records for the year disagree, £443.8m, which would make the "
    "share 1.75%, and £387.0m, which would make it 3.45%, so the 2.13% used could err either way (a higher share "
    "makes the normal system's grid cheaper, a lower one dearer). In the four charging years taken by NESO's 75% "
    "rule, the share at the highest and at the lowest ratio of offshore local tariffs to the offshore revenue in the "
    "years that print both (0.79 and 0.73) is 26.49% to 26.55% in 2010/11 (26.53% used), 23.77% to 24.15% in "
    "2011/12 (24.04% used), 7.55% to 8.38% in 2018/19 (8.15% used) and 1.34% to 2.44% in 2020/21 (2.13% used).")
ESTIMATED_YEARS = (
    "Four charging years do not print the revenue from offshore local tariffs: 2010/11, 2011/12, 2018/19 and "
    "2020/21. In each, that revenue is taken as 75% of the year's printed offshore revenue, by NESO's own rule, and "
    "the share is labelled estimated; so is each calendar year that takes a quarter or three quarters of one of them "
    "(2010, 2011, 2012, 2018, 2019, 2020 and 2021). In the charging years that print both, offshore local tariffs "
    "were 0.73 to 0.79 of the offshore revenue, 2023/24 apart (1.02), whose offshore row nets off £180.8m for the "
    "interconnectors; in the other years from 2014/15 the offshore row is within £37.1m of the offshore owners' own "
    "revenue, and in 2012/13 and 2013/14 it is the owners' revenue alone.")


def test_the_weak_points_and_the_estimated_years_typed_whole(keys):
    assert keys["grid.words.stations_share.weak_points"] == WEAK_POINTS
    assert keys["grid.words.stations_share.estimated_years"] == ESTIMATED_YEARS
    for end in ("min", "max"):
        assert K.DECLARED[f"grid.stations_share.offshore_local_ratio.printed_{end}"]["notes"] == [
            "2023/24 is left out: its offshore row nets off £180.8m for the interconnectors, against at most £37.1m "
            "either way in any other charging year from 2014/15."]


def test_the_calendar_2025_share_is_the_forward_checks_to_1e_12(keys):
    from gascf.forward import stations_share
    assert abs(keys["grid.stations_share.normal.cy.2025"] - stations_share.shares_2025()["onshore_only"]) <= 1e-12
    assert abs(keys["grid.stations_share.whole.cy.2025"] - stations_share.shares_2025()["whole"]) <= 1e-12
    v46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]
    assert abs(keys["grid.stations_share.normal.cy.2025"]
               - v46["fwd.check.stations_share_2025.onshore_only"]["value"]) <= 1e-12


def test_basis_estimated_on_the_four_charging_years_and_the_seven_calendar_years_that_blend_one(keys):
    for y in CY:
        assert K.DECLARED[f"grid.stations_share.normal.cy.{y}"]["basis"] == ("estimated" if y in EST_CY else "measured")
        assert K.DECLARED[f"grid.stations_share.whole.cy.{y}"]["basis"] == "measured"
    for y in FY:
        assert K.DECLARED[f"grid.stations_share.onshore.fy.{y}"]["basis"] == ("estimated" if y in EST_FY else "measured")


BANNED = re.compile(r"ADR|aios-harness|ticket|ruling|decision|Richard|conductor|\.py\b|/srv|data/raw|neso_doc|"
                    r"\b20\d\d-\d\d-\d\d\b|\bv4-s\d+|\bF1\b|\bB[1-6]\b|#\d")


def test_labels_notes_and_words_are_fit_to_print(keys):
    for k, m in K.DECLARED.items():
        for text in [m["label"], *m.get("notes", [])] + ([keys[k]] if isinstance(keys[k], str) else []):
            assert not BANNED.search(text), (k, BANNED.search(text).group(0), text)
            assert "_" not in text, (k, text)


def test_a_run_file_without_the_block_gives_no_key():
    old = json.loads((ROOT / "out/v4/2026-11-29-s46.json").read_text())
    assert K.values(old) == {} and K.DECLARED == {}


def test_the_writer_reads_the_block_and_works_nothing_out(run):
    doctored = json.loads(json.dumps(run))
    doctored["stations_share"]["normal"]["cy"]["2016"] = 0.5
    assert K.values(doctored)["grid.stations_share.normal.cy.2016"] == 0.5


def test_the_module_is_registered_and_the_block_too():
    from gascf import export_v4 as X
    from tools import figures_keys
    assert "stations_share" in figures_keys.MODULES
    assert "gascf.onshore_share_block" in X.BLOCK_MODULES
    g = F.generate({"meta": {"engine_version": "t"}, "stations_share": json.loads(json.dumps(SB.block(None)))},
                   modules=[K])
    assert len(g["keys"]) == 113


WHOLE_CY_LABEL = ("Power stations' share of the whole high-voltage grid charge, {y}, by the calendar rule: the "
                  "like-for-like figure beside the onshore-only share taken off the normal system's grid")
WHOLE_CY_REAL_NOTE = ("The real system's grid takes power stations' share off the charge charging year by charging "
                      "year, before the calendar rule, so the share of a calendar year's whole charge it takes off "
                      "can differ from this figure: by up to 0.28 points, in 2021 (21.05% against 20.77%); it is "
                      "the same to 2013.")


def test_the_whole_share_by_calendar_year_says_exactly_what_it_is(keys):
    """Closing fix D5 (aios-harness#311): `whole.cy` is the share of the whole charge by the calendar rule (a quarter
    of the charging year before, three quarters of its own), the like-for-like figure beside `normal.cy`, which is
    exactly what the normal grid loses (GO5 takes the calendar share off the calendar year's grid). It is not exactly
    what the real system's grid NZ7 loses: the register takes each charging year's share off that year's charge and
    then applies the calendar rule, so its share of a calendar year's charge is weighted by the two charges. By hand
    on the charging years' charges and shares: the largest difference is 2021, 21.05% against 20.77% (0.28 points),
    and the register's own ratio (rb.TNUOS ÷ TNUOS) is that weighted sum; to 2013 they are the same."""
    from gascf import grid
    from gascf import register_pin as RP
    reg = RP.register()
    tot, rb = reg.series("TNUOS"), reg.line("TNUOS", "rb")
    fy, gs = grid.tnuos_fy(), grid.tnuos_gen_share_fy()
    diffs = {}
    for y in CY:
        whole = keys[f"grid.stations_share.whole.cy.{y}"]
        real = 1 - rb[y] / tot[y]
        if y >= 2006:
            a, b, sa, sb = fy[y - 1]["gbp_m"], fy[y]["gbp_m"], gs[y - 1]["share"], gs[y]["share"]
            assert real == pytest.approx((0.25 * a * sa + 0.75 * b * sb) / (0.25 * a + 0.75 * b), abs=1e-12), y
            assert whole == pytest.approx(0.25 * sa + 0.75 * sb, abs=1e-12), y
        diffs[y] = real - whole
        if y <= 2013:
            assert abs(diffs[y]) < 1e-12, y
    far = max(diffs, key=lambda y: abs(diffs[y]))
    assert far == 2021 and round(abs(diffs[far]) * 100, 2) == 0.28
    assert (round((1 - rb[2021] / tot[2021]) * 100, 2), round(keys["grid.stations_share.whole.cy.2021"] * 100, 2)) \
        == (21.05, 20.77)
    for y in CY:
        m = K.DECLARED[f"grid.stations_share.whole.cy.{y}"]
        assert m["label"] == WHOLE_CY_LABEL.format(y=y), y
        assert m["notes"] == [K.CY_NOTE, WHOLE_CY_REAL_NOTE], y


def test_the_whole_share_by_charging_year_is_exactly_what_the_real_grid_loses(keys):
    """A charging year's share is exact: the register takes it off that year's charge (2009/10 to 2025/26)."""
    from gascf import grid
    gs = grid.tnuos_gen_share_fy()
    for y in FY:
        assert keys[f"grid.stations_share.whole.fy.{y}"] == gs[y]["share"], y
        assert K.DECLARED[f"grid.stations_share.whole.fy.{y}"]["label"] == (
            f"Power stations' share of the whole high-voltage grid charge, charging year {y}/{(y + 1) % 100:02d}: "
            f"the share the real system's grid takes off that year's charge")
