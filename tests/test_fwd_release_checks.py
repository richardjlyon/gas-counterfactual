"""The forward model's join test J2 and release checks R1 to R6 and R9 (forward-spec.md §12; brief 7 of #289).

Light tests read the saved inputs; the rest read the `forward` block of the run file the engine writes now
(`out/v4`, `meta.engine_version == export_v4.ENGINE_VERSION`), made by a whole run on the Mac Mini, and the figures
file written from it (`tools.figures.write`). A run file is needed: export before testing, as
`tests/test_no_v4_s43_figure_moves.py` says. Expected values are the design's fixed tolerances or figures typed from
the released files and the sources, never the module's own formula.
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
S44_FIGS = ROOT / "out/figures/v4-s44.json"


# ----------------------------------------------------------------------------------------------- J2 (both results)

def test_j2_as_the_design_first_had_it_fails_its_5_per_cent():
    """J2 (§12): the CCC's 2025 curve on v4-s43's volume gives a sizing peak and firm requirement within 5% of
    v4-s43's 47.53985882351792 and 44.08795758918727 GW. As designed it gives 37.7576 and 33.5840 GW: 20.6% and
    23.8% low (ruling C31, by the conductor's own sum). The release is refused on it unless Richard takes C31."""
    from gascf.forward import standard
    j = standard.j2_results()["as_designed"]
    assert j["sizing_peak_gw"] == pytest.approx(37.7576, abs=1e-4)
    assert j["firm_requirement_gw"] == pytest.approx(33.5840, abs=1e-4)
    assert j["sizing_peak_low"] == pytest.approx(1 - 37.7576 / 47.53985882351792, abs=1e-5)
    assert j["sizing_peak_low"] > 0.05 and j["firm_requirement_low"] > 0.05            # fails the design's 5%


def test_j2_with_c31s_join_passes_its_5_per_cent():
    """With C31 (the sizing peak joins 2025 by a fixed 9.78 GW): 47.53985882351792 and 44.08795758918727 GW, 0% low."""
    from gascf.forward import standard
    j = standard.j2_results()["with_join"]
    assert j["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-9)
    assert j["firm_requirement_gw"] == pytest.approx(44.08795758918727, rel=1e-9)
    assert abs(j["sizing_peak_low"]) <= 0.05 and abs(j["firm_requirement_low"]) <= 0.05


# ----------------------------------------------------------------------------------------------- R2

def test_r2_the_starting_plant_is_v4_s43s_2025_blocks_and_the_station_list_adds_to_each():
    """`fleet["2025"].existing_gw` as the released run file holds it: coal 8.401, CCGT 29.946, other gas 2.5574,
    oil 0.99468 GW; the station list (DUKES 2026 Table 5.11, scaled, C8) adds to each block exactly."""
    from gascf.forward import stations
    want = {"coal": 8401.0, "ccgt": 29946.0, "other_gas": 2557.4, "oil": 994.68}
    got = stations.blocks_2025_mw()
    for b, mw in want.items():
        assert got[b] == pytest.approx(mw, rel=1e-12), b
        assert math.fsum(s.mw for s in stations.fleet_2025() if s.block == b) == pytest.approx(mw, rel=1e-12), b


def test_r2_the_real_2025_fleet_by_kind_wind_and_solar_included():
    """Printed beside: DUKES 2026 Table 5.11's Great Britain fleet by kind, wind and solar included (typed from
    the table's sums as the stage-2 reader gives them: onshore wind 12,150.85 MW, offshore 16,624.9, solar PV
    6,159.63, CCGT 29,747)."""
    from gascf.forward import stations
    r = stations.real_2025_fleet_by_kind()
    assert r[("Wind", "Onshore")] == pytest.approx(12150.8524, rel=1e-9)
    assert r[("Wind", "Offshore")] == pytest.approx(16624.9, rel=1e-9)
    assert r[("Solar", "PV")] == pytest.approx(6159.627165, rel=1e-9)
    assert r[("Fossil Fuel", "CCGT")] == pytest.approx(29747.0, rel=1e-12)


# ----------------------------------------------------------------------------------------------- R6

def test_r6_the_conventions_copys_sha256_is_its_line_in_the_copied_versions_tsv():
    from gascf.forward import conventions as C
    h = hashlib.sha256(C.COPY.read_bytes()).hexdigest()
    lines = {r.split("\t")[0]: r.split("\t")[2] for r in C.VERSIONS.read_text().splitlines()[1:] if r.strip()}
    assert lines[C.version()] == h == C.PIN_SHA256


# ----------------------------------------------------------------------------------------------- R1 (shape)

def _compare(new, base):
    from tests.test_no_v4_s43_figure_moves import compare
    return compare(new, base, new_keys=frozenset())


@pytest.fixture(scope="module")
def s44():
    return json.loads(S44_FIGS.read_text())


def _with_fwd(base):
    import copy
    new = copy.deepcopy(base)
    new["keys"]["fwd.a.whole.central.cost.total.real"] = {"value": {"2026": 1.0}, "meta": {"label": "x"}}
    new["keys"]["annex_a_figure_register"]["value"] = (new["keys"]["annex_a_figure_register"]["value"]
                                                       + [{"key": "fwd.a.whole.central.cost.total.real"}])
    return new


def test_r1_against_v4_s44_fwd_is_the_only_new_family(s44):
    assert _compare(_with_fwd(s44), s44) == []


@pytest.mark.parametrize("change, said", [
    (lambda n: n["keys"]["road.unit_cost.2010.real"].update(value=n["keys"]["road.unit_cost.2010.real"]["value"]
                                                            * (1 + 5e-9)), "value differs: road.unit_cost.2010.real"),
    (lambda n: n["keys"]["headline_2002_24_gbp_bn"].update(value=0.0), "value differs: headline_2002_24_gbp_bn"),
    (lambda n: n["keys"].update({"road.extra": {"value": 1, "meta": {}}}), "new key not in NEW_KEYS: road.extra"),
    (lambda n: n["keys"].pop("road.eesop_level.2026.real"), "v4-s43 key missing: road.eesop_level.2026.real"),
])
def test_r1_refuses_a_moved_road_or_earlier_key_or_a_key_outside_fwd(s44, change, said):
    new = _with_fwd(s44)
    change(new)
    assert said in _compare(new, s44)


# ----------------------------------------------------------------------------------------------- the whole run

def _forward_run(path: Path) -> dict:
    """A run file's contents, refused unless it has a forward block made on the five fixed inputs of
    `reference/forward/settled_inputs.json`: a run file made on other answers fails every whole-run test."""
    from gascf.forward import block as BL
    r = json.loads(Path(path).read_text())
    assert "forward" in r, f"{Path(path).name} has no forward block"
    m, want = r["forward"]["meta"], BL.settled_inputs()
    differ = {k: (m.get(k), v) for k, v in want.items() if m.get(k) != v}
    assert not differ, (f"{Path(path).name} was made on other inputs than settled_inputs.json "
                        f"(found, settled): {differ}")
    return r


def _run_path() -> Path:
    from gascf import export_v4 as X
    hits = [q for q in sorted((ROOT / "out/v4").glob("*.json"))
            if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert hits, f"no out/v4 run file written by engine {X.ENGINE_VERSION}: export before testing"
    return hits[-1]


SETTLED = {"sizewell_b_close": 2035, "order": "cheapest_first", "things_start": "as_written", "heat_plan": "off",
           "route_demand": "route_at_pathway"}          # typed from reference/forward/settled_inputs.json


@pytest.mark.parametrize("name,other", [("sizewell_b_close", 2055), ("order", "existing_first"),
                                        ("things_start", "whole_2025"), ("heat_plan", "on"),
                                        ("route_demand", "increases_only")])
def test_a_run_file_made_on_other_inputs_fails_the_whole_run_tests(tmp_path, name, other):
    p = tmp_path / "made-up-s45.json"
    p.write_text(json.dumps({"meta": {}, "forward": {"meta": {**SETTLED, name: other}}}))
    with pytest.raises(AssertionError, match=name):
        _forward_run(p)


def test_a_run_file_made_on_the_settled_inputs_is_taken(tmp_path):
    p = tmp_path / "made-up-s45.json"
    p.write_text(json.dumps({"meta": {}, "forward": {"meta": dict(SETTLED)}}))
    assert _forward_run(p)["forward"]["meta"]["route_demand"] == "route_at_pathway"


def test_a_run_file_without_a_forward_block_fails(tmp_path):
    p = tmp_path / "made-up-s45.json"
    p.write_text(json.dumps({"meta": {}}))
    with pytest.raises(AssertionError, match="no forward block"):
        _forward_run(p)


@pytest.fixture(scope="module")
def run():
    return _forward_run(_run_path())


@pytest.fixture(scope="module")
def blk(run):
    return run["forward"]


@pytest.fixture(scope="module")
def figs(run, tmp_path_factory):
    from tools import figures as F
    out = tmp_path_factory.mktemp("s45") / "figures.json"
    F.write(_run_path(), out, release=False, commit="0" * 40)          # `run` has checked this file's inputs
    return json.loads(out.read_text())


def held_44(new: dict, s44: dict) -> list[str]:
    """v4-s47 (aios-harness#311; the conductor's rulings A4 and B6): every reason `new` fails to be v4-s44's figures
    with exactly ruling B6's moves made, each to its expected value (tests/test_no_v4_s46_figure_moves.py's `ruled`),
    new keys only by exact name (every key v4-s45 and v4-s46 added, read from v4-s46's released figures file, and
    v4-s47's)."""
    from tests.test_no_v4_s46_figure_moves import NEW_KEYS as NEW_47, compare as compare_47, expected_road, \
        expected_words, ruled, FIXTURE, FIXTURE_SHA256, FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    v46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]
    want = ruled(s44, _load(FIXTURE, FIXTURE_SHA256)["keys"], expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256)),
                 expected_words())
    return compare_47(new, want, new_keys=frozenset(set(v46) - set(s44["keys"])) | NEW_47)


