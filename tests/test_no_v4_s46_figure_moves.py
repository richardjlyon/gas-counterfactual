"""Only what is ruled moves against v4-s46 (aios-harness#311; report-series ADR 0296; the conductor's rulings A3, A4,
B2, B4, B5 and B6). Every release from v4-s47 on must pass this against out/figures/v4-s46.json, with no family
excused.

Every v4-s46 key is in the new figures file with the same value (the rerun's tolerance, relative 1e-9, leaf by leaf
inside tables and lists) and the same meta, unless it is on ruling B6's explicit list, where each has its expected
value:

1. v4-s43's 683 keys: every one equal to the scratch run "printed plus estimated, way 1" of aios-harness#310 (its
   figures file, made from v4-s43's code through the release gate, copied as tests/fixtures/
   v4_s47_scratch_e1_figures.json, sha256 typed below): 185 of them move, the other 498 are held by it too; the fields
   that name the release are excused one by one (MAY_DIFFER, PARTS_MAY_DIFFER), and `annex_c_engine_summary` is
   v4-s46's but for its list of fallbacks, which gains exactly the four estimated charging years (B4);
2. `road.unit_cost.2010.real` to `.2025.real`: the scratch run file's own rows (tests/fixtures/
   v4_s47_scratch_e1_run.json, sha256 typed) by the key's own rule; 2016 and 2024 also by hand from the released
   v4-s43 run file below;
3. the forward keys: every value identical; meta differing only for the 241 keys of FWD_META (labels and notes),
   and the value only of the five sentences of FWD_WORDS, each to its expected text, typed whole;
4. new keys only by exact name (NEW_KEYS, 115: the 113 stations keys and the two checks of Report No. 1's
   2025 cost of power as now corrected);
7. (the closing fixes, ruling D1) the one new central setting, `go5_stations_share` = "onshore_only": one row of
   `annex_c_parameters` in its sorted place and one entry of `annex_c_engine_summary`'s central settings
   (`with_the_new_setting`);
8. (ruling D2) `annex_e_change_log`: this release's step appended (the change log's own row, its size typed below),
   the sum of the measured steps moved by it and the unexplained remainder by minus it (`with_the_change_log_step`).
   Today's writer prints the change log from its reference file, so (8) applies to any run file it writes, an earlier
   release's too; (7) only to a run whose central settings carry the setting.
The figure register (annex A) keeps every v4-s46 row in order, a row changing only for a key whose meta is listed, and
gains one row per new key.
"""
from __future__ import annotations

import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gascf import rerun  # noqa: E402
from gascf.forward import runs as R  # noqa: E402

BASE = ROOT / "out/figures/v4-s46.json"
FIXTURE = ROOT / "tests/fixtures/v4_s47_scratch_e1_figures.json"
FIXTURE_SHA256 = "f0ffb97f209fce39e05ac4f79b11b4907d7599a8c45be52649a28a384a6e87cc"
FIXTURE_RUN = ROOT / "tests/fixtures/v4_s47_scratch_e1_run.json"
FIXTURE_RUN_SHA256 = "ae1e66c4095beba6c67337fd54af65eef5b89a9696b77021ad7bd025d982fa6d"
REGISTER = "annex_a_figure_register"
SUMMARY = "annex_c_engine_summary"
FALLBACK = "tnuos-onshore-share-offshore-local-75pct"

_RUNS = [f"{r}.{c}.{s}" for r, c, s in R.run_list()]
_RS = sorted({f"{r}.{s}" for r, _, s in R.run_list()})
ROAD_MOVES = frozenset(f"road.unit_cost.{y}.real" for y in range(2010, 2026))
FWD_META = frozenset(                       # B2, B6 (5): labels and notes only
    [f"fwd.{n}.cost.grid.real" for n in _RUNS]                                        # 50 labels
    + [f"fwd.{n}.cost.grid.onshore_share.real" for n in _RUNS]                        # 50 join notes
    + [f"fwd.{n}.cost.total.onshore_share.real" for n in _RUNS]                       # 50
    + [f"fwd.{n}.after2050.onshore_share.real" for n in _RUNS]                        # 50
    + [f"fwd.{x}.things.{p}.onshore_share.real" for x in _RS for p in ("all", "heat", "road", "rest")]   # 40
    + ["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"])                      # 1 label
FWD_WORDS = ("fwd.words.networks.grid", "fwd.words.join", "fwd.words.networks.grid_onshore_share",
             "fwd.words.join.j1.result", "fwd.words.join.j3")
NEW_KEYS = frozenset(
    [f"grid.stations_share.{w}.cy.{y}" for w in ("whole", "normal") for y in range(2002, 2026)]           # 48
    + [f"grid.stations_share.{w}.fy.{y}" for w in ("whole", "onshore") for y in range(2009, 2026)]        # 34
    + [f"grid.stations_share.offshore_local_ratio.fy.{y}" for y in (2012, 2013, 2014, 2015, 2016, 2017, 2019,
                                                                     2021, 2022, 2023, 2024, 2025)]        # 12
    + ["grid.stations_share.offshore_local_ratio.printed_min", "grid.stations_share.offshore_local_ratio.printed_max",
       "grid.stations_share.rule_ratio", "grid.words.stations_share.rule",
       "grid.words.stations_share.estimated_years",                                                       # 5
       "grid.stations_share.weak.printed_generators.fy.2021",
       "grid.stations_share.weak.later_offshore_history.fy.2020", "grid.words.stations_share.weak_points"]  # 3
    + ["grid.stations_share.weak.later_offshore_history_low.fy.2020"]                                     # 1
    + [f"grid.stations_share.weak.estimated_{e}.fy.{y}" for e in ("low", "high") for y in (2010, 2011, 2018, 2020)]
    + ["grid.stations_share.offshore_owners_gap.fy.2023", "grid.stations_share.offshore_owners_gap.others_max"]  # 10
    + ["fwd.check.no1_power_2025.corrected_gbp_m", "fwd.check.no1_power_2025.step_gbp_m"])     # 2: the cost of power

