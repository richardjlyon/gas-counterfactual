"""The `fwd.*` keys (forward-spec.md §10; rulings C29, C30; lessons log 13, 49, 69).

Seam: the figures file's public generator, `tools.figures.generate`, on a run dict carrying a `forward` block. The
block is built by `gascf.forward.block.build` with STUBBED runs (a few made-up quantities per year, so the test is
light here) and the real run-level checks and words. Expected names are typed from §10's pattern and table;
expected values are the block's own fields (the keys read the block and never work a value out again).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gascf.forward import block as BL
from gascf.forward import runs as R

Q = {"demand_twh": 300.0, "cost.total.real": 1000.0, "cost.balancing.real": 50.0, "cost.supplier.real": 4000.0,
     "plant.ccgt_existing.gw": 29.9, "plant.closed.oil.gw": 0.99, "price_gbp_mwh": 60.0}



# The readings of the demand as built at 8e08986 (C43, C44, C45), passed by name like Sizewell B's year.
RB = {"things_start": "whole_2025", "heat_plan": "off", "route_demand": "increases_only"}


def _stub(route, case, setting, *, sizewell_b_close, order, **_):
    k = {"whole": 1.0, "less_heat": 0.9, "less_road": 0.95, "less_rest": 0.97, "less_all": 0.8}[case]
    years = {y: {**{n: v * k + (y - 2026) for n, v in Q.items()}, "check.supply_identity": 1e-4,
                 "check.power_parts": {"existing": 1.0}} for y in R.YEARS}
    return {"route": route, "case": case, "setting": setting, "sizewell_b_close": sizewell_b_close, "order": order,
            "years": years}


@pytest.fixture(scope="module")
def run():
    blk = json.loads(json.dumps(BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub, **RB),
                                allow_nan=False))
    return {"meta": {"engine_version": "test", "deflator": "ONS CPIH L522", "price_base": 2025}, "forward": blk}


@pytest.fixture(scope="module")
def keys(run):
    from tools import figures as F
    from tools.figures_keys import forward
    return F.generate(run, modules=[forward])["keys"]


YEARS = [str(y) for y in range(2026, 2051)]


def test_names_by_the_designs_pattern_without_the_year_slot(keys):
    """C36: one key per run and quantity, the years a map; names as §10's without the year slot."""
    for k in ("fwd.a.whole.central.cost.total.real", "fwd.b.less_all.central.price_gbp_mwh",
              "fwd.a.less_road.kit_desnz.plant.ccgt_existing.gw", "fwd.a.whole.merit_off.demand_twh",
              "fwd.a.central.things.all.real", "fwd.a.coal_life_ext.things.heat.real", "fwd.b.central.things.rest.real",
              "fwd.a.whole.central.after2050.real", "fwd.a.whole.central.check.supply_identity",
              "fwd.join.sizing_peak_gw", "fwd.join.j2.as_designed.sizing_peak_gw", "fwd.check.sizing_join.exports",
              "fwd.check.plan_generation", "fwd.check.gross_final_gap", "fwd.check.less_all_peak_design_2_8",
              "fwd.check.station_scale.oil", "fwd.words.case.whole", "fwd.words.setting.kit_desnz",
              "fwd.words.option.8.3", "fwd.words.join", "fwd.words.kit.central.solar.capex", "fwd.words.source.backup",
              "fwd.b.demand_2050_twh"):
        assert k in keys, k
    assert not any(re.search(r"\.20[2-5]\d(\.real)?$", k) for k in keys)            # no year slot anywhere
    assert all(k.startswith("fwd.") for k in keys)
    assert not any("power_parts" in k for k in keys)


def test_counts(keys):
    run_keys = [k for k in keys if re.match(r"fwd\.[ab]\.(whole|less_\w+)\.\w+\.", k) and ".after2050." not in k]
    assert len([k for k in run_keys if ".check." not in k]) == 50 * len(Q)
    assert len([k for k in run_keys if ".check." in k]) == 50
    assert len([k for k in keys if ".things." in k]) == 10 * 4
    assert len([k for k in keys if k.endswith(".after2050.real")]) == 50