def test_r1_the_new_figures_against_v4_s44(figs, s44):
    """R1: every v4-s44..v4-s47 key stays present, only V4_S48_NEW_KEYS are added, and every forward-model key
    is preserved identically to v4-s47."""
    from tests.test_no_v4_s46_figure_moves import forward_preserved_against_v4_s47
    assert forward_preserved_against_v4_s47(figs) == []
    assert any(k.startswith("fwd.") for k in figs["keys"])


MERIT = ("onshore_wind", "offshore_wind", "solar")


def test_r3_merit_off_builds_no_wind_or_solar(blk):
    off = [n for n in blk["runs"] if n.endswith(".merit_off")]
    assert len(off) == 5
    for n in off:
        for y, q in blk["runs"][n].items():
            for t in MERIT:
                assert q[f"plant.{t}.gw"] == 0.0 and q[f"merit.{t}.added_gw"] == 0.0, (n, y, t)


def test_r3_every_build_passes_m1_at_the_share_it_brings_within_30_per_cent_and_the_ceilings(blk):
    """M1 at the share the build brings (`merit.firm_cost_gbp_mwh` at the year's end share), M6's 30%, and M5's
    yearly ceilings (onshore 1,468.41 MW, fixed offshore 2,592.00, solar 4,029.12: Energy Trends 6.1)."""
    from gascf.forward import merit as M
    from gascf.forward import runs as R
    ceil = {"onshore_wind": 1468.41, "offshore_wind": 2592.00, "solar": 4029.12}
    tech = {v: k for k, v in R.MERIT_KIND.items()}
    built = 0
    for n, years in blk["runs"].items():
        if n.endswith(".merit_off"):
            continue
        s = R.SETTINGS[n.split(".")[2]]
        for y, q in years.items():
            assert q["merit.share"] <= 0.30 + 1e-12, (n, y)
            for t in MERIT:
                add = q[f"merit.{t}.added_gw"] * 1e3
                if add <= 0:
                    continue
                built += 1
                assert add <= ceil[t] + 1e-6, (n, y, t)
                fc = M.firm_cost_gbp_mwh(tech[t], int(y), s.price_list, q["merit.share"], backup=s.backup)
                assert fc <= q["merit.gas_cost_gbp_mwh"] + 1e-9, (n, y, t, fc)
    assert built > 0          # stage 3: under fuel_high and firm_beis_low something is built


