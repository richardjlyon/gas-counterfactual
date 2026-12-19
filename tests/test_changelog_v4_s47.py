"""v4-s47's CHANGELOG entry (aios-harness#311): it heads the CHANGELOG, the forward notes go below its own marker, and
every figure it types is held to its key (lessons log 8): each "before" to the released v4-s46 figures file, each
"after" to the value the release must print (tests/test_no_v4_s46_figure_moves.py: the scratch run's fixture, the road
keys by their rule on its run file; the real run is held to the same by that test), the weak points' and the 75%
rule's figures to the `stations_share` block, the counts to the lists. Words fit for an outside reader: no ruling,
ticket or decision number and no name.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))

V46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]
LINE = re.compile(r"^- `([\w.]+)`: (-?)£([\d,]+(?:\.\d+)?)(bn)? to (-?)£([\d,]+(?:\.\d+)?)(bn)?", re.M)


def _entry() -> str:
    t = (ROOT / "CHANGELOG.md").read_text()
    return t[t.index("## v4-s47"):t.index("## v4-s46")]


def _text() -> str:
    from tools import forward_notes as N
    e = _entry()
    return " ".join(e[:e.index(N.START)].split())


@pytest.fixture(scope="module")
def after():
    from test_no_v4_s46_figure_moves import FIXTURE, FIXTURE_RUN, FIXTURE_RUN_SHA256, FIXTURE_SHA256, _load, \
        expected_road
    k = {n: e["value"] for n, e in _load(FIXTURE, FIXTURE_SHA256)["keys"].items()}
    return {**k, **expected_road(_load(FIXTURE_RUN, FIXTURE_RUN_SHA256))}


def test_the_v4_s47_entry_heads_the_changelog_and_the_notes_go_below_its_marker():
    from tools import forward_notes as N
    t = (ROOT / "CHANGELOG.md").read_text()
    heads = [ln for ln in t.splitlines() if ln.startswith("## ")]
    assert heads[0].startswith("## v4-s49 (19 Dec 2026;")
    assert heads[1].startswith("## v4-s48 (18 Dec 2026;")
    assert heads[2].startswith("## v4-s47 (29 Nov 2026; a correction to the past years") and "figures move" in heads[2]
    assert heads[3].startswith("## v4-s46")
    assert N.START == "<!-- v4-s47 notes: made by tools/forward_notes.py, do not edit by hand -->"
    assert N.END == "<!-- v4-s47 notes end -->"
    assert t.index("## v4-s49") < t.index("## v4-s48") < t.index("## v4-s47") < t.index(N.START) < t.index(N.END) < t.index("## v4-s46")


def test_every_figure_line_is_its_keys_before_and_after(after):
    lines = LINE.findall(_entry())
    assert len(lines) == 10
    for key, s1, a, _, s2, b, _ in lines:
        for sign, printed, v in ((s1, a, V46[key]["value"]), (s2, b, after[key])):
            dp = len(printed.split(".")[1]) if "." in printed else 0
            assert f"{sign}{printed}" == f"{v:,.{dp}f}".replace(",", "") or f"{sign}{printed}" == f"{v:,.{dp}f}", \
                (key, printed, v)


def test_the_other_figures_are_read_from_their_keys(after):
    t = _text()
    gs = lambda k: k["dup_cost_gen_share_bsuos_gbp_bn"] + k["dup_cost_gen_share_tnuos_gbp_bn"]  # noqa: E731
    v46 = {n: e["value"] for n, e in V46.items()}
    assert (f"from £{gs(v46):.2f}bn to £{gs(after):.2f}bn" in t
            and f"unchanged at £{after['dup_cost_gen_share_bsuos_gbp_bn']:.2f}bn" in t)
    step = V46["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]["value"] \
        - V46["fwd.check.networks_base_2025.grid_gbp_m"]["value"]
    assert t.count(f"£{step:,.1f}m") == 3
    # the cost of power as first published and the step to it as now corrected: v4-s43's released 2025 GO1 + GO1k
    # and the scratch run's (the candidate's past years), in 2024 prices by the forward base's rule
    from gascf.forward import money, run_s43
    from test_no_v4_s46_figure_moves import FIXTURE_RUN, FIXTURE_RUN_SHA256, _load
    s43 = run_s43.gasonly_lines(2025)
    first = money.s43_cash_2025_to_2024(s43["GO1"]["national_gbp_m_nominal"] + s43["GO1k"]["national_gbp_m_nominal"])
    g = {ln["id"]: ln["national_gbp_m_nominal"] for ln in _load(FIXTURE_RUN, FIXTURE_RUN_SHA256)["bills"]["2025"]["gasonly"]}
    now = money.s43_cash_2025_to_2024(g["GO1"] + g["GO1k"])
    assert f"as first published, £{first:,.1f}m in 2024 prices" in t and f"£{first - now:,.1f}m lower" in t
    assert "(each to the value of a trial run of the same correction made on v4-s43's code)" in t
    assert "every one to the value of a run made in the same way" not in t
    assert "five sentences (`fwd.words.networks.grid`, `fwd.words.join`, `fwd.words.networks.grid_onshore_share`, " \
           "`fwd.words.join.j1.result`, `fwd.words.join.j3`)" in t
    from test_no_v4_s46_figure_moves import FWD_META, NEW_KEYS, ROAD_MOVES
    assert "185 of the 683 keys" in t and f"the {len(ROAD_MOVES)} unit costs of 2010 to 2025" in t
    assert f"**New keys ({len(NEW_KEYS)}).**" in t
    assert "the label of the 50 grid keys" in t and "the notes of the 190 keys" in t and len(FWD_META) == 50 + 190 + 1


def test_the_rule_and_the_weak_points_are_the_blocks():
    from gascf import onshore_share_block as SB
    b = SB.block(None)
    t = _text()
    assert f'("{b["rule"]["sentence"]}")' in t and "2010/11, 2011/12, 2018/19 and 2020/21" in t
    w = b["words"]["weak_points"] + " " + b["words"]["estimated_years"]
    for s in ("£774.0m", "12.62%", "12.59%", "£431.5m", "£387.0m", "3.45%", "2.13%", "0.73 to 0.79", "£443.8m",
              "1.75%", "within £0.1m", "£180.8m", "within £37.1m", "26.49% to 26.55% in 2010/11",
              "23.77% to 24.15% in 2011/12", "7.55% to 8.38% in 2018/19", "1.34% to 2.44% in 2020/21"):
        assert s in t and s in w, s
    assert "2018/19 is the only figure printed" not in t


def test_the_entry_names_no_ruling_ticket_or_person():
    t = _text()
    assert not re.search(r"ADR|aios-harness|ticket|ruling|decision|Richard|conductor|#\d", t), \
        re.search(r"ADR|aios-harness|ticket|ruling|decision|Richard|conductor|#\d", t).group(0)


def test_the_setting_and_the_change_logs_step_each_in_a_line_held_to_their_keys():
    """Closing fixes D1 and D2: the entry names the one new central setting with both values, and the change log's
    step with its size, the two headlines and the remainder, each held to the change log and v4-s46's figures."""
    from gascf import bills as B
    from gascf import grid
    t = _text()
    assert ("one new central setting, `go5_stations_share`: `onshore_only` in this release, `whole` (power stations' "
            "share of the whole charge, as to v4-s46) rebuilding the earlier releases") in t
    assert B.CENTRAL.go5_stations_share == "onshore_only" and grid.STATIONS_SHARE_OPTIONS == ("onshore_only", "whole")
    log = json.loads((ROOT / "reference/change_log_v4_s39.json").read_text())
    (step,) = [s for s in log["steps"] if s.get("release") == "v4-s47"]
    v43 = V46["headline_2002_24_gbp_bn"]["value"]
    rem = V46["annex_e_change_log"]["value"]["unexplained_gbp_bn"]
    d = step["headline_change_gbp_bn"]
    assert (f"-£{abs(d):.4f}bn (£{v43:.3f}bn to £{v43 + d:.3f}bn), so the remainder it leaves unexplained is "
            f"v4-s46's again, £{rem:.4f}bn") in t
    assert "power stations' share of the whole charge by the calendar rule" in t and "up to 0.28 points, in 2021" in t
