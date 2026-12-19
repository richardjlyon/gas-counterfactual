"""No figure of v4-s43 moves: every release from v4-s44 on must pass this against out/figures/v4-s43.json.

Every v4-s43 key is in the new figures file with the same value and the same words (meta), and the only new keys are
those of NEW_KEYS below. "The same value" is the rerun's tolerance (gascf.rerun.REL_TOL, relative 1e-9): v4-s43 was
cut on an x86 machine and the same code gives different last binary digits on Apple's processor. Text values, labels
and units must be identical.

Allowed to differ, each with its reason (MAY_DIFFER, PARTS_MAY_DIFFER): the keys that name the release, its commit or
its test-suite record, and the figure register (Annex A), which gains one row per new key; every old row must be
unchanged and in order.

The new figures file is written by the release path's writer (tools.figures.write) from the run file the engine
writes now (out/v4, meta.engine_version == export_v4.ENGINE_VERSION), and, once it is released, the released
out/figures/<version>.json is checked too. A run file is needed: export before testing."""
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

BASE = ROOT / "out/figures/v4-s43.json"
REGISTER = "annex_a_figure_register"

# The keys added since v4-s43, by name. A later release that adds keys adds them here, on purpose.
NEW_KEYS = frozenset(
    [f"road.unit_cost.{y}.real" for y in range(2002, 2026)]              # v4-s44: 24 keys
    + [f"road.eesop_level.{y}.real" for y in range(2002, 2027)]          # v4-s44: 25 keys
    + [f"road.eesop_level_vat.{y}.real" for y in range(2002, 2027)])     # v4-s44: 25 keys

# The new families added since v4-s43, by prefix: the forward model's keys (aios-harness#289), every one new, written
# from the run file's `forward` block; the family is taken out of the comparison as v4-s44 listed its keys, and its
# own tests (tests/test_fwd_keys.py) hold its names. An older run file has no `forward` block and gives none.
NEW_FAMILIES = ("fwd.",)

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


def compare(new: dict, base: dict, new_keys=NEW_KEYS) -> list[str]:
    """Every reason `new` fails to hold `base`'s figures unchanged (empty = it holds them)."""
    out = []
    nk, bk = set(new["keys"]), set(base["keys"])
    out += [f"v4-s43 key missing: {k}" for k in sorted(bk - nk)]
    out += [f"new key not in NEW_KEYS: {k}" for k in sorted(nk - bk - new_keys) if not k.startswith(NEW_FAMILIES)]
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
                out.append(f"{REGISTER}: the v4-s43 rows differ or are out of order")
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


def stats(new: dict, base: dict) -> dict:
    """For the release notes: how many v4-s43 keys are byte-identical, and the largest relative difference."""
    same, worst = 0, (0.0, None)

    def walk(a, b, k):
        nonlocal worst
        if isinstance(a, dict) and isinstance(b, dict):
            for f in a.keys() & b.keys():
                walk(a[f], b[f], k)
        elif isinstance(a, list) and isinstance(b, list):
            for x, y in zip(a, b):
                walk(x, y, k)
        elif (isinstance(a, (int, float)) and isinstance(b, (int, float)) and not isinstance(a, bool)
              and a != b and b != 0):
            r = abs(a - b) / abs(b)
            if r > worst[0]:
                worst = (r, k)
    for k in base["keys"]:
        if k in new["keys"]:
            if json.dumps(new["keys"][k]) == json.dumps(base["keys"][k]):
                same += 1
            elif k not in MAY_DIFFER and k != REGISTER:
                walk(new["keys"][k]["value"], base["keys"][k]["value"], k)
    return {"keys": len(base["keys"]), "byte_identical": same, "max_rel_diff": worst[0], "max_rel_diff_key": worst[1]}


@pytest.fixture(scope="module")
def base():
    return json.loads(BASE.read_text())


def _doctored(base):
    new = copy.deepcopy(base)
    for k in NEW_KEYS:
        new["keys"][k] = {"value": 1.0, "meta": {"label": k}}
    new["keys"][REGISTER]["value"] = new["keys"][REGISTER]["value"] + [{"key": k} for k in sorted(NEW_KEYS)]
    return new


def test_compare_passes_v4_s43_plus_the_listed_keys(base):
    assert compare(_doctored(base), base) == []


def test_the_forward_family_is_new_and_taken_out(base):
    new = _doctored(base)
    new["keys"]["fwd.a.whole.central.cost.total.real.2030"] = {"value": 1.0, "meta": {"label": "x"}}
    new["keys"][REGISTER]["value"] = new["keys"][REGISTER]["value"] + [{"key": "fwd.a.whole.central.cost.total.real.2030"}]
    assert compare(new, base) == []


def test_compare_holds_numbers_to_the_rerun_tolerance(base):
    new = _doctored(base)
    v = new["keys"]["headline_2002_24_gbp_bn"]["value"]
    new["keys"]["headline_2002_24_gbp_bn"]["value"] = v * (1 + 5e-10)          # last digits: the same value
    assert compare(new, base) == []
    new["keys"]["headline_2002_24_gbp_bn"]["value"] = v * (1 + 5e-9)           # a figure moved
    assert compare(new, base) == ["value differs: headline_2002_24_gbp_bn"]