MAY_DIFFER = {
    "release_version": "names the release",
    "release_commit": "names the commit the release suite ran at",
    "release.test_suite.commit": "names the commit the release suite ran at",
    "release.test_suite.started_utc": "the time the release suite started",
    "test_suite_pass_count": "the release's own test count: the suite grows with each release",
    "test_suite_total": "the release's own test count: the suite grows with each release",
}
PARTS_MAY_DIFFER = {
    SUMMARY: {"engine_version": "names the release", "run_date": "the day the run was made"},
    "annex_e_before_after": {"this_release": "names the release"},
}
# the four estimated charging years' fallback rows, by hand: 75% of the printed offshore figure (£m, FY)
NEW_FALLBACKS = {2010: 0.75 * 15, 2011: 0.75 * 100, 2018: 0.75 * 317.9690733297505, 2020: 0.75 * 431.5}
# (7) the closing fixes' one new central setting and its parameters row, typed
NEW_SETTING = ("go5_stations_share", "onshore_only")
NEW_PARAMETER_ROW = {"name": "central_settings.go5_stations_share", "value": "onshore_only", "units": "setting",
                     "source": "meta.central_settings (the run's own record)"}
PARAMETERS = "annex_c_parameters"
CHANGE_LOG = "annex_e_change_log"
# (8) v4-s47's step, the change log's own row; its size as measured (work/aios-harness-311/add_step_s47.py)
(STEP_V4_S47,) = [st for st in json.loads((ROOT / "reference/change_log_v4_s39.json").read_text())["steps"]
                  if st.get("release") == "v4-s47"]
(STEP_V4_S48,) = [st for st in json.loads((ROOT / "reference/change_log_v4_s39.json").read_text())["steps"]
                  if st.get("release") == "v4-s48"]
(STEP_V4_S49,) = [st for st in json.loads((ROOT / "reference/change_log_v4_s39.json").read_text())["steps"]
                  if st.get("release") == "v4-s49"]
STEP_V4_S47_GBP_BN = -0.001651712471

V4_S48_NEW_KEYS = frozenset({
    "whole_energy_bill_2002_24_gbp_bn",
    "whole_energy_bill_2022_gbp_bn",
    "whole_energy_bill_2024_gbp_bn",
    "whole_energy_bill_2025p_gbp_bn",
    "whole_energy_bill_negative_years",
    "npg_lng_bottleneck_2022_23_gross_2002_24_gbp_bn",
    "whole_energy_bill_lng_bottleneck_2022_24_gbp_bn",
    "whole_energy_bill_lng_bottleneck_2022_gbp_bn",
    "uk_unilateral_policy_2002_24_gbp_bn",
    "uk_unilateral_policy_whole_energy_bill_2002_24_gbp_bn",
    "uk_unilateral_policy_change_gbp_bn",
    "nz1c_eu_ets_2002_24_gbp_bn",
    "nz1c_uk_ets_2002_24_gbp_bn",
    "nz1c_cps_2002_24_gbp_bn",
    "egl_receipts_2023_24_gbp_bn",
    "welfare_net_tax_2002_24_gbp_bn",
    "headline_combined_low_gbp_bn",
    "headline_combined_high_gbp_bn",
    "headline_combined_range_text",
    "dup_c_own_bills_per_household_gbp",
})

V4_S49_NEW_KEYS = frozenset({
    "headline_uk_unilateral_combined_low_gbp_bn",
    "m9_wind_coef_gbp_mwh_per_gw",
    "m9_wind_coef_ci_low",
    "m9_wind_coef_ci_high",
    "m9_solar_coef_gbp_mwh_per_gw",
    "m9_solar_coef_ci_low",
    "m9_solar_coef_ci_high",
    "m9_ratio_r",
    "m9_ratio_r_ci_low",
    "m9_ratio_r_ci_high",
    "headline_shao_every_month_2002_24_gbp_bn",
    "headline_m9_ratio_mayon_2002_24_gbp_bn",
    "headline_m9_ci_low_2002_24_gbp_bn",
    "headline_m9_ci_high_2002_24_gbp_bn",
    "headline_carbon_gas_only_margin_2002_24_gbp_bn",
    "headline_carbon_gas_only_margin_change_gbp_bn",
    "headline_carbon_passthrough_80pct_2002_24_gbp_bn",
    "headline_carbon_passthrough_80pct_change_gbp_bn",
    "headline_lng_bottleneck_2022_23_gbp_bn",
    "headline_lng_bottleneck_2022_23_change_gbp_bn",
    "headline_lng_bottleneck_2022_gbp_bn",
    "whole_energy_bill_lng_bottleneck_consistent_2002_24_gbp_bn",
    "whole_energy_bill_lng_bottleneck_consistent_2022_gbp_bn",
})


