"""v4-s47 (aios-harness#311; the conductor's rulings B2 and B6 (5)): every forward value stays as v4-s46 has it, and the
sentences and labels that v4-s47's correction of Report No. 1's past years makes untrue are corrected.

Report No. 1's 2025 line now takes power stations' share of the onshore network's charge only, so its 2025 grid in
2024 prices is the base of the keys on the onshore-only share (2,124.177 £m), and the keys with power stations' share
of the whole charge taken off start from the 2025 charge as first published, 314.773 £m below it (v4-s46's figures
file: `fwd.check.networks_base_2025.grid_onshore_share_gbp_m` less `fwd.check.networks_base_2025.grid_gbp_m`).

Seams: `forward.networks.labels()` and `words()`, `forward.words.words()`, the block's labels, and the writer
`tools/figures_keys/forward.py` on a run with and without the `stations_share` block (a run whose past years take the
onshore-only share). A run without the block keeps v4-s46's words (tests/test_fwd_keys.py holds them).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tests"))
from gascf.forward import networks as N  # noqa: E402

V46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]
BASE_WHOLE = V46["fwd.check.networks_base_2025.grid_gbp_m"]["value"]
BASE_ON = V46["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]["value"]
STEP = f"£{BASE_ON - BASE_WHOLE:,.1f}m"          # £314.8m, by key


def test_the_step_by_key_is_the_hand_sum():
    assert STEP == "£314.8m"
    assert round(BASE_ON, 3) == 2124.177 and round(BASE_WHOLE, 3) == 1809.404


def test_the_corrected_2025_line_is_the_onshore_only_base():
    """The join from the code the export runs: the central GO5 2025 (`grid.go5`, as `bills._build` takes it), cash of
    2025, in 2024 prices by the forward base's own rule, is the onshore-only base to 1e-9; and v4-s43's GO5 2025 plus
    the hand rise (1,878.8393989736628 + 326.852356) gives it too."""
    from gascf import bills as B
    from gascf import grid
    from gascf.forward import money
    go5 = grid.go5(B.PRICE_BASE, B.YEARS, B.CENTRAL.go5_index, B.CENTRAL.tnuos_gen)[2025]["gbp_m"]
    assert money.s43_cash_2025_to_2024(go5) == pytest.approx(N.base_2025_grid_onshore_share(), rel=1e-9)
    assert money.s43_cash_2025_to_2024(1878.8393989736628 + 326.852356) == pytest.approx(BASE_ON, rel=1e-9)


def test_the_whole_share_grids_label_says_as_first_published_and_the_step():
    lab = N.labels()["cost.grid.real"]["label"]
    assert lab.startswith("The high-voltage grid with power stations' share of the whole charge taken off: "
                          "Report No. 1's 2025 charge as first published")
    assert f"its 2025 base stands {STEP} below Report No. 1's 2025 line as now corrected" in lab
    assert {k: v for k, v in N.labels().items() if k != "cost.grid.real"} == \
        {k: v for k, v in N.QUANTITIES.items() if k != "cost.grid.real"}


def test_the_grid_words_say_which_base_joins():
    w = N.words()
    g = w["fwd.words.networks.grid"]
    assert "Report No. 1's as first published, with power stations' share of the whole charge taken off" in g
    assert f"{STEP} below Report No. 1's 2025 line as now corrected" in g
    assert "the figures on the onshore-only share start from that corrected line" in g
    assert "Report No. 1's 2025 charge times" not in g
    o = w["fwd.words.networks.grid_onshore_share"]
    for s in ("23.0%", "9.6%", "£2,124m", "£1,809m", "as Report No. 1 first published it",
              "Report No. 1's past years, as now corrected, take off the onshore-only share",
              "join Report No. 1's 2025 line exactly", "both ways"):
        assert s in o, s
    assert "The share taken off in the main figures is power stations' share of the whole charge, 23.0% in 2025;" \
        not in o


JOIN = (
    "The normal system starts from Report No. 1's own 2025: its volume, its fleet, its kept output and its 2025 grid, "
    "balancing and supplier costs (the grid in the main figures as first published, in the figures on the "
    "onshore-only share as now corrected); the first join test compares the forward rules' 2025 with Report No. 1's "
    "2025 cost of power as first published. The hour the plant is sized on joins No. 1's 2025 exactly: each year's "
    "has a fixed 1.0 GW added, what the forward demand curve leaves out at the peak (exports, station load and "
    "pumping, how pumped storage and nuclear run at that hour, and the curve's own peak), held at its 2025 size.")
J1_RESULT = (
    "The first join test: the forward model's rules for pricing and running the plant are run for 2025 on the load "
    "the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station load, "
    "pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel prices, the "
    "cost set in force in 2025 and Report No. 1's reliability standard alone, and compared with Report No. 1's own "
    "2025 as first published: the volume, the peak the fleet is sized on and the firm capacity it needs, then the "
    "cost of power, its difference split into five causes taken one at a time. Report No. 1's 2025 cost of power as "
    "now corrected is lower: the correction takes a larger sum off the normal system's price of power for the "
    "net-zero part of power stations' grid charges.")
J3 = (
    "The step from Report No. 1's 2025 cost of power as first published to the forward model's 2026, split one part "
    "at a time into the pricing rule (the forward rules on 2025's own inputs), the fuel path (the government's 2026 "
    "fuel prices in place of 2025's actual prices), the cost set (the 2026 price list in place of the one in force in "
    "2025) and demand (2026's demand, with nuclear, imports and pumped storage placed by the forward rules).")


def test_the_join_words_typed_whole():
    """S3: the join reads cleanly, with R1's clause where the first join test uses the cost of power."""
    from gascf.forward import words as WD
    assert WD.words(join_gw=1.0, route_demand="increases_only")["fwd.words.join"] == JOIN