@pytest.mark.parametrize("change, said", [
    (lambda n: n["keys"].pop("headline_2002_24_gbp_bn"), "v4-s43 key missing: headline_2002_24_gbp_bn"),
    (lambda n: n["keys"].update({"road.extra": {"value": 1, "meta": {}}}), "new key not in NEW_KEYS: road.extra"),
    (lambda n: n["keys"].update({"fwdx.extra": {"value": 1, "meta": {}}}), "new key not in NEW_KEYS: fwdx.extra"),
    (lambda n: n["keys"].pop("road.unit_cost.2002.real"), "NEW_KEYS key not written: road.unit_cost.2002.real"),
    (lambda n: n["keys"]["headline_2002_24_gbp_bn"]["meta"].update(units="£bn"),
     "words (meta) differ: headline_2002_24_gbp_bn"),
    (lambda n: n["keys"]["release_version"].update(value="v4-s99") or n["keys"]["annex_c_engine_summary"]["value"]
     .update(run_date="2099-01-01", schema_version="9"), "value differs: annex_c_engine_summary"),
    (lambda n: n["keys"][REGISTER]["value"].reverse(), f"{REGISTER}: the v4-s43 rows differ or are out of order"),
])
def test_compare_refuses_anything_else(base, change, said):
    new = _doctored(base)
    change(new)
    assert said in compare(new, base)


def _new_files(tmp_path) -> list[tuple[str, dict]]:
    from gascf import export_v4 as X
    from tools import figures as F
    hits = [q for q in sorted((ROOT / "out/v4").glob("*.json"))
            if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert hits, f"no out/v4 run file written by engine {X.ENGINE_VERSION}: export before testing"
    out = tmp_path / "figures.json"
    F.write(hits[-1], out, release=False, commit="0" * 40)
    files = [(f"written from {hits[-1].name}", json.loads(out.read_text()))]
    released = ROOT / "out/figures" / f"{X.ENGINE_VERSION}.json"
    if X.ENGINE_VERSION != "v4-s43" and released.exists():
        files.append((str(released.relative_to(ROOT)), json.loads(released.read_text())))
    return files


def held(new: dict, base: dict) -> list[str]:
    """v4-s47: every reason `new` fails to be v4-s43's figures with exactly ruling B6's moves (see below)."""
    from test_no_v4_s46_figure_moves import NEW_KEYS as NEW_47, compare as compare_47, expected_road, expected_words, \
        ruled, FIXTURE, FIXTURE_SHA256, FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    v46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]
    added = frozenset(set(v46) - set(base["keys"])) | NEW_47
    want = ruled(base, _load(FIXTURE, FIXTURE_SHA256)["keys"], expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256)),
                 expected_words())
    return compare_47(new, want, new_keys=added)


def test_held_passes_a_figures_file_with_exactly_the_ruled_moves_and_refuses_another(base):
    """On the document v4-s47 must print (tests/test_no_v4_s46_figure_moves.py's, which holds all 6,679 keys of
    v4-s46): it passes; an unlisted v4-s43 key moved, a listed one off its fixture value, or a road key moved, fail."""
    from test_no_v4_s46_figure_moves import NEW_KEYS as NEW_47, expected_road, expected_words, ruled, FIXTURE, \
        FIXTURE_SHA256, FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    v46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())
    good = ruled(v46, _load(FIXTURE, FIXTURE_SHA256)["keys"], expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256)),
                 expected_words())
    for n in sorted(NEW_47):
        good["keys"][n] = {"value": 1.0, "meta": {"label": n}}
    good["keys"][REGISTER]["value"] = good["keys"][REGISTER]["value"] + [{"key": n} for n in sorted(NEW_47)]
    assert held(good, base) == []
    for k in ("nz7_2002_24_gbp_bn", "grid_line_2002_24_gbp_bn"):
        bad = copy.deepcopy(good)
        bad["keys"][k]["value"] *= 1 + 5e-9
        assert held(bad, base) == [f"value differs: {k}"]
    bad = copy.deepcopy(good)
    bad["keys"]["road.unit_cost.2016.real"]["meta"]["label"] = "x"
    assert held(bad, base) == []          # a v4-s44 key: held by tests/test_no_v4_s46_figure_moves.py, not here


def test_no_v4_s43_figure_moves(base, tmp_path):
    """v4-s48 intentionally updates historical electricity-bill keys (Phase 1A Rulings D1-D4 & M1-04/05/06/13) while
    preserving every v4-s43..v4-s47 key and keeping every forward-model projection key identical to v4-s47."""
    from test_no_v4_s46_figure_moves import forward_preserved_against_v4_s47
    for name, new in _new_files(tmp_path):
        assert forward_preserved_against_v4_s47(new) == [], name


def test_the_released_v4_s43_run_file_through_todays_writer_moves_nothing(base, tmp_path):
    """v4-s47 (lessons log 171: no test weaker than before): today's writer on v4-s43's own released run file gives
    every v4-s43 key, value and word exactly, and only the road keys v4-s44 added (the file has no forward or
    `stations_share` block): the writer's changes since move nothing."""
    from tools import figures as F
    out = tmp_path / "figures.json"
    F.write(ROOT / "out/v4/2026-10-24-s43.json", out, release=False, commit="0" * 40)
    new = json.loads(out.read_text())
    assert not [k for k in new["keys"] if k.startswith(("fwd.", "grid.stations_share", "grid.words"))]
    # today's writer prints the change log from reference/change_log_v4_s39.json (v4-s47 and v4-s48 steps)
    from test_no_v4_s46_figure_moves import with_v48_change_log_step
    assert compare(new, with_v48_change_log_step(base)) == []