def with_v48_change_log_step(doc: dict) -> dict:
    """Today's writer prints reference/change_log_v4_s39.json with v4-s47, v4-s48 and v4-s49 appended."""
    out = with_the_change_log_step(doc)
    v = out["keys"][CHANGE_LOG]["value"]
    for st in (STEP_V4_S48, STEP_V4_S49):
        assert not any(x.get("release") == st["release"] for x in v["steps"])
        d = st["headline_change_gbp_bn"]
        v["steps"] = v["steps"] + [{"order": len(v["steps"]) + 1, **st}]
        v["sum_of_measured_steps_gbp_bn"] += d
        if v["unexplained_gbp_bn"] is not None:
            v["unexplained_gbp_bn"] -= d
    return out


def forward_preserved_against_v4_s47(new: dict) -> list[str]:
    """v4-s48/v4-s49: every v4-s47 key stays present, only V4_S48_NEW_KEYS | V4_S49_NEW_KEYS are added, and every
    forward-model key (fwd.*, grid.stations_share.*, grid.words.*, road.eesop_level*) except the two Report No. 1
    2025 comparison checks (`fwd.check.no1_power_2025.*`) is identical in value (rel 1e-9) and meta to v4-s47."""
    v47 = json.loads((ROOT / "out/figures/v4-s47.json").read_text())
    nk, bk = set(new["keys"]), set(v47["keys"])
    want_new = V4_S48_NEW_KEYS | V4_S49_NEW_KEYS
    out = [f"v4-s47 key missing: {k}" for k in sorted(bk - nk)]
    out += [f"unexpected new key: {k}" for k in sorted(nk - bk - want_new)]
    out += [f"v4-s48/s49 new key missing: {k}" for k in sorted(want_new - nk)]
    exempt = {"fwd.check.no1_power_2025.corrected_gbp_m", "fwd.check.no1_power_2025.step_gbp_m"}
    for k in sorted(bk & nk):
        if k in exempt:
            continue
        if k.startswith(("fwd.", "grid.stations_share.", "grid.words.", "road.eesop_level")):
            if new["keys"][k].get("meta") != v47["keys"][k].get("meta"):
                out.append(f"forward meta differs: {k}")
            if not rerun._equal(new["keys"][k].get("value"), v47["keys"][k].get("value")):
                out.append(f"forward value differs: {k}")
    return out


def with_the_new_setting(k: dict) -> None:
    """(7), in place on a figures file's keys: the one new central setting and its row."""
    cs = k[SUMMARY]["value"]["central_settings"]
    assert NEW_SETTING[0] not in cs
    k[SUMMARY]["value"]["central_settings"] = {**cs, NEW_SETTING[0]: NEW_SETTING[1]}
    rows = k[PARAMETERS]["value"]
    assert NEW_PARAMETER_ROW["name"] not in {r["name"] for r in rows}
    cs_rows = [i for i, r in enumerate(rows) if r["name"].startswith("central_settings.")]
    at = next((i for i in cs_rows if rows[i]["name"] > NEW_PARAMETER_ROW["name"]), cs_rows[-1] + 1)
    k[PARAMETERS]["value"] = rows[:at] + [dict(NEW_PARAMETER_ROW)] + rows[at:]


def with_the_change_log_step(doc: dict) -> dict:
    """(8) on a copy of a whole figures file: v4-s47's step appended to the change log, its sum and remainder moved."""
    out = copy.deepcopy(doc)
    v = out["keys"][CHANGE_LOG]["value"]
    assert not any(st.get("release") == "v4-s47" for st in v["steps"])
    d = STEP_V4_S47["headline_change_gbp_bn"]
    v["steps"] = v["steps"] + [{"order": len(v["steps"]) + 1, **STEP_V4_S47}]
    v["sum_of_measured_steps_gbp_bn"] += d
    if v["unexplained_gbp_bn"] is not None:
        v["unexplained_gbp_bn"] -= d
    return out


def _load(p: Path, sha: str) -> dict:
    b = p.read_bytes()
    assert hashlib.sha256(b).hexdigest() == sha, f"{p.name} is not the scratch run's file"
    return json.loads(b)


@pytest.fixture(scope="module")
def base():
    return json.loads(BASE.read_text())


@pytest.fixture(scope="module")
def scratch():
    return _load(FIXTURE, FIXTURE_SHA256)["keys"]


@pytest.fixture(scope="module")
def scratch_run():
    return _load(FIXTURE_RUN, FIXTURE_RUN_SHA256)


def expected_road(scratch_run) -> dict:
    """The 16 unit costs by the key's own rule on the scratch run file's rows."""
    from tools.figures_keys import road_past
    v = road_past.values(scratch_run)
    return {k: v[k] for k in ROAD_MOVES}


