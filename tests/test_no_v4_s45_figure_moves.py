"""No figure of v4-s45 moves (aios-harness#310; the conductor's ruling F6): every release from v4-s46 on must pass this
against out/figures/v4-s45.json.

Every v4-s45 key, the forward model's `fwd.*` keys among them, is in the new figures file with the same value and the
same words (meta: label, notes, units, status, ticket ...), and the only new keys are NEW_KEYS below, by exact name:
no family is excused. "The same value" is the rerun's tolerance (gascf.rerun.REL_TOL, relative 1e-9). Allowed to
differ, each with its reason (MAY_DIFFER, PARTS_MAY_DIFFER, as v4-s43's own test has them): the keys that name the
release, its commit or its test-suite record, and the figure register, which gains one row per new key, every old
row unchanged and in order. The Clock export is v4-s45's apart from the fields that name the run and the release
(CLOCK_MAY_DIFFER).

The new figures file is written by the release path's writer (tools.figures.write) from the run file the engine
writes now (out/v4, meta.engine_version == export_v4.ENGINE_VERSION), and once it is released, the released
out/figures/<version>.json is checked too. A run file is needed: export before testing.
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gascf import rerun  # noqa: E402
from gascf.forward import runs as R  # noqa: E402

BASE = ROOT / "out/figures/v4-s45.json"
BASE_CLOCK = ROOT / "out/clock/v4-s45.json"
REGISTER = "annex_a_figure_register"

_RUNS = [f"{r}.{c}.{s}" for r, c, s in R.run_list()]
_RS = sorted({f"{r}.{s}" for r, _, s in R.run_list()})

# The keys added since v4-s45, by exact name. A later release that adds keys adds them here, on purpose.
NEW_KEYS = frozenset(
    [f"fwd.{n}.cost.grid.onshore_share.real" for n in _RUNS]                      # v4-s46: 50
    + [f"fwd.{n}.cost.total.onshore_share.real" for n in _RUNS]                   # v4-s46: 50
    + [f"fwd.{n}.after2050.onshore_share.real" for n in _RUNS]                    # v4-s46: 50
    + [f"fwd.{x}.things.{p}.onshore_share.real" for x in _RS for p in ("all", "heat", "road", "rest")]   # 40
    + ["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]                   # v4-s46: 1
    + [f"fwd.check.stations_share_2025.{k}" for k in ("whole", "onshore_only", "owners_only",
                                                       "onshore_local_only", "same_pounds")]      # v4-s46: 5
    + ["fwd.words.networks.grid_onshore_share"])                                  # v4-s46: 1

MAY_DIFFER = {
    "release_version": "names the release",
    "release_commit": "names the commit the release suite ran at",
    "release.test_suite.commit": "names the commit the release suite ran at",
    "release.test_suite.started_utc": "the time the release suite started",
    "test_suite_pass_count": "the release's own test count: the suite grows with each release",
    "test_suite_total": "the release's own test count: the suite grows with each release",
}
PARTS_MAY_DIFFER = {
    "annex_c_engine_summary": {"engine_version": "names the release", "run_date": "the day the run was made"},
    "annex_e_before_after": {"this_release": "names the release"},
}
CLOCK_MAY_DIFFER = {
    "run_file": "names the run file", "run_sha256": "the run file's fingerprint", "run_date": "the day of the run",
    "run_commit": "the commit the run was made at", "commit": "the commit the export was made at",
    "created": "the time the export was made", "engine_version": "names the release",
}


def compare(new: dict, base: dict, new_keys=NEW_KEYS) -> list[str]:
    """Every reason `new` fails to hold v4-s45's figures unchanged (empty = it holds them)."""
    out = []
    nk, bk = set(new["keys"]), set(base["keys"])
    out += [f"v4-s45 key missing: {k}" for k in sorted(bk - nk)]
    out += [f"new key not in NEW_KEYS: {k}" for k in sorted(nk - bk - new_keys)]
    out += [f"NEW_KEYS key not written: {k}" for k in sorted(new_keys - nk)]
    for k in sorted(bk & nk):
        if k in MAY_DIFFER:
            continue
        a, b = new["keys"][k], base["keys"][k]
        if a.get("meta") != b.get("meta"):
            out.append(f"words (meta) differ: {k}")
        av, bv = a.get("value"), b.get("value")
        if k == REGISTER:
            old = [r for r in av if r.get("key") in bk]
            if old != bv:
                out.append(f"{REGISTER}: the v4-s45 rows differ or are out of order")
            extra = sorted(r.get("key") for r in av if r.get("key") not in bk)
            if extra != sorted(nk - bk):
                out.append(f"{REGISTER}: added rows {extra[:3]}... are not the new keys")
            continue
        if k in PARTS_MAY_DIFFER and isinstance(av, dict) and isinstance(bv, dict):
            av = {f: v for f, v in av.items() if f not in PARTS_MAY_DIFFER[k]}
            bv = {f: v for f, v in bv.items() if f not in PARTS_MAY_DIFFER[k]}
        if not rerun._equal(av, bv):
            out.append(f"value differs: {k}")
    return out


