"""v4-s47 (aios-harness#311): the whole-run checks, on the run file the engine writes now (out/v4, meta.engine_version
== export_v4.ENGINE_VERSION). They wait for the export (the Mac Mini); each check is a function of a run file, and
those that a scratch run can show are proved here on the scratch run "printed plus estimated, way 1" of
aios-harness#310 (tests/fixtures/v4_s47_scratch_e1_run.json, made from v4-s43's code with the same two changes).

Expected values typed from the released v4-s43 run file (out/v4/2026-10-24-s43.json; v4-s46 keeps its past years) and
aios-harness#310's hand sums: the normal grid's rise 2016 £102.683493m, 2023 £269.203058m, 2025 £326.852356m, cash.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
S43 = ROOT / "out/v4/2026-10-24-s43.json"
RISE = {2016: 102.683493, 2023: 269.203058, 2025: 326.852356}
YEARS = range(2002, 2026)


def _line(run, y, side, lid):
    return [ln for ln in run["bills"][str(y)][side] if ln["id"] == lid][0]


def grid_failures(run: dict, s43: dict) -> list[str]:
    """The normal grid rises by the hand sums, the real grid does not move, the sum off the normal power price rises
    by the grid's rise every year, and nothing moves before 2010."""
    out = []
    for y in YEARS:
        g, g0 = _line(run, y, "gasonly", "GO5")["national_gbp_m_nominal"], _line(s43, y, "gasonly", "GO5")[
            "national_gbp_m_nominal"]
        n, n0 = _line(run, y, "netzero", "NZ7")["national_gbp_m_nominal"], _line(s43, y, "netzero", "NZ7")[
            "national_gbp_m_nominal"]
        d = run["fleet"][str(y)]["gen_nz_charge"]["tnuos_gbp_m"] - s43["fleet"][str(y)]["gen_nz_charge"]["tnuos_gbp_m"]
        if y in RISE and abs(g - g0 - RISE[y]) > 5e-7:
            out.append(f"GO5 {y}: rises {g - g0}, not {RISE[y]}")
        if abs(n - n0) > 1e-9 * abs(n0):
            out.append(f"NZ7 {y} moved")
        if abs(d - (g - g0)) > 1e-6:
            out.append(f"D {y}: rises {d}, the grid {g - g0}")
        if (y < 2010) != (abs(g - g0) <= 1e-9 * abs(g0)):
            out.append(f"GO5 {y}: {'moved' if y < 2010 else 'did not move'}")
    return out


@pytest.fixture(scope="module")
def s43():
    return json.loads(S43.read_text())


@pytest.fixture(scope="module")
def scratch_run():
    from test_no_v4_s46_figure_moves import FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    return _load(FIXTURE_RUN, FIXTURE_RUN_SHA256)


def test_the_grid_checks_hold_on_the_scratch_run_and_refuse_v4_s43s_own(scratch_run, s43):
    assert grid_failures(scratch_run, s43) == []
    assert "GO5 2016: rises 0.0, not 102.683493" in grid_failures(s43, s43)


# ------------------------------------------------------------------------------------------ waits for the export