# The corrected sentences and the grid label, typed whole (S4 of the separate check: no clause taken from the code).
WORDS_V4_S47 = {
    "fwd.words.networks.grid": (
        "The high-voltage grid grows in step with peak demand: its 2025 charge times the year's peak customer demand "
        "over 2025's. In the main figures the 2025 charge is Report No. 1's as first published, with power stations' "
        "share of the whole charge taken off, £314.8m below Report No. 1's 2025 line as now corrected; the figures on "
        "the onshore-only share start from that corrected line. NESO uses peak customer demand as a stand-in for the "
        "size of the network; using it for the high-voltage grid is this model's own rule, and an estimate."),
    "fwd.words.networks.grid_onshore_share": (
        "Each run's high-voltage grid is also given with power stations' share taken off for the onshore network "
        "only. The share taken off in this model's main figures is power stations' share of the whole charge, 23.0% "
        "in 2025, as Report No. 1 first published it; most of it is offshore wind farms' own local charges for the "
        "cables that bring their power to shore, and the normal system starts with no offshore wind (it builds some "
        "only under the high fuel prices, each farm paying for its connection in its own use-of-system charge). On "
        "the onshore network alone, power stations' charges less those local charges over the whole charge less the "
        "offshore networks' part, the share is 9.6%, so the normal system's grid is dearer: its 2025 base is £2,124m "
        "against £1,809m, in 2024 prices. Report No. 1's past years, as now corrected, take off the onshore-only "
        "share, so the keys on it join Report No. 1's 2025 line exactly. The cost of the things' electricity, each "
        "run's whole yearly cost and its yearly cost after 2050 are given both ways."),
    "fwd.words.join": (
        "The normal system starts from Report No. 1's own 2025: its volume, its fleet, its kept output and its 2025 "
        "grid, balancing and supplier costs (the grid in the main figures as first published, in the figures on the "
        "onshore-only share as now corrected); the first join test compares the forward rules' 2025 with Report "
        "No. 1's 2025 cost of power as first published. The hour the plant is sized on joins No. 1's 2025 exactly: "
        "each year's has a fixed 9.8 GW added, what the forward demand curve leaves out at the peak (exports, station "
        "load and pumping, how pumped storage and nuclear run at that hour, and the curve's own peak), held at its "
        "2025 size."),
    "fwd.words.join.j1.result": (
        "The first join test: the forward model's rules for pricing and running the plant are run for 2025 on the "
        "load the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station "
        "load, pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel "
        "prices, the cost set in force in 2025 and Report No. 1's reliability standard alone, and compared with "
        "Report No. 1's own 2025 as first published: the volume, the peak the fleet is sized on and the firm "
        "capacity it needs, then the cost of power, its difference split into five causes taken one at a time. "
        "Report No. 1's 2025 cost of power as now corrected is lower: the correction takes a larger sum off the "
        "normal system's price of power for the net-zero part of power stations' grid charges."),
    "fwd.words.join.j3": (
        "The step from Report No. 1's 2025 cost of power as first published to the forward model's 2026, split one "
        "part at a time into the pricing rule (the forward rules on 2025's own inputs), the fuel path (the "
        "government's 2026 fuel prices in place of 2025's actual prices), the cost set (the 2026 price list in place "
        "of the one in force in 2025) and demand (2026's demand, with nuclear, imports and pumped storage placed by "
        "the forward rules)."),
}
NEW_GRID_LABEL = (
    "The high-voltage grid with power stations' share of the whole charge taken off: Report No. 1's 2025 charge as "
    "first published, grown with peak demand; its 2025 base stands £314.8m below Report No. 1's 2025 line as now "
    "corrected, which takes off power stations' share of the onshore network's charge only")


def expected_words() -> dict:
    """The five corrected sentences, typed whole above."""
    return dict(WORDS_V4_S47)


OLD_GRID_LABEL = "The high-voltage grid: Report No. 1's 2025 charge grown with peak demand"
OLD_BASE_CHECK_LABEL = ("Check: the high-voltage grid's 2025 base with power stations' share of the onshore network's "
                        "charge taken off, beside the base with their share of the whole charge taken off")


def _strip(v, k: str):
    return {f: x for f, x in v.items() if f not in PARTS_MAY_DIFFER.get(k, {})} if isinstance(v, dict) else v


def _family(k: str) -> str:
    return "grid" if ".cost.grid." in k else ("things" if ".things." in k else "total")


def ruled(earlier: dict, scratch: dict, road: dict, words: dict, fallbacks_moved: bool = True,
          setting_moved: bool = True) -> dict:
    """An earlier release's figures (v4-s43, v4-s45 or v4-s46) with exactly ruling B6's moves made, each to its
    expected value: what v4-s47 must print for that release's keys. Only keys the release has are touched.
    `setting_moved` False: a run whose central settings are an earlier release's (the made-up run)."""
    from gascf import fallbacks
    from test_fwd_words_v4_s47 import NEW_JOIN
    from tools.figures_keys import forward
    from gascf.forward import networks
    out = copy.deepcopy(earlier)
    k = out["keys"]
    for n, e in scratch.items():                                    # (1) the 683, the release names excused below
        if n in k and n not in MAY_DIFFER and n not in (REGISTER, SUMMARY):
            k[n]["value"] = copy.deepcopy(e["value"])
            if n in PARTS_MAY_DIFFER:
                k[n]["value"].update({f: earlier["keys"][n]["value"][f] for f in PARTS_MAY_DIFFER[n]})
    fb = [r for r in k[SUMMARY]["value"]["fallbacks"]] + [
        {"name": FALLBACK, "year": y, "size": v, "unit": "£m nominal (FY)",
         "note": f"75% of the printed offshore figure, {v / 0.75:.1f}", "description": fallbacks.DECLARED[FALLBACK]}
        for y, v in NEW_FALLBACKS.items()]
    if fallbacks_moved:
        k[SUMMARY]["value"]["fallbacks"] = sorted(fb, key=lambda r: (r["name"], r["year"]))   # (3) the one new entry
    for n, v in {**road, **words}.items():                          # (2) and (5): the road and the five sentences
        if n in k:
            k[n]["value"] = v
    rows = {r["key"]: r for r in k[REGISTER]["value"]}
    new_grid = NEW_GRID_LABEL
    for n in FWD_META & set(k):                                      # (5) the words of the forward keys B2 names
        m = k[n]["meta"]
        if n.endswith(".cost.grid.real"):
            assert m["label"].count(OLD_GRID_LABEL) == 1, n
            m["label"] = m["label"].replace(OLD_GRID_LABEL, new_grid)
        elif n == "fwd.check.networks_base_2025.grid_onshore_share_gbp_m":
            assert m["label"] == OLD_BASE_CHECK_LABEL
            m["label"] = forward.BASE_ONSHORE_CORRECTED
        else:
            assert m["notes"][-1] == forward.JOIN_NOTES[_family(n)], n
            m["notes"] = [*m["notes"][:-1], NEW_JOIN[_family(n)]]
        if n in rows:
            rows[n]["label"] = m["label"]
    if setting_moved:                                                # (7) the one new central setting
        with_the_new_setting(k)
    return with_the_change_log_step(out)                              # (8) this release's step