def compare_clock(new: dict, base: dict) -> list[str]:
    """Every reason a Clock export differs from v4-s45's beyond the fields that name the run and the release."""
    out = []
    if set(new) != set(base):
        out.append(f"Clock export blocks differ: {sorted(set(new) ^ set(base))}")
    for blk in sorted(set(new) & set(base)):
        a, b = new[blk], base[blk]
        if blk == "meta":
            a = {f: v for f, v in a.items() if f not in CLOCK_MAY_DIFFER}
            b = {f: v for f, v in b.items() if f not in CLOCK_MAY_DIFFER}
        if not rerun._equal(a, b):
            out.append(f"Clock export differs: {blk}")
    return out


@pytest.fixture(scope="module")
def base():
    return json.loads(BASE.read_text())


@pytest.fixture(scope="module")
def doctored(base):
    """v4-s45's figures with the new keys added (made-up values) and their register rows."""
    new = copy.deepcopy(base)
    for k in sorted(NEW_KEYS):
        new["keys"][k] = {"value": 1.0, "meta": {"label": k}}
    new["keys"][REGISTER]["value"] = new["keys"][REGISTER]["value"] + [{"key": k} for k in sorted(NEW_KEYS)]
    return new


def test_the_new_keys_are_counted_and_typed_twice_alike():
    """197 keys: 50 grids, 50 totals, 50 costs after 2050, 40 things, the 2025 base, five shares and one sentence;
    the same names as tests/test_fwd_keys.py types them, and the count the CHANGELOG's v4-s46 entry gives."""
    from test_fwd_keys import sibling_names
    assert len(NEW_KEYS) == 197
    assert NEW_KEYS == frozenset(sibling_names())
    t = (ROOT / "CHANGELOG.md").read_text()
    assert "Adds 197 keys" in t[t.index("## v4-s46"):t.index("## v4-s45")]


def test_compare_passes_v4_s45_plus_the_listed_keys(doctored, base):
    assert compare(doctored, base) == []


def _moved(key: str, year: str = "2030"):
    def change(n):
        v = n["keys"][key]["value"]
        n["keys"][key]["value"] = {**v, year: v[year] * (1 + 5e-9)}
    return change


@pytest.mark.parametrize("change, said", [
    (_moved("fwd.a.whole.central.cost.grid.real"), "value differs: fwd.a.whole.central.cost.grid.real"),
    (_moved("fwd.a.whole.central.cost.total.real"), "value differs: fwd.a.whole.central.cost.total.real"),
    (_moved("fwd.a.central.things.all.real", "2050"), "value differs: fwd.a.central.things.all.real"),
    (lambda n: n["keys"]["fwd.a.whole.central.cost.grid.real"]["meta"].update(label="The grid"),
     "words (meta) differ: fwd.a.whole.central.cost.grid.real"),
    (lambda n: n["keys"]["fwd.a.whole.central.cost.grid.real"]["meta"].update(ticket="aios-harness#310"),
     "words (meta) differ: fwd.a.whole.central.cost.grid.real"),
    (lambda n: n["keys"]["fwd.words.networks.grid"].update(value=n["keys"]["fwd.words.networks.grid"]["value"] + "."),
     "value differs: fwd.words.networks.grid"),
    (lambda n: n["keys"].update({"fwd.a.whole.central.cost.grid.other_share.real": {"value": 1.0, "meta": {}}}),
     "new key not in NEW_KEYS: fwd.a.whole.central.cost.grid.other_share.real"),
    (lambda n: n["keys"].pop("fwd.check.networks_base_2025.grid_gbp_m"),
     "v4-s45 key missing: fwd.check.networks_base_2025.grid_gbp_m"),
    (lambda n: n["keys"].pop("fwd.a.central.things.all.onshore_share.real"),
     "NEW_KEYS key not written: fwd.a.central.things.all.onshore_share.real"),
    (lambda n: n["keys"][REGISTER]["value"].reverse(), f"{REGISTER}: the v4-s45 rows differ or are out of order"),
])
def test_compare_refuses_a_moved_figure_a_changed_word_or_an_unlisted_key(doctored, base, change, said):
    new = copy.deepcopy(doctored)
    change(new)
    assert said in compare(new, base)