def test_r4_the_identities_in_every_year_case_and_setting(blk):
    """R4: the fleet's output + kept output + hydro + the merit block = volume within 0.5% (`spec.md` §3.2); the
    cost parts add to `cost.total`, kept output in `cost.kept` only (`cost.power` is its own parts with no kept
    output); the things add to whole less less_all and T2's shares to the things; the peak the fleet is sized on
    never below No. 1's rule nor, under `central`, the 1987 sizing peak (C22)."""
    from gascf.forward import runs as R
    for n, years in blk["runs"].items():
        for y, q in years.items():
            c = blk["run_checks"][n][y]
            assert abs(c["supply_identity"]) <= 0.005, (n, y)
            assert math.fsum(q[f"cost.{p}.real"] for p in R.COST_PARTS) == pytest.approx(q["cost.total.real"],
                                                                                         rel=1e-12), (n, y)
            pp = c["power_parts"]
            assert (pp["existing"] + pp["hydro"] + pp["new"] + pp["spare"] + pp["shortfall_paid"]
                    == pytest.approx(q["cost.power.real"], rel=1e-9, abs=1e-6)), (n, y)
            assert pp["kept"] == pytest.approx(q["cost.kept.real"], rel=1e-9, abs=1e-6), (n, y)
            assert c["sized_on_at_least_no1"] is True, (n, y)
            assert q["firm.sized_on_gw"] >= q["firm.sizing_peak_gw"] * (1 + 0.07377049180327869) - 1e-9, (n, y)
            if n.endswith(".central"):
                assert q["firm.sized_on_gw"] >= q["firm.sizing_peak_1in20_gw"] - 1e-9, (n, y)
    for rs, years in blk["things"].items():
        route, setting = rs.split(".")
        for y, t in years.items():
            w = blk["runs"][f"{route}.whole.{setting}"][y]["cost.total.real"]
            la = blk["runs"][f"{route}.less_all.{setting}"][y]["cost.total.real"]
            assert t["all"] == pytest.approx(w - la, rel=1e-12, abs=1e-6), (rs, y)
            assert t["heat"] + t["road"] + t["rest"] == pytest.approx(t["all"], rel=1e-12, abs=1e-6), (rs, y)