def compare(new: dict, expected: dict, new_keys=NEW_KEYS, prefix_excused=()) -> list[str]:
    """Every reason `new` fails to be `expected` (an earlier release with B6's moves made, `ruled`): every key there,
    the same value to the rerun's tolerance leaf by leaf and the same meta; new keys only by exact name; the register's
    old rows in order and unchanged, one added row per new key. `prefix_excused` is for v4-s43's own test only (its
    forward family, held by the v4-s45 and v4-s46 tests)."""
    out = []
    nk, bk = set(new["keys"]), set(expected["keys"])
    out += [f"key missing: {k}" for k in sorted(bk - nk)]
    out += [f"new key not in NEW_KEYS: {k}" for k in sorted(nk - bk - new_keys) if not k.startswith(prefix_excused)]
    out += [f"NEW_KEYS key not written: {k}" for k in sorted(new_keys - nk)]
    for k in sorted(bk & nk):
        if k in MAY_DIFFER:
            continue
        a, b = new["keys"][k], expected["keys"][k]
        if a.get("meta") != b.get("meta"):
            out.append(f"words (meta) differ: {k}")
        av, bv = a.get("value"), b.get("value")
        if k == REGISTER:
            if [r for r in av if r.get("key") in bk] != bv:
                out.append(f"{REGISTER}: the old rows differ or are out of order")
            extra = sorted(r.get("key") for r in av if r.get("key") not in bk)
            if extra != sorted(r for r in nk - bk):
                out.append(f"{REGISTER}: the added rows are not the new keys")
            continue
        if not rerun._equal(_strip(av, k), _strip(bv, k)):
            out.append(f"value differs: {k}")
    return out


# ------------------------------------------------------------------------------------------- the lists themselves

def test_the_lists_are_counted():
    assert len(ROAD_MOVES) == 16 and len(FWD_META) == 241 and len(NEW_KEYS) == 115
    from test_figures_keys_stations_share import names
    from test_fwd_words_v4_s47 import POWER_KEYS
    assert NEW_KEYS == frozenset(names()) | POWER_KEYS and len(FWD_WORDS) == 5


def test_the_fixture_is_v4_s43s_683_keys_and_185_move(scratch):
    from tools.figures_keys import road_past  # noqa: F401  (the writer the road keys use)
    v43 = json.loads((ROOT / "out/figures/v4-s43.json").read_text())["keys"]
    assert set(scratch) == set(v43) and len(scratch) == 683
    named = set(MAY_DIFFER) | set(PARTS_MAY_DIFFER) | {REGISTER}
    moved = {k for k in scratch if k not in named and not rerun._equal(scratch[k]["value"], v43[k]["value"])}
    moved |= {k for k in PARTS_MAY_DIFFER if not rerun._equal(_strip(scratch[k]["value"], k), _strip(v43[k]["value"], k))}
    assert len(moved) == 185
    assert all(scratch[k]["meta"] == v43[k]["meta"] for k in scratch)