def test_compare_holds_numbers_to_the_rerun_tolerance(doctored, base):
    new = copy.deepcopy(doctored)
    v = new["keys"]["fwd.a.whole.central.cost.grid.real"]["value"]
    new["keys"]["fwd.a.whole.central.cost.grid.real"]["value"] = {y: x * (1 + 5e-10) for y, x in v.items()}
    assert compare(new, base) == []


def test_the_fields_that_name_the_release_may_differ_and_nothing_else(doctored, base):
    new = copy.deepcopy(doctored)
    new["keys"]["release_version"]["value"] = "v4-s46"
    new["keys"]["annex_c_engine_summary"]["value"].update(engine_version="v4-s46", run_date="2026-11-30")
    new["keys"]["annex_e_before_after"]["value"]["this_release"] = "v4-s46"
    assert compare(new, base) == []
    new["keys"]["annex_c_engine_summary"]["value"]["schema_version"] = "9"
    assert compare(new, base) == ["value differs: annex_c_engine_summary"]


@pytest.fixture(scope="module")
def clock():
    return json.loads(BASE_CLOCK.read_text())


def test_the_clock_compare_allows_only_the_names_of_the_run_and_release(clock):
    new = copy.deepcopy(clock)
    new["meta"].update(engine_version="v4-s46", run_file="out/v4/x.json", run_sha256="0" * 64, commit="1" * 40,
                       run_commit="1" * 40, run_date="2026-11-30", created="2026-11-30T00:00:00+00:00")
    assert compare_clock(new, clock) == []
    new["grid"]["years"]["2025"]["central_gbp"] += 1000.0          # 4e-7 of it: beyond the rerun tolerance
    assert compare_clock(new, clock) == ["Clock export differs: grid"]
    del new["grid"]
    assert "Clock export blocks differ: ['grid']" in compare_clock(new, clock)


# ------------------------------------------------------------------------------- on the real files (export first)

def _run_path() -> Path:
    from gascf import export_v4 as X
    hits = [q for q in sorted((ROOT / "out/v4").glob("*.json"))
            if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert hits, f"no out/v4 run file written by engine {X.ENGINE_VERSION}: export before testing"
    return hits[-1]


def held(new: dict, base: dict) -> list[str]:
    """v4-s47: every reason `new` fails to be v4-s45's figures with exactly ruling B6's moves (see below)."""
    from test_no_v4_s46_figure_moves import NEW_KEYS as NEW_47, compare as compare_47, expected_road, expected_words, \
        ruled, FIXTURE, FIXTURE_SHA256, FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    want = ruled(base, _load(FIXTURE, FIXTURE_SHA256)["keys"], expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256)),
                 expected_words())
    return compare_47(new, want, new_keys=NEW_KEYS | NEW_47)