# R4's last identity, `fossil_fleet.edition()` unchanged for 2002 to 2025, is
# tests/test_fwd_kit.py::test_edition_is_unchanged_for_2002_to_2025_against_the_v4_s43_reference_file.


def test_r5_no_carbon_or_desnz_power_price_key_read_in_the_whole_run(blk):
    read = blk["meta"]["conventions_keys_read"]
    assert read, "the run records the keys it read"
    assert not [k for k in read if k.startswith("prices.desnz.carbon.")]
    assert not [k for k in read if k.startswith("prices.desnz.") and ".electricity_" in k]


def test_r9_the_road_keys_stand_on_the_new_figures(figs, run):
    """R9: EESoP levels match v4-s44 to 1e-12 every year, and road.unit_cost.2002..2025.real equal this run's own
    rows by the key's rule (`road_past.values(run)`)."""
    from tests.test_v4_s44_past_keys import EESOP, EESOP_VAT
    from tools.figures_keys import road_past
    k = figs["keys"]
    road = road_past.values(run)
    for y in range(2002, 2026):
        assert k[f"road.unit_cost.{y}.real"]["value"] == pytest.approx(road[f"road.unit_cost.{y}.real"], rel=1e-12), y
    for y in range(2002, 2027):
        assert k[f"road.eesop_level.{y}.real"]["value"] == pytest.approx(EESOP, rel=1e-12), y
        assert k[f"road.eesop_level_vat.{y}.real"]["value"] == pytest.approx(EESOP_VAT, rel=1e-12), y