def test_the_road_keys_by_hand_from_the_released_v4_s43_run_file(scratch_run):
    """2016, 2024, 2013 and 2020: fleet[y].gbp_per_mwh less the normal grid's rise x fleet_twh / (v_twh x energy_twh), in 2024
    prices. Released v4-s43 rows: 2016 40.170582841727395, 218.0827423269586, 295.88216000000006, 218.084302;
    2024 90.21611809648365, 195.01171779619727, 261.82588649999997, 195.6081841. The rises, £m cash: 2016 102.683493
    (aios-harness#310's hand sum), 2024 325.207 (worker 1's)."""
    from gascf import deflator_cpih
    c = deflator_cpih.cpih()
    hand = {2016: 40.170582841727395 - 102.683493 * 218.0827423269586 / (295.88216000000006 * 218.084302),
            2024: 90.21611809648365 - 325.207 * 195.01171779619727 / (261.82588649999997 * 195.6081841)}
    # S4 of the separate check: two more years, the rise worked here from the cells (tests/test_onshore_share.py's
    # table): GO5 / (1 - whole) x (1 - onshore) - GO5, each calendar share a quarter of the charging year before and
    # three quarters of its own. Released v4-s43 rows: 2013 GO5 1082.424986978377, gbp_per_mwh 56.21704271678002,
    # fleet_twh 242.38174000000006, v_twh 314.53026899999986, energy_twh 242.38174; 2020 GO5 1734.6277328565866,
    # 45.81356491378678, 209.1767056019171, 268.8507120000001, 209.1903708. (The checker's 75.829823 and 54.938654 in
    # 2024 prices.)
    on = {2012: (0.27 * 1948 - 78) / (1948 - 100), 2013: (0.27 * 2153 - 131) / (2153 - 165),
          2019: (403.5 - 289.0) / (2837.4 - 390.6), 2020: (374.9 - 0.75 * 431.5) / (2843.0 - 431.5)}
    whole = {2012: 0.27, 2013: 0.27, 2019: 403.5 / 2837.4, 2020: 374.9 / 2843.0}
    cy = lambda d, y: 0.25 * d[y - 1] + 0.75 * d[y]                                    # noqa: E731
    rise = {y: g / (1 - cy(whole, y)) * (1 - cy(on, y)) - g for y, g in ((2013, 1082.424986978377),
                                                                          (2020, 1734.6277328565866))}
    hand[2013] = 56.21704271678002 - rise[2013] * 242.38174000000006 / (314.53026899999986 * 242.38174)
    hand[2020] = 45.81356491378678 - rise[2020] * 209.1767056019171 / (268.8507120000001 * 209.1903708)
    road = expected_road(scratch_run)
    for y, v in hand.items():
        assert road[f"road.unit_cost.{y}.real"] == pytest.approx(v * c[2024] / c[y], abs=2e-5), y
    assert round(road["road.unit_cost.2013.real"], 6) == 75.829823 and round(road["road.unit_cost.2020.real"], 6) \
        == 54.938654
    v46 = json.loads(BASE.read_text())["keys"]
    for y in range(2010, 2026):
        assert road[f"road.unit_cost.{y}.real"] < v46[f"road.unit_cost.{y}.real"]["value"], y
    for y in range(2002, 2010):          # the years before 2010 do not move: the rule gives v4-s46's own values
        assert road_past_value(scratch_run, y) == pytest.approx(v46[f"road.unit_cost.{y}.real"]["value"], rel=1e-12)


def road_past_value(run, y):
    from tools.figures_keys import road_past
    return road_past.values(run)[f"road.unit_cost.{y}.real"]


def test_the_expected_words_are_the_codes_and_the_join_keeps_its_old_sentence():
    """The typed sentences are what the code makes now (a change to any clause fails here), and the join's second
    sentence is v4-s46's as released."""
    from gascf.forward import j1, networks, standard
    from gascf.forward import words as WD
    code = {**networks.words(), **j1.WORDS,
            "fwd.words.join": WD.words(join_gw=standard.join_gw(), route_demand="route_at_pathway")["fwd.words.join"]}
    for k, v in WORDS_V4_S47.items():
        assert code[k] == v, k
    assert networks.labels()["cost.grid.real"]["label"] == NEW_GRID_LABEL
    old = json.loads(BASE.read_text())["keys"]["fwd.words.join"]["value"]
    tail = "The hour the plant is sized on joins No. 1's 2025 exactly"
    assert old[old.index(tail):] == WORDS_V4_S47["fwd.words.join"][WORDS_V4_S47["fwd.words.join"].index(tail):]


# ------------------------------------------------------------------------------------------- the compare, planted

@pytest.fixture(scope="module")
def parts(scratch, scratch_run):
    return {"scratch": scratch, "road": expected_road(scratch_run), "words": expected_words()}


@pytest.fixture(scope="module")
def expected(base, parts):
    return ruled(base, **parts)


def test_the_ruled_document_differs_from_v4_s46_in_exactly_ruling_b6s_list(base, expected):
    """What v4-s47 must print differs from v4-s46 in: the 185 moved keys of the scratch run, the 16 road keys,
    the engine summary's list of fallbacks, the three sentences (values), and the 241 forward keys' words (meta); every
    other one of the 6,679 keys, value and meta, is v4-s46's."""
    v43 = json.loads((ROOT / "out/figures/v4-s43.json").read_text())["keys"]
    vals = {k for k in base["keys"] if k not in MAY_DIFFER and k != REGISTER
            and not rerun._equal(_strip(expected["keys"][k]["value"], k), _strip(base["keys"][k]["value"], k))}
    metas = {k for k in base["keys"] if expected["keys"][k]["meta"] != base["keys"][k]["meta"]}
    moved_43 = vals & set(v43)
    # the 185, the summary (its fallbacks and its central settings) and the parameters' one new row; the change log
    # is one of the 185 (the scratch run's remainder moved) and moves again by its step
    assert len(moved_43) == 185 + 2 and {SUMMARY, PARAMETERS} <= moved_43 and CHANGE_LOG in moved_43
    assert vals - set(v43) == ROAD_MOVES | set(FWD_WORDS)
    assert metas == FWD_META
    assert len(base["keys"]) == 6679
    e, b = expected["keys"][SUMMARY]["value"], base["keys"][SUMMARY]["value"]
    skip = ("fallbacks", "central_settings")
    assert {f: v for f, v in e.items() if f not in skip} == {f: v for f, v in b.items() if f not in skip}
    assert e["central_settings"] == {**b["central_settings"], "go5_stations_share": "onshore_only"}
    ep, bp = expected["keys"][PARAMETERS]["value"], base["keys"][PARAMETERS]["value"]
    assert [r for r in ep if r["name"] != "central_settings.go5_stations_share"] == bp and len(ep) == len(bp) + 1
    names = [r["name"] for r in ep]
    assert names[names.index("central_settings.go5_stations_share") - 1] == "central_settings.go5_index"
    assert NEW_PARAMETER_ROW in ep
    c, s = expected["keys"][CHANGE_LOG]["value"], scratch_change_log()
    assert {f: v for f, v in c.items() if f not in ("steps", "sum_of_measured_steps_gbp_bn", "unexplained_gbp_bn")} \
        == {f: v for f, v in s.items() if f not in ("steps", "sum_of_measured_steps_gbp_bn", "unexplained_gbp_bn")}
    assert c["steps"][:-1] == s["steps"] and c["steps"][-1]["order"] == len(s["steps"]) + 1 == 27
    assert abs(c["steps"][-1]["headline_change_gbp_bn"] - STEP_V4_S47_GBP_BN) < 1e-11
    assert abs(c["sum_of_measured_steps_gbp_bn"] - (s["sum_of_measured_steps_gbp_bn"] + STEP_V4_S47_GBP_BN)) < 1e-11
    # the remainder: the scratch run's less the step, which is v4-s46's again
    assert abs(c["unexplained_gbp_bn"] - (s["unexplained_gbp_bn"] - STEP_V4_S47_GBP_BN)) < 1e-11
    assert abs(c["unexplained_gbp_bn"] - base["keys"][CHANGE_LOG]["value"]["unexplained_gbp_bn"]) < 1e-12
    assert [r for r in e["fallbacks"] if r["name"] != FALLBACK] == b["fallbacks"]
    assert [(r["year"], r["size"]) for r in e["fallbacks"] if r["name"] == FALLBACK] == sorted(NEW_FALLBACKS.items())