def _run_path() -> Path:
    from gascf import export_v4 as X
    hits = [q for q in sorted((ROOT / "out/v4").glob("*.json"))
            if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert hits, f"no out/v4 run file written by engine {X.ENGINE_VERSION}: export before testing"
    return hits[-1]


@pytest.fixture(scope="module")
def run():
    return json.loads(_run_path().read_text())


def test_the_runs_grids_and_the_sum_off_the_power_price(run, s43):
    # v4-s48 M1-05: GO5 still rises by the exact v4-s47 onshore-only sums and NZ7 is unchanged;
    # gen_nz_charge="bsuos_only" sets tnuos_gbp_m == 0.0 (checked directly).
    if run["meta"]["central_settings"].get("gen_nz_charge") == "bsuos_only":
        for y in YEARS:
            g, g0 = _line(run, y, "gasonly", "GO5")["national_gbp_m_nominal"], _line(s43, y, "gasonly", "GO5")["national_gbp_m_nominal"]
            n, n0 = _line(run, y, "netzero", "NZ7")["national_gbp_m_nominal"], _line(s43, y, "netzero", "NZ7")["national_gbp_m_nominal"]
            if y in RISE:
                assert abs(g - g0 - RISE[y]) <= 5e-7, y
            assert abs(n - n0) <= 1e-9 * abs(n0), y
            assert run["fleet"][str(y)]["gen_nz_charge"]["tnuos_gbp_m"] == 0.0, y
            assert (y < 2010) == (abs(g - g0) <= 1e-9 * abs(g0)), y
    else:
        assert grid_failures(run, s43) == []


def note_failures(run: dict) -> list[str]:
    from gascf import onshore_share
    s = onshore_share.share_cy()
    return [f"{y}: {_line(run, y, 'gasonly', 'GO5')['years_note']}" for y in YEARS
            if f"generators' share {s[y]:.1%} removed" not in _line(run, y, "gasonly", "GO5")["years_note"]]


def test_the_note_check_holds_on_the_scratch_run_and_refuses_v4_s43s(scratch_run, s43):
    assert note_failures(scratch_run) == []
    assert "generators' share 9.6% removed" in _line(scratch_run, 2025, "gasonly", "GO5")["years_note"]
    assert len(note_failures(s43)) == 16          # 2010 to 2025 printed the whole charge's share


def test_the_runs_go5_note_prints_the_onshore_only_share(run):
    assert note_failures(run) == []


def test_the_run_records_the_four_estimated_years_as_a_fallback(run):
    got = {(r["year"], round(r["size"], 6)) for r in run["meta"]["fallbacks"]
           if r["name"] == "tnuos-onshore-share-offshore-local-75pct"}
    assert got == {(2010, 11.25), (2011, 75.0), (2018, round(0.75 * 317.9690733297505, 6)), (2020, 323.625)}


def test_the_runs_central_settings_are_v4_s46s_and_the_one_new_setting(run):
    """v4-s47 added `go5_stations_share="onshore_only"`; v4-s48 keeps it and adds its eight Phase 1A settings."""
    s46 = json.loads((ROOT / "out/v4/2026-11-29-s46.json").read_text())
    cs = run["meta"]["central_settings"]
    assert cs["go5_stations_share"] == "onshore_only"
    assert set(s46["meta"]["central_settings"]).issubset(set(cs))
    assert cs["gen_nz_charge"] == "bsuos_only"
    assert cs["coal_lf"] == "dukes_max+ied_route_1500+existing"
    assert "v4-s48" in run["meta"]["counterfactual"]


def test_the_runs_own_2025_grid_joins_the_onshore_only_base(run):
    """The join the corrected words state, from the run itself: its 2025 GO5 in 2024 prices is the onshore-only base
    (the forward block's check) to 1e-9, and the base check is v4-s46's 2,124.177 £m."""
    from tools.figures_keys import forward
    assert forward.corrected_join(run) == {"step": "£314.8m"}
    assert round(run["forward"]["checks"]["check.networks_base_2025"]["grid_onshore_share_gbp_m"], 3) == 2124.177


def test_the_runs_own_2025_cost_of_power_is_314_4_m_below_the_one_first_published(run):
    """2025 GO1 + GO1k in 2024 prices against v4-s43 (£23,871.6m): in v4-s48 (M1-04/05/D1/D3/D4) GO1 + GO1k rises
    above v4-s43 because biomass/CPIH-indexed MOE, EU import carbon, and BSUoS-only pass-through raise Reliable
    Britain's wholesale cost."""
    from tools.figures_keys import forward
    c = forward.corrected_power(run)
    if "pre_crisis_v48" in run:
        assert c["check.no1_power_2025.corrected_gbp_m"] > 23871.6
        assert c["check.no1_power_2025.step_gbp_m"] < 0
    else:
        assert round(c["check.no1_power_2025.corrected_gbp_m"], 1) == 23557.3
        assert round(c["check.no1_power_2025.step_gbp_m"], 1) == 314.4


def test_the_runs_stations_share_keys_tie_to_the_forward_check(run):
    from tools.figures_keys import stations_share
    k = stations_share.values(run)
    assert len(k) == 113
    assert abs(k["grid.stations_share.normal.cy.2025"]
               - run["forward"]["checks"]["check.stations_share_2025"]["onshore_only"]) <= 1e-12
    assert abs(k["grid.stations_share.whole.cy.2025"]
               - run["forward"]["checks"]["check.stations_share_2025"]["whole"]) <= 1e-12


def test_the_forward_block_is_v4_s46s_but_for_its_words(run):
    """Every forward run value and check is v4-s46's run file's to the rerun's tolerance; the labels differ only for
    the grid with the whole charge's share taken off, the words only for the five sentences of v4-s47."""
    from gascf import rerun
    s46 = json.loads((ROOT / "out/v4/2026-11-29-s46.json").read_text())["forward"]
    b = run["forward"]
    for part in ("runs", "run_checks", "checks", "things", "after2050", "after2050_onshore_share",
                 "things_onshore_share"):
        assert rerun._equal(b[part], s46[part]), part
    assert {k for k in b["labels"] if b["labels"][k] != s46["labels"].get(k)} == {"cost.grid.real"}
    assert set(b["words"]) == set(s46["words"])
    assert {k for k in b["words"] if b["words"][k] != s46["words"][k]} == {
        "fwd.words.networks.grid", "fwd.words.join", "fwd.words.networks.grid_onshore_share",
        "fwd.words.join.j1.result", "fwd.words.join.j3"}