def test_the_release_notes_are_made_from_the_keys(figs):
    """v4-s47's CHANGELOG forward notes match released v4-s47's figures, and every forward key referenced in the
    template (except Report No. 1's 2025 historical power step) is identical in v4-s48."""
    from tools import forward_notes as N
    v47_keys = json.loads((ROOT / "out/figures/v4-s47.json").read_text())["keys"]
    assert N.section((ROOT / "CHANGELOG.md").read_text()) == N.notes(v47_keys).strip("\n")
    # Every forward key except fwd.check.no1_power_2025.step_gbp_m renders identically on v4-s48
    k48 = dict(figs["keys"])
    k48["fwd.check.no1_power_2025.step_gbp_m"] = v47_keys["fwd.check.no1_power_2025.step_gbp_m"]
    assert N.section((ROOT / "CHANGELOG.md").read_text()) == N.notes(k48).strip("\n")


def test_the_notes_figures_for_the_three_parts_falling_short_are_the_runs_own(blk):
    """Lessons log 8: the one typed figure of the notes' weak point 30 is held to the run. Each case being grown from
    its own 2025 demand, the three parts measured alone (whole less the case without that part) add to less volume
    than the things measured together (whole less the case without any): by hand from the run's volumes, route a
    1.6% short in 2026 and 1.9% in 2050, case b 0.7% in both."""
    def short(route, year):
        v = lambda case: blk["runs"][f"{route}.{case}.central"][str(year)]["volume_twh"]
        together = v("whole") - v("less_all")
        alone = sum(v("whole") - v(c) for c in ("less_heat", "less_road", "less_rest"))
        return round(100 * (1 - alone / together), 1)
    assert [short("a", 2026), short("a", 2050), short("b", 2026), short("b", 2050)] == [1.6, 1.9, 0.7, 0.7]
    assert all(short("a", y) <= short("a", y + 1) for y in range(2026, 2050))  # it widens, at one decimal, year by year
    text = (ROOT / "tools/forward_notes_template.md").read_text()
    assert ("on route a they fall 1.6% short in 2026, widening to 1.9% in 2050; in case b 0.7% short in every "
            "year") in text


def test_the_notes_typed_closures_are_the_runs_own(blk):
    """Weak point 2's words (no existing combined-cycle station closes before the end of 2050, and none at its end
    under the high fuel prices) held to the run: nil in every run at the whole demand, in every year."""
    whole = [n for n in blk["runs"] if ".whole." in n]
    assert "a.whole.fuel_high" in whole
    for n in whole:
        for y, q in blk["runs"][n].items():
            assert q.get("plant.closed.ccgt_existing.gw", 0.0) == 0.0, (n, y)


def test_the_gas_delivery_lines_onshore_years_are_the_runs_own(blk):
    """The gas-delivery departure line held to the run: in route a's system without the things under the high fuel
    prices, onshore wind's cost with its backup is below the test's gas cost with delivery and above it without
    exactly in 2046 and 2047 (84.397 and 84.594 against 84.779 with, 83.661 without), and is built in both."""
    n = "a.less_all.fuel_high"
    runs, checks = blk["runs"][n], blk["run_checks"][n]
    only_with = [int(y) for y, q in runs.items() if "merit.onshore_wind.firm_cost_gbp_mwh" in q
                 and checks[y]["merit.gas_cost_no_transport"] < q["merit.onshore_wind.firm_cost_gbp_mwh"]
                 <= q["merit.gas_cost_gbp_mwh"]]
    assert only_with == [2046, 2047]
    gw = {int(y): q["plant.onshore_wind.gw"] for y, q in runs.items()}
    assert gw[2046] > gw[2045] and gw[2047] > gw[2046]