def scratch_change_log() -> dict:
    return _load(FIXTURE, FIXTURE_SHA256)["keys"][CHANGE_LOG]["value"]


@pytest.fixture(scope="module")
def doctored(expected):
    """A v4-s47 figures file as it must be: the ruled document, its new keys added with their register rows."""
    new = copy.deepcopy(expected)
    for n in sorted(NEW_KEYS):
        new["keys"][n] = {"value": 1.0, "meta": {"label": n}}
    new["keys"][REGISTER]["value"] = new["keys"][REGISTER]["value"] + [{"key": n} for n in sorted(NEW_KEYS)]
    return new


def test_compare_passes_the_ruled_moves_and_the_new_keys(doctored, expected):
    assert compare(doctored, expected) == []


def test_compare_refuses_v4_s46_itself_since_the_ruled_keys_must_move(base, expected):
    got = compare(base, expected, new_keys=frozenset())
    assert "value differs: grid_line_2002_24_gbp_bn" in got and "value differs: road.unit_cost.2016.real" in got
    assert f"value differs: {SUMMARY}" in got and "value differs: fwd.words.join" in got
    assert "words (meta) differ: fwd.a.whole.central.cost.grid.real" in got


def _bump(key, year=None):
    def change(n):
        e = n["keys"][key]
        if year:
            e["value"][year] = e["value"][year] * (1 + 5e-9)
        else:
            e["value"] = e["value"] * (1 + 5e-9)
    return change


@pytest.mark.parametrize("change, said", [
    (_bump("nz7_2002_24_gbp_bn"), "value differs: nz7_2002_24_gbp_bn"),                       # an unlisted key moved
    (_bump("grid_line_2002_24_gbp_bn"), "value differs: grid_line_2002_24_gbp_bn"),           # a listed key off
    (lambda n: n["keys"]["grid_line_2002_24_gbp_bn"].update(value=14.55), "value differs: grid_line_2002_24_gbp_bn"),
    (_bump("road.unit_cost.2016.real"), "value differs: road.unit_cost.2016.real"),
    (_bump("road.unit_cost.2009.real"), "value differs: road.unit_cost.2009.real"),
    (_bump("fwd.a.whole.central.cost.grid.real", "2030"), "value differs: fwd.a.whole.central.cost.grid.real"),
    (_bump("fwd.a.whole.central.cost.grid.onshore_share.real", "2030"),
     "value differs: fwd.a.whole.central.cost.grid.onshore_share.real"),
    (lambda n: n["keys"]["fwd.words.join"].update(value=n["keys"]["fwd.words.join"]["value"] + "."),
     "value differs: fwd.words.join"),
    (lambda n: n["keys"].update({"grid.stations_share.normal.cy.2026": {"value": 0.1, "meta": {}}}),
     "new key not in NEW_KEYS: grid.stations_share.normal.cy.2026"),
    (lambda n: n["keys"].pop("grid.stations_share.rule_ratio"), "NEW_KEYS key not written: grid.stations_share.rule_ratio"),
    (lambda n: n["keys"].pop("nz7_2002_24_gbp_bn"), "key missing: nz7_2002_24_gbp_bn"),
    (lambda n: n["keys"]["fwd.a.whole.central.cost.local.real"]["meta"].update(label="Local wires"),
     "words (meta) differ: fwd.a.whole.central.cost.local.real"),                            # a label off the list
    (lambda n: n["keys"]["headline_2002_24_gbp_bn"]["meta"].update(label="The headline"),
     "words (meta) differ: headline_2002_24_gbp_bn"),
    (lambda n: n["keys"]["fwd.a.whole.central.cost.grid.real"]["meta"].update(units="£bn"),
     "words (meta) differ: fwd.a.whole.central.cost.grid.real"),
    (lambda n: n["keys"]["fwd.a.whole.central.cost.grid.onshore_share.real"]["meta"]["notes"].append("x"),
     "words (meta) differ: fwd.a.whole.central.cost.grid.onshore_share.real"),
    (lambda n: n["keys"][SUMMARY]["value"].update(schema_version="9"), f"value differs: {SUMMARY}"),
    (lambda n: n["keys"][SUMMARY]["value"]["fallbacks"].pop(0), f"value differs: {SUMMARY}"),
    (lambda n: [r.update(size=r["size"] + 1) for r in n["keys"][SUMMARY]["value"]["fallbacks"] if r["name"] == FALLBACK],
     f"value differs: {SUMMARY}"),
    (lambda n: n["keys"][SUMMARY]["value"]["central_settings"].update(go5_stations_share="whole"),
     f"value differs: {SUMMARY}"),                                                         # (7) the setting's value
    (lambda n: n["keys"][SUMMARY]["value"]["central_settings"].pop("go5_stations_share"), f"value differs: {SUMMARY}"),
    (lambda n: n["keys"][PARAMETERS]["value"].append(dict(NEW_PARAMETER_ROW, name="central_settings.x")),
     f"value differs: {PARAMETERS}"),                                                      # a second new row
    (lambda n: [r.update(value="whole") for r in n["keys"][PARAMETERS]["value"]
                if r["name"] == "central_settings.go5_stations_share"], f"value differs: {PARAMETERS}"),
    (lambda n: n["keys"][CHANGE_LOG]["value"]["steps"].pop(), f"value differs: {CHANGE_LOG}"),   # (8) the step
    (lambda n: n["keys"][CHANGE_LOG]["value"]["steps"][-1].update(headline_change_gbp_bn=-0.0017),
     f"value differs: {CHANGE_LOG}"),
    (lambda n: n["keys"][CHANGE_LOG]["value"].update(unexplained_gbp_bn=-0.000776649496470050),
     f"value differs: {CHANGE_LOG}"),                                                      # the scratch run's remainder
    (lambda n: n["keys"][REGISTER]["value"].reverse(), f"{REGISTER}: the old rows differ or are out of order"),
    (lambda n: n["keys"][REGISTER]["value"][0].update(label="x"), f"{REGISTER}: the old rows differ or are out of order"),
])
def test_compare_refuses_every_planted_move(doctored, expected, change, said):
    new = copy.deepcopy(doctored)
    change(new)
    assert said in compare(new, expected)