def test_the_first_and_third_join_tests_say_report_no_1s_cost_of_power_as_first_published():
    """R1: J1 and J3 compare with v4-s43's 2025 GO1 + GO1k (£23,871.6m in 2024 prices), the figure as first
    published; as now corrected it is lower (the run's own rows, below)."""
    from gascf.forward import j1
    assert j1.WORDS["fwd.words.join.j1.result"] == J1_RESULT
    assert j1.WORDS["fwd.words.join.j3"] == J3


# The cost of power, by hand. v4-s43's released run file, bills[2025].gasonly: GO1 19534.47880246905, GO1k
# 5253.20608934779 (cash of 2025). The v4-s47 candidate's run file (29 Nov 2026): GO1 19284.631895873306, GO1k
# 5176.624302638858. In 2024 prices at 132.9 / 138.0 (No. 1's CPIH, 2024 over 2025): 23,871.618 and 23,557.253,
# the step 314.365 (the checker's £314.4m, agreed).
GO1_S43, GO1K_S43 = 19534.47880246905, 5253.20608934779
GO1_S47, GO1K_S47 = 19284.631895873306, 5176.624302638858
TO_2024 = 132.9 / 138.0


def test_the_hand_sum_of_the_step_in_the_cost_of_power():
    from gascf.forward import money
    assert money.s43_cash_2025_to_2024(1.0) == pytest.approx(TO_2024, rel=1e-12)
    assert round((GO1_S43 + GO1K_S43) * TO_2024, 1) == 23871.6
    assert round((GO1_S47 + GO1K_S47) * TO_2024, 1) == 23557.3
    assert round((GO1_S43 + GO1K_S43 - GO1_S47 - GO1K_S47) * TO_2024, 1) == 314.4


# ---------------------------------------------------------------------------------------- the writer

@pytest.fixture(scope="module")
def blk():
    from test_fwd_keys import RB, _stub_siblings
    from gascf.forward import block as BL
    return json.loads(json.dumps(BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_siblings,
                                          **RB), allow_nan=False))


def _run(blk, go5_cash=1878.8393989736628 + 326.852356, block=True, go1=GO1_S47, go1k=GO1K_S47):
    r = {"meta": {"engine_version": "test"}, "forward": blk,
         "bills": {"2025": {"gasonly": [{"id": "GO5", "national_gbp_m_nominal": go5_cash},
                                        {"id": "GO1", "national_gbp_m_nominal": go1},
                                        {"id": "GO1k", "national_gbp_m_nominal": go1k}]}}}
    if block:
        r["stations_share"] = {"words": {}}
    return r


def _keys(run):
    from tools import figures as F
    from tools.figures_keys import forward
    return F.generate(run, modules=[forward])["keys"]


NEW_JOIN = {
    "grid": f"It joins Report No. 1's 2025 line as now corrected exactly: Report No. 1 takes power stations' share of "
            f"the onshore network's charge off its normal system's grid in every past year; the key with power "
            f"stations' share of the whole charge taken off starts {STEP} below that line.",
    "total": f"Its high-voltage grid joins Report No. 1's 2025 line as now corrected exactly; the grid with power "
             f"stations' share of the whole charge taken off starts {STEP} below it.",
    "things": f"It comes from the difference of two of the normal system's whole yearly costs, each with its "
              f"high-voltage grid on this share, and that grid joins Report No. 1's 2025 line as now corrected "
              f"exactly; the grid with power stations' share of the whole charge taken off starts {STEP} below it.",
}