# ----------------------------------------------------------------------------------------------- v4-s46 (#310)
# The siblings on the onshore-only grid. Each check is a function of a block, so it is proved here on a made-up run
# (v4-s45's released block put back through today's block with the siblings added at the hand ratio) and holds the
# real run once the v4-s46 export is made. Hand figures (worker 1's look, the conductor's brief): the grid on the
# onshore-only share is the old x (1 - 0.095638) / (1 - 0.229652) = x 1.1739650319062978; route a, whole, central:
# 2026 2,142.21, 2031 2,665.68, 2050 5,390.58 £m, summed 2026 to 2050 97,366.8 (old 82,938.4); the things' electricity
# on it, route a, central, summed 492,331.7 (old 486,427.6).

RATIO_310 = 1.1739650319062978


def sibling_failures(blk) -> list:
    """Every way the block's siblings break their rules (empty = they hold)."""
    bad = []
    for n, years in blk["runs"].items():
        for y, q in years.items():
            g, go = q["cost.grid.real"], q["cost.grid.onshore_share.real"]
            if go != pytest.approx(g * RATIO_310, rel=1e-9):
                bad.append(("grid", n, y))
            if q["cost.total.onshore_share.real"] != pytest.approx(q["cost.total.real"] + go - g, rel=1e-12):
                bad.append(("total", n, y))
        last = years[max(years, key=int)]
        if blk["after2050_onshore_share"][n] != pytest.approx(last["cost.total.onshore_share.real"], rel=1e-15):
            bad.append(("after2050", n))
    for rs, years in blk["things_onshore_share"].items():
        route, setting = rs.split(".")
        for y, t in years.items():
            w = blk["runs"][f"{route}.whole.{setting}"][y]["cost.total.onshore_share.real"]
            la = blk["runs"][f"{route}.less_all.{setting}"][y]["cost.total.onshore_share.real"]
            if t["all"] != pytest.approx(w - la, rel=1e-12, abs=1e-6):
                bad.append(("things.all", rs, y))
            if t["heat"] + t["road"] + t["rest"] != pytest.approx(t["all"], rel=1e-12, abs=1e-6):
                bad.append(("things.parts", rs, y))
    return bad


def route_a_sums(blk) -> dict:
    q = blk["runs"]["a.whole.central"]
    t = blk["things_onshore_share"]["a.central"]
    return {"2026": q["2026"]["cost.grid.onshore_share.real"], "2031": q["2031"]["cost.grid.onshore_share.real"],
            "2050": q["2050"]["cost.grid.onshore_share.real"],
            "grid": math.fsum(v["cost.grid.onshore_share.real"] for v in q.values()),
            "things": math.fsum(v["all"] for v in t.values())}


def _check_sums(s):
    assert round(s["2026"], 2) == 2142.21 and round(s["2031"], 2) == 2665.68 and round(s["2050"], 2) == 5390.58
    assert round(s["grid"], 1) == 97366.8
    assert round(s["things"], 1) == 492331.7


S45_RUN = ROOT / "out/v4/2026-11-24-s45.json"