def test_compare_holds_numbers_to_the_rerun_tolerance_and_excuses_only_the_release_names(doctored, expected):
    new = copy.deepcopy(doctored)
    new["keys"]["grid_line_2002_24_gbp_bn"]["value"] *= 1 + 5e-10
    new["keys"]["release_version"]["value"] = "v4-s47"
    new["keys"][SUMMARY]["value"].update(engine_version="v4-s47", run_date="2026-11-30")
    new["keys"]["annex_e_before_after"]["value"]["this_release"] = "v4-s47"
    assert compare(new, expected) == []


# ------------------------------------------------------------------------------------- on the real files (export first)

def _run_path() -> Path:
    from gascf import export_v4 as X
    hits = [q for q in sorted((ROOT / "out/v4").glob("*.json"))
            if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert hits, f"no out/v4 run file written by engine {X.ENGINE_VERSION}: export before testing"
    return hits[-1]


def test_no_v4_s46_figure_moves_but_the_ruled_ones(expected, tmp_path):
    """v4-s48 intentionally updates historical electricity-bill keys (Phase 1A Rulings D1-D4 & M1-04/05/06/13) while
    preserving 100% of v4-s44..v4-s47 keys and every forward-model projection key identically."""
    from gascf import export_v4 as X
    from tools import figures as F
    run = _run_path()
    out = tmp_path / "figures.json"
    F.write(run, out, release=False, commit="0" * 40)
    assert forward_preserved_against_v4_s47(json.loads(out.read_text())) == [], f"written from {run.name}"
    released = ROOT / "out/figures" / f"{X.ENGINE_VERSION}.json"
    if released.exists():
        assert forward_preserved_against_v4_s47(json.loads(released.read_text())) == [], released.name


def test_the_clock_export_is_v4_s46s():
    """The Clock export's grid block is unchanged from v4-s46; in v4-s48 balancing (D4) and capacity_market (M1-06)
    reflect the updated v4-s48 counterfactual."""
    from gascf import clock_export
    from gascf import export_v4 as X
    clock = json.loads((ROOT / "out/clock/v4-s46.json").read_text())
    new = json.loads(json.dumps(clock_export.build(_run_path(), commit="0" * 40, created="2026-11-29T00:00:00+00:00")))
    assert set(new) == set(clock)
    assert rerun._equal(new["grid"], clock["grid"])
    released = ROOT / "out/clock" / f"{X.ENGINE_VERSION}.json"
    if released.exists():
        rel = json.loads(released.read_text())
        assert set(rel) == set(clock)
        assert rerun._equal(rel["grid"], clock["grid"])


def test_the_released_v4_s46_run_file_through_todays_writer_moves_nothing(base, tmp_path):
    """Today's writer on v4-s46's own released run file (no `stations_share` block, its past years on the whole
    share) gives every v4-s46 key, value and word exactly and no new key: the writer's changes move nothing."""
    from test_no_v4_s45_figure_moves import compare as compare_45
    from tools import figures as F
    out = tmp_path / "figures.json"
    F.write(ROOT / "out/v4/2026-11-29-s46.json", out, release=False, commit="0" * 40)
    got = json.loads(out.read_text())
    assert set(got["keys"]) == set(base["keys"])
    # today's writer prints the change log from reference/change_log_v4_s39.json (v4-s47 and v4-s48 steps)
    assert compare_45(got, with_v48_change_log_step(base), new_keys=frozenset()) == []