def test_with_the_corrected_past_years_each_sibling_family_carries_the_new_join_note(blk):
    from test_fwd_keys import STAY_NOTE, _family, sibling_names
    keys = _keys(_run(blk))
    seen = {"grid": 0, "total": 0, "things": 0}
    for k in sibling_names():
        if ".onshore_share." not in k:
            continue
        notes = keys[k]["meta"]["notes"]
        assert notes[-2] == STAY_NOTE and notes[-1] == NEW_JOIN[_family(k)], k
        assert not [n for n in notes if "does not join" in n], k
        seen[_family(k)] += 1
    assert seen == {"grid": 50, "total": 100, "things": 40}
    lab = keys["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]["meta"]["label"]
    assert lab == ("Check: the high-voltage grid's 2025 base with power stations' share of the onshore network's "
                   "charge taken off, Report No. 1's 2025 line as now corrected, beside the base with their share of "
                   "the whole charge taken off, as first published")


def test_only_the_listed_words_differ_from_a_run_without_the_block_and_no_value(blk):
    from test_fwd_keys import sibling_names
    new, old = _keys(_run(blk)), _keys(_run(blk, block=False))
    assert set(new) - set(old) == POWER_KEYS and set(old) <= set(new)    # the two new check keys, nothing else
    moved_meta = {k for k in old if new[k]["meta"] != old[k]["meta"]}
    want = {k for k in sibling_names() if ".onshore_share." in k} \
        | {"fwd.check.networks_base_2025.grid_onshore_share_gbp_m"}
    assert moved_meta == want
    assert blk["labels"]["cost.grid.real"] == N.labels()["cost.grid.real"]          # the block prints the new label
    assert new["fwd.a.whole.central.cost.grid.real"]["meta"]["label"].startswith(N.labels()["cost.grid.real"]["label"])
    assert all(new[k]["value"] == old[k]["value"] for k in old)


POWER_KEYS = {"fwd.check.no1_power_2025.corrected_gbp_m", "fwd.check.no1_power_2025.step_gbp_m"}


def test_with_the_corrected_past_years_the_cost_of_power_as_now_corrected_is_read_from_the_runs_own_rows(blk):
    keys = _keys(_run(blk))
    assert keys["fwd.check.no1_power_2025.corrected_gbp_m"]["value"] == pytest.approx(
        (GO1_S47 + GO1K_S47) * TO_2024, rel=1e-12)
    assert keys["fwd.check.no1_power_2025.step_gbp_m"]["value"] == pytest.approx(
        (GO1_S43 + GO1K_S43 - GO1_S47 - GO1K_S47) * TO_2024, rel=1e-12)
    for k in POWER_KEYS:
        m = keys[k]["meta"]
        assert m["units"] == "£m, 2024 prices" and m["period"] == "2025" and "as now corrected" in m["label"], k
    assert not POWER_KEYS & set(_keys(_run(blk, block=False)))


def test_the_writer_refuses_a_cost_of_power_that_is_not_lower_or_a_first_published_one_that_is_not_report_no_1s(blk):
    with pytest.raises(ValueError, match="not lower"):
        _keys(_run(blk, go1=GO1_S43, go1k=GO1K_S43))            # the past years not corrected: no step
    bent = json.loads(json.dumps(blk))
    bent["checks"]["join.j1"]["existing_first"]["no1"]["cost_power_gbp_m"] *= 1 + 2e-9
    with pytest.raises(ValueError, match="as first published"):
        _keys(_run(bent))
    bent = json.loads(json.dumps(blk))
    bent["checks"]["join.j3"]["cheapest_first"]["from_gbp_m"] += 1.0
    with pytest.raises(ValueError, match="as first published"):
        _keys(_run(bent))


def test_the_writer_refuses_words_that_join_a_line_the_run_does_not_have(blk):
    with pytest.raises(ValueError, match="does not join"):
        _keys(_run(blk, go5_cash=1878.8393989736628))           # v4-s43's GO5: the past years not corrected
    with pytest.raises(ValueError, match="does not join"):
        _keys(_run(blk, go5_cash=(1878.8393989736628 + 326.852356) * (1 + 2e-9)))