@pytest.fixture(scope="module")
def made_up(tmp_path_factory):
    """A made-up v4-s46 run file: v4-s45's released run file whose forward block is rebuilt by today's block from
    v4-s45's own run values, each year given the siblings at the hand ratio."""
    from gascf.forward import block as BL
    r = json.loads(S45_RUN.read_text())
    old = r["forward"]

    def runner(route, case, setting, **_):
        n = f"{route}.{case}.{setting}"
        years = {}
        for y, q in old["runs"][n].items():
            q = {**q, **{f"check.{k}": v for k, v in old["run_checks"][n][y].items()}}
            q["cost.grid.onshore_share.real"] = q["cost.grid.real"] * RATIO_310
            q["cost.total.onshore_share.real"] = math.fsum(q["cost.grid.onshore_share.real"] if p == "grid"
                                                           else q[f"cost.{p}.real"] for p in
                                                           ("power", "kept", "merit_plant", "merit_system", "grid",
                                                            "local", "balancing", "metering", "supplier"))
            years[int(y)] = q
        return {"route": route, "case": case, "setting": setting, "years": years}
    r["forward"] = json.loads(json.dumps(BL.build(**BL.settled_inputs(), runner=runner), allow_nan=False))
    p = tmp_path_factory.mktemp("s46") / "made-up-s46.json"
    p.write_text(json.dumps(r, indent=1))
    return p


def test_v4_s46_checks_hold_on_a_made_up_run_and_refuse_a_planted_fault(made_up):
    blk = json.loads(made_up.read_text())["forward"]
    assert sibling_failures(blk) == []
    _check_sums(route_a_sums(blk))
    blk["runs"]["a.less_road.fuel_high"]["2040"]["cost.total.onshore_share.real"] += 1.0
    assert ("total", "a.less_road.fuel_high", "2040") in sibling_failures(blk)


def test_v4_s46_made_up_run_moves_no_figure_of_v4_s45(made_up, tmp_path):
    """Through the writer, the made-up run holds every v4-s45 key, value and word and adds exactly the new keys.
    v4-s47: its forward block is today's, so the label of the whole-share grid and the two sentences of v4-s47's
    step 4 that v4-s45 has are today's (tests/test_no_v4_s46_figure_moves.py's `ruled`, the past years left as
    v4-s45's, since the run's past years are v4-s45's); every other key, value and word is v4-s45's."""
    from tests.test_no_v4_s45_figure_moves import NEW_KEYS
    from tests.test_no_v4_s46_figure_moves import compare as compare_47, expected_words, ruled, with_v48_change_log_step
    from tools import figures as F
    from tools import forward_notes as N
    out = tmp_path / "figures.json"
    F.write(made_up, out, release=False, commit="0" * 40)
    keys = json.loads(out.read_text())
    want = ruled(json.loads((ROOT / "out/figures/v4-s45.json").read_text()), {}, {}, expected_words(),
                 fallbacks_moved=False, setting_moved=False)     # its central settings are v4-s45's (closing fix D1)
    # today's writer also appends v4-s48's change-log step from reference/change_log_v4_s39.json
    want_v48 = with_v48_change_log_step(json.loads((ROOT / "out/figures/v4-s45.json").read_text()))
    want["keys"]["annex_e_change_log"] = want_v48["keys"]["annex_e_change_log"]
    assert compare_47(keys, want, new_keys=NEW_KEYS) == []
    # v4-s47's notes print the step in Report No. 1's 2025 cost of power as now corrected, a check the writer gives
    # only for a run whose past years are corrected; this run's are v4-s45's, so the two checks are put in by hand
    # (tests/test_fwd_words_v4_s47.py's sums) for the rest of the notes to render
    from tests.test_fwd_words_v4_s47 import GO1_S43, GO1_S47, GO1K_S43, GO1K_S47, TO_2024
    assert "fwd.check.no1_power_2025.step_gbp_m" not in keys["keys"]
    keys["keys"]["fwd.check.no1_power_2025.step_gbp_m"] = {
        "value": (GO1_S43 + GO1K_S43 - GO1_S47 - GO1K_S47) * TO_2024}
    sec = N.notes(keys["keys"])                       # every placeholder of the notes, the new section's too, renders
    assert "£314.4m less as now corrected" in sec
    assert "comes to £97,367m over 2026 to 2050 on the onshore-only share, against £82,938m" in sec


def test_v4_s46_the_siblings_hold_their_rules_in_every_run_and_year(blk):
    """Waits for the v4-s46 export: the run file's own block."""
    assert sibling_failures(blk) == []