def test_a_series_is_a_map_of_year_to_value_the_blocks_own(keys, run):
    """2030 of a.less_heat.fuel_high: 1,000 x 0.9 + 4 (the stub adds the year's distance from 2026)."""
    b = run["forward"]
    v = keys["fwd.a.less_heat.fuel_high.cost.total.real"]["value"]
    assert list(v) == YEARS
    assert v["2030"] == b["runs"]["a.less_heat.fuel_high"]["2030"]["cost.total.real"] == pytest.approx(904.0)
    t = keys["fwd.a.central.things.all.real"]["value"]
    assert list(t) == YEARS and t["2040"] == b["things"]["a.central"]["2040"]["all"]
    assert keys["fwd.check.gross_final_gap"]["value"] == b["checks"]["check.gross_final_gap"]
    assert list(keys["fwd.check.gross_final_gap"]["value"]) == YEARS
    assert keys["fwd.a.whole.central.after2050.real"]["value"] == b["after2050"]["a.whole.central"] == 1024.0
    assert keys["fwd.words.join"]["value"] == b["words"]["fwd.words.join"]
    assert keys["fwd.b.demand_2050_twh"]["value"] == 580
    assert keys["fwd.join.sizing_peak_gw"]["value"] == pytest.approx(9.782304698340752, rel=1e-9)


def test_meta_in_no1s_form_modelled_throughout_no_null(keys):
    from gascf.release import null_fields
    assert null_fields({"keys": keys}) == []                      # the forward keys add none to the gate's set
    for k, e in keys.items():
        m = e["meta"]
        assert m["basis"] == "modelled", k                         # C29
        assert m["label"] and m["units"] and m["period"] and m["run_field"], k
        assert set(m) >= {"label", "basis", "provisional", "units", "period", "run_field", "ticket", "status", "print"}
    m = keys["fwd.a.whole.central.cost.total.real"]["meta"]
    assert m["price_base"] == "2024 £ (CPIH L522)" and m["units"] == "£m, 2024 prices"
    assert m["period"] == "2026 to 2050, by year"
    assert m["run_field"] == "forward.runs[a.whole.central][2026..2050][cost.total.real]"
    assert m["label"].endswith("route a, whole, central")


def test_the_gate_looks_inside_a_map():
    """The release's null gate walks into a key's map, so a null year inside a series is caught."""
    from gascf.release import null_fields
    assert null_fields({"keys": {"fwd.x": {"value": {"2030": 1.0, "2031": None}}}}) == ["keys/fwd.x/value/2031"]


def test_an_estimate_is_said_in_words(keys):
    """C29: the design labels balancing and suppliers' own costs estimated; the basis stays "modelled" and the notes
    say "an estimate"."""
    for k in ("fwd.a.whole.central.cost.balancing.real", "fwd.a.whole.central.cost.supplier.real"):
        assert any(n.startswith("An estimate") for n in keys[k]["meta"]["notes"]), k
    assert not any(n.startswith("An estimate") for n in keys["fwd.a.whole.central.price_gbp_mwh"]["meta"]
                   .get("notes", []))


def test_text_keys_are_fit_to_print(keys):
    for k, e in keys.items():
        if isinstance(e["value"], str):
            assert not re.search(r"\d{4}-\d{2}-\d{2}|[a-z]_[a-z]|\.py\b|data/", e["value"]), k
        assert not re.search(r"\d{4}-\d{2}-\d{2}", e["meta"]["label"]), k


def test_a_run_file_without_the_block_gives_no_forward_keys():
    from tools import figures as F
    from tools.figures_keys import forward
    assert F.generate({"meta": {"engine_version": "x"}}, modules=[forward])["keys"] == {}


def test_every_quantity_a_run_gives_has_a_label_and_units():
    """A made-up run of the real loop (one year, 2030, the inputs of tests/test_fwd_runs.py's `Made`), copied for every
    run name: every quantity it gives becomes a key with a label and units."""
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from test_fwd_runs import Made
    from tools import figures as F
    from tools.figures_keys import forward
    one = R.run("a", "whole", "central", sizewell_b_close=2035, order="cheapest_first", years=range(2030, 2031), **RB,
                inputs=Made())

    def runner(route, case, setting, *, sizewell_b_close, order, **_):
        f = {"whole": 1.0, "less_heat": 0.9, "less_road": 0.95, "less_rest": 0.97, "less_all": 0.8}[case]
        years = {y: {**q, "cost.total.real": q["cost.total.real"] * f,       # and its sibling (aios-harness#310)
                     "cost.total.onshore_share.real": q["cost.total.onshore_share.real"] * f}
                 for y, q in one["years"].items()}
        return {**one, "route": route, "case": case, "setting": setting, "years": years}
    blk = json.loads(json.dumps(BL.build(sizewell_b_close=2035, order="cheapest_first", runner=runner, checks=False, **RB), allow_nan=False))
    run = {"meta": {"engine_version": "test"}, "forward": blk}
    keys = F.generate(run, modules=[forward])["keys"]
    q = [k for k in keys if k.startswith("fwd.a.whole.central.")]
    assert len(q) > 100
    assert keys["fwd.a.whole.central.check.coal_running_cut"]["value"] == {"2030": 1.0}
    assert "price" in keys["fwd.a.whole.central.price_setter_hours.oil"]["meta"]["label"]
    for k in q:
        m = keys[k]["meta"]
        assert m["label"] and m["units"] != "as named", k