def test_held_passes_a_figures_file_with_exactly_the_ruled_moves_and_refuses_another(base):
    """On the document v4-s47 must print (tests/test_no_v4_s46_figure_moves.py's): it passes; an unlisted key moved, a
    listed one off its value, a forward value or an unlisted forward word moved, fail."""
    from test_no_v4_s46_figure_moves import NEW_KEYS as NEW_47, expected_road, expected_words, ruled, FIXTURE, \
        FIXTURE_SHA256, FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    v46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())
    good = ruled(v46, _load(FIXTURE, FIXTURE_SHA256)["keys"], expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256)),
                 expected_words())
    for n in sorted(NEW_47):
        good["keys"][n] = {"value": 1.0, "meta": {"label": n}}
    good["keys"][REGISTER]["value"] = good["keys"][REGISTER]["value"] + [{"key": n} for n in sorted(NEW_47)]
    assert held(good, base) == []
    for k in ("nz7_2002_24_gbp_bn", "grid_line_2002_24_gbp_bn", "road.unit_cost.2016.real"):
        bad = copy.deepcopy(good)
        bad["keys"][k]["value"] *= 1 + 5e-9
        assert held(bad, base) == [f"value differs: {k}"]
    bad = copy.deepcopy(good)
    _moved("fwd.a.whole.central.cost.grid.real")(bad)
    assert held(bad, base) == ["value differs: fwd.a.whole.central.cost.grid.real"]
    bad = copy.deepcopy(good)
    bad["keys"]["fwd.a.whole.central.cost.local.real"]["meta"]["label"] = "x"
    assert held(bad, base) == ["words (meta) differ: fwd.a.whole.central.cost.local.real"]


def test_no_v4_s45_figure_moves(base, tmp_path):
    """v4-s48 preserves every v4-s45..v4-s47 key and keeps every forward-model projection key identical to v4-s47."""
    from gascf import export_v4 as X
    from test_no_v4_s46_figure_moves import forward_preserved_against_v4_s47
    from tools import figures as F
    run = _run_path()
    out = tmp_path / "figures.json"
    F.write(run, out, release=False, commit="0" * 40)
    assert forward_preserved_against_v4_s47(json.loads(out.read_text())) == [], f"written from {run.name}"
    released = ROOT / "out/figures" / f"{X.ENGINE_VERSION}.json"
    if released.exists():
        assert forward_preserved_against_v4_s47(json.loads(released.read_text())) == [], released.name


def test_the_clock_export_is_v4_s45s(clock):
    """The Clock export's grid block is unchanged from v4-s45; balancing and capacity_market reflect v4-s48."""
    from gascf import clock_export
    from gascf import export_v4 as X
    new = json.loads(json.dumps(clock_export.build(_run_path(), commit="0" * 40, created="2026-11-29T00:00:00+00:00")))
    assert set(new) == set(clock)
    assert rerun._equal(new["grid"], clock["grid"])
    released = ROOT / "out/clock" / f"{X.ENGINE_VERSION}.json"
    if released.exists():
        rel = json.loads(released.read_text())
        assert set(rel) == set(clock)
        assert rerun._equal(rel["grid"], clock["grid"])


def test_the_released_v4_s45_run_file_through_todays_writer_moves_nothing(base, tmp_path):
    """The figures written today from v4-s45's own released run file (whose block has no siblings) hold every v4-s45
    key, value and word unchanged, and lack exactly the new keys: the writer's changes add keys and move none."""
    from tools import figures as F
    out = tmp_path / "figures.json"
    F.write(ROOT / "out/v4/2026-11-24-s45.json", out, release=False, commit="0" * 40)
    # today's writer prints the change log from reference/change_log_v4_s39.json (v4-s47 and v4-s48 steps)
    from test_no_v4_s46_figure_moves import with_v48_change_log_step
    got = compare(json.loads(out.read_text()), with_v48_change_log_step(base))
    assert sorted(got) == sorted(f"NEW_KEYS key not written: {k}" for k in NEW_KEYS)


def test_the_engine_is_v4_s47_and_its_line_keeps_the_earlier_releases():
    """v4-s49 (Consolidated Hardening Pass on v4-s48): preserves all v4-s44..v4-s48 forward/grid/EESoP keys."""
    from gascf import export_v4 as X
    assert X.ENGINE_VERSION == "v4-s49"
    line = next(ln for ln in (ROOT / "src/gascf/export_v4.py").read_text().splitlines()
                if ln.startswith("ENGINE_VERSION = "))
    assert line.startswith('ENGINE_VERSION = "v4-s49"')
    assert "v4-s44..v4-s48 forward/grid/EESoP keys" in line