def test_v4_s46_route_as_grid_and_things_on_the_onshore_only_share_are_the_hand_sums(blk):
    """Waits for the v4-s46 export."""
    _check_sums(route_a_sums(blk))


def test_v4_s46_the_notes_typed_sizes_are_the_runs_own(blk):
    """Waits for the v4-s46 export. The section's four typed sizes from the run's own grid key and the read shares:
    owners alone £66m less, the floor £8,649m more, the same pounds £91,276m (tests/test_fwd_words.py by hand)."""
    g = math.fsum(v["cost.grid.real"] for v in blk["runs"]["a.whole.central"].values())
    s = blk["checks"]["check.stations_share_2025"]
    r = lambda x: g * (1 - x) / (1 - s["whole"])
    assert round(r(s["onshore_only"]) - r(s["owners_only"])) == 66
    assert round(r(s["onshore_local_only"]) - r(s["onshore_only"])) == 8649
    assert round(g * (2438.94886611 - 371.23364840501137) / 1878.8393989736628) == 91276
    assert round(r(s["onshore_only"]) - g * (2438.94886611 - 371.23364840501137) / 1878.8393989736628) == 6091
    assert s["same_pounds"] == pytest.approx(371.23364840501137 / 2438.94886611, rel=1e-12)          # 0.152211


def offshore_wind_failures(blk) -> list:
    """Every way the run file breaks the onshore-only sentence's "starts with no offshore wind (it builds some only
    under the high fuel prices ...)": offshore wind standing in a run's first year, or in any year of a run that is
    not a high-fuel-price run (empty = the sentence is true of every run)."""
    bad = []
    for n, years in blk["runs"].items():
        first = min(years, key=int)
        if years[first]["plant.offshore_wind.gw"] > 0:
            bad.append(("first year", n, first))
        if not n.endswith(".fuel_high"):
            bad += [("not high fuel", n, y) for y, q in years.items() if q["plant.offshore_wind.gw"] > 0]
    return bad


def test_v4_s46_offshore_wind_is_built_only_under_the_high_fuel_prices(blk):
    """The sentence `fwd.words.networks.grid_onshore_share` (tests/test_fwd_networks.py) holds of every run: none
    starts with offshore wind and only high-fuel-price runs build it. Typed from the run file (the check's read):
    route a's whole, less heat and less rest from 2038 and less road from 2048 under the high fuel prices, and those
    four only. A planted farm in a central run is refused."""
    assert offshore_wind_failures(blk) == []
    built = {n: min(int(y) for y, q in years.items() if q["plant.offshore_wind.gw"] > 0)
             for n, years in blk["runs"].items() if any(q["plant.offshore_wind.gw"] > 0 for q in years.values())}
    assert built == {"a.whole.fuel_high": 2038, "a.less_heat.fuel_high": 2038, "a.less_rest.fuel_high": 2038,
                     "a.less_road.fuel_high": 2048}
    import copy
    planted = copy.deepcopy({"runs": {"b.whole.central": blk["runs"]["b.whole.central"]}})
    planted["runs"]["b.whole.central"]["2040"]["plant.offshore_wind.gw"] = 0.5
    assert ("not high fuel", "b.whole.central", "2040") in offshore_wind_failures(planted)


def test_v4_s46_the_run_files_sentence_says_offshore_wind_is_built_only_under_the_high_fuel_prices(blk):
    """Waits for the new v4-s46 export: the sentence as the run file carries it."""
    w = blk["words"]["fwd.words.networks.grid_onshore_share"]
    assert "starts with no offshore wind" in w and "only under the high fuel prices" in w
    assert "has no offshore wind" not in w


def test_v4_s46_no_figure_of_v4_s45_moves_on_the_real_figures(figs):
    """v4-s48 preserves every v4-s45..v4-s47 key and keeps every forward-model projection key identical to v4-s47."""
    from tests.test_no_v4_s46_figure_moves import forward_preserved_against_v4_s47
    assert forward_preserved_against_v4_s47(figs) == []