# -- aios-harness#310: the siblings on the onshore-only grid, new keys by exact name, each with its own words

def _stub_siblings(route, case, setting, **kw):
    r = _stub(route, case, setting, **kw)
    for q in r["years"].values():
        q["cost.grid.real"] = 100.0
        q["cost.grid.onshore_share.real"] = 117.0
        q["cost.total.onshore_share.real"] = q["cost.total.real"] + 17.0
    return r


@pytest.fixture(scope="module")
def sib_keys():
    from tools import figures as F
    from tools.figures_keys import forward
    blk = json.loads(json.dumps(BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_siblings, **RB),
                                allow_nan=False))
    return F.generate({"meta": {"engine_version": "test"}, "forward": blk}, modules=[forward])["keys"]


def sibling_names() -> list[str]:
    """The new keys of aios-harness#310 by exact name (190 siblings, one base check, five shares, one sentence)."""
    runs = [f"{r}.{c}.{s}" for r, c, s in R.run_list()]
    rs = sorted({f"{r}.{s}" for r, _, s in R.run_list()})
    return ([f"fwd.{n}.cost.grid.onshore_share.real" for n in runs]
            + [f"fwd.{n}.cost.total.onshore_share.real" for n in runs]
            + [f"fwd.{n}.after2050.onshore_share.real" for n in runs]
            + [f"fwd.{x}.things.{p}.onshore_share.real" for x in rs for p in ("all", "heat", "road", "rest")]
            + ["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]
            + [f"fwd.check.stations_share_2025.{k}" for k in ("whole", "onshore_only", "owners_only",
                                                               "onshore_local_only", "same_pounds")]
            + ["fwd.words.networks.grid_onshore_share"])


def test_the_siblings_are_new_keys_by_exact_name(sib_keys, keys):
    names = sibling_names()
    assert len(names) == len(set(names)) == 50 + 50 + 50 + 40 + 1 + 5 + 1 == 197
    checks = {k for k in names if k.startswith(("fwd.check.", "fwd.words."))}
    assert checks <= set(keys)                       # the run-level checks and words are built on every block
    assert set(sib_keys) - set(keys) - {k for k in sib_keys if ".cost.grid.real" in k} == set(names) - checks
    assert sib_keys["fwd.a.central.things.all.onshore_share.real"]["value"]["2026"] == pytest.approx(
        sib_keys["fwd.a.central.things.all.real"]["value"]["2026"])          # the stub adds 17 to every case
    assert sib_keys["fwd.a.whole.central.after2050.onshore_share.real"]["value"] == pytest.approx(1024.0 + 17.0)


def test_the_check_keys_hold_the_base_and_the_shares_as_read(sib_keys):
    """By hand (tests/test_fwd_stations_share.py, tests/test_fwd_networks.py)."""
    assert round(sib_keys["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]["value"], 3) == 2124.177
    sh = {k: sib_keys[f"fwd.check.stations_share_2025.{k}"]["value"] for k in ("whole", "onshore_only",
                                                                                 "owners_only", "onshore_local_only")}
    assert {k: round(v, 6) for k, v in sh.items()} == {"whole": 0.229652, "onshore_only": 0.095638,
                                                       "owners_only": 0.096256, "onshore_local_only": 0.015302}
    # the check's S3: weak point 3's share is a key too. By hand: 0.25 x (1,057.9547191779582 - 693.8488199252938) +
    # 0.75 x (1,129.3452566569988 - 755.7356918678718) = 371.23364840501137 £m cash, over the v4-s43 Clock export's
    # 2025 grid, 2,438.94886611 £m = 0.15221050902846942
    sp = sib_keys["fwd.check.stations_share_2025.same_pounds"]
    assert sp["value"] == pytest.approx(0.15221050902846942, rel=1e-12) and round(sp["value"], 6) == 0.152211
    assert sp["meta"]["units"] == "fraction" and sp["meta"]["label"].startswith("Another reading of the onshore-only share in 2025, from NESO")


def test_each_sibling_has_its_own_words_and_this_tickets_number(sib_keys):
    from test_fwd_words import _hits
    for k in sibling_names():
        m = sib_keys[k]["meta"]
        assert m["ticket"] == "aios-harness#310" and m["basis"] == "modelled" and m["status"] == "PENDING", k
        assert "onshore" in m["label"] or k.endswith(".whole"), k
        assert _hits(m["label"]) == [] and _hits(" ".join(m.get("notes", []))) == [], k
    for k, e in sib_keys.items():
        if k not in sibling_names():
            assert e["meta"]["ticket"] == "aios-harness#289", k
    g = sib_keys["fwd.a.whole.central.cost.grid.onshore_share.real"]["meta"]
    assert "offshore wind farms' own local charges" in g["label"] and g["label"].endswith("route a, whole, central")
    assert any("does not join" in n for n in g["notes"]) and any(n.startswith("An estimate") for n in g["notes"])
    assert sib_keys["fwd.check.networks_base_2025.grid_onshore_share_gbp_m"]["meta"]["units"] == "£m, 2024 prices"
    assert sib_keys["fwd.check.stations_share_2025.whole"]["meta"]["units"] == "fraction"


JOIN_NOTES = {   # which "does not join" note each family of siblings carries (the check's S1)
    "grid": "It does not join Report No. 1's published 2025 line: its 2025 base is above that line, since the share "
            "taken off is smaller; the key with power stations' share of the whole charge taken off joins it exactly.",
    "total": "Its high-voltage grid does not join Report No. 1's published 2025 line: the grid's 2025 base on this "
             "share is above that line, since the share taken off is smaller; the grid with power stations' share of "
             "the whole charge taken off joins it exactly.",
    "things": "It comes from the difference of two of the normal system's whole yearly costs, each with its "
              "high-voltage grid "
              "on this share, and that grid does not join Report No. 1's published 2025 line: its 2025 base is above "
              "that line, since the share taken off is smaller; the grid with power stations' share of the whole "
              "charge taken off joins it exactly.",
}


STAY_NOTE = ("Offshore wind farms also pay part of power stations' wider charges and the adjustment, which NESO does "
             "not print by kind of plant, so they stay in the share taken off here: where their wider charges "
             "outweigh their part of the adjustment, as the Scottish zones' tariffs do, a share for the onshore "
             "network alone would be lower still and the normal system's high-voltage grid dearer.")


def test_weak_point_2s_direction_and_low_reading_are_stated_as_the_cells_bear_them(sib_keys):
    """The check's S2: the adjustment is negative for every generator (tests/test_fwd_stations_share.py, by hand), so
    the direction holds only where offshore farms' wider charges outweigh it, and the onshore local tariffs alone are
    a low reading, not a floor said outright."""
    for k in sibling_names():
        if ".onshore_share." in k:
            assert sib_keys[k]["meta"]["notes"][-2] == STAY_NOTE, k
    lab = sib_keys["fwd.check.stations_share_2025.onshore_local_only"]["meta"]["label"]
    assert lab.startswith("A low reading of the onshore-only share in 2025: ") and "floor" not in lab


def _family(k: str) -> str:
    if ".cost.grid." in k:
        return "grid"
    return "things" if ".things." in k else "total"           # a run's whole yearly cost, and 2050's after 2050


def test_each_family_of_siblings_carries_its_own_join_note(sib_keys):
    """A total, a cost after 2050 or the things' electricity has no 2025 base of its own: only the grid's note says
    "its 2025 base"; the others say whose grid it is, and the things that they are a difference of two totals."""
    seen = {"grid": 0, "total": 0, "things": 0}
    for k in sibling_names():
        if ".onshore_share." not in k:
            continue
        notes = sib_keys[k]["meta"]["notes"]
        f = _family(k)
        joins = [n for n in notes if "does not join" in n]
        assert joins == [JOIN_NOTES[f]], k
        seen[f] += 1
    assert seen == {"grid": 50, "total": 100, "things": 40}
