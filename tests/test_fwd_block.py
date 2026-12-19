"""The run-file block `forward` (forward-spec.md §10; the brief's D; rulings C13, C18, C30).

Seam: `gascf.forward.block.build` and the block registered with `export_v4` (`export_v4._BLOCKS["forward"]`).
The runs are STUBBED here (`_stub_runner`: made-up numbers, every year 2026 to 2050), so the block's form, its
determinism and its refusal can be tested on this machine; the real runs go on the Mac Mini.
"""
from __future__ import annotations

import json

import pytest

from gascf import export_v4 as X
from gascf.forward import block as BL
from gascf.forward import runs as R



# The readings of the demand as built at 8e08986 (C43, C44, C45), passed by name like Sizewell B's year.
RB = {"things_start": "whole_2025", "heat_plan": "off", "route_demand": "increases_only"}


def _stub_runner(route, case, setting, *, sizewell_b_close, order, **_):
    """Made-up runs: cost.total 1,000 in 2026 rising 10 a year for the whole case, 600 + 5 a year without all the
    things, the one-part cases in between (heat 2/3 of the way, road 1/6, rest 1/6)."""
    lo, hi = 600.0, 1000.0
    w = {"whole": 0.0, "less_heat": 2 / 3, "less_road": 1 / 6, "less_rest": 1 / 6, "less_all": 1.0}[case]
    years = {}
    for i, y in enumerate(R.YEARS):
        tot = (hi + 10 * i) - w * ((hi + 10 * i) - (lo + 5 * i))
        years[y] = {"volume_twh": 300.0 + i, "cost.total.real": tot, "price_gbp_mwh": 60.0 + 0.1 * i,
                    "check.supply_identity": 0.0, "check.power_parts": {"existing": 1.0, "kept": 2.0}}
    return {"route": route, "case": case, "setting": setting, "sizewell_b_close": sizewell_b_close, "order": order,
            "years": years}


@pytest.fixture(scope="module")
def blk():
    return BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_runner, checks=False, **RB)


def test_fifty_runs_by_name_every_year(blk):
    assert sorted(blk["runs"]) == sorted(f"{r}.{c}.{s}" for r, c, s in R.run_list())
    assert len(blk["runs"]) == 50
    for name, years in blk["runs"].items():
        assert list(years) == [str(y) for y in R.YEARS], name


def test_the_things_and_the_cost_after_2050(blk):
    """2026: whole 1,000, less_all 600: things 400; heat 400 x (2/3 x 400)/(400) ... by hand: s = 266.67, 66.67,
    66.67, so heat 266.67, road 66.67, rest 66.67. 2050 (i = 24): whole 1,240, less_all 720, things 520. After 2050:
    2050's cost.total."""
    t = blk["things"]["a.central"]["2026"]
    assert t["all"] == pytest.approx(400.0)
    assert t["heat"] == pytest.approx(400 * 2 / 3) and t["road"] == pytest.approx(400 / 6)
    assert t["heat"] + t["road"] + t["rest"] == pytest.approx(t["all"], abs=1e-9)
    assert blk["things"]["b.central"]["2050"]["all"] == pytest.approx(520.0)
    assert sorted(blk["things"]) == sorted([f"a.{s}" for s in R.SETTINGS] + ["b.central"])
    assert blk["after2050"]["a.whole.central"] == pytest.approx(1240.0)
    assert len(blk["after2050"]) == 50


def test_meta_records_the_inputs(blk):
    m = blk["meta"]
    assert m["sizewell_b_close"] == 2035
    assert m["conventions_version"] == "1.0.2"
    assert m["years"] == [2026, 2050]
    assert m["settings"]["kit_desnz"]["price_list"] == "kit_desnz"
    assert m["start"]["release"] == "v4-s43"
    src = m["source_sha256"]
    assert src["reference/conventions/conventions-1.0.2.json"].startswith("a85e1bf0")
    assert src["out/v4/2026-10-24-s43.json"] == "dccd97d56efa9b4b26bc68604b8ae7f0204e40a9c1126a653886e268d28b49e4"
    assert any(k.startswith("data/raw/forward/ccc_7cb/") for k in src)
    assert list(src) == sorted(src)


def test_the_block_is_the_same_bytes_from_the_same_inputs(blk):
    again = BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_runner, checks=False, **RB)
    a = json.dumps(blk, indent=1, default=str, allow_nan=False)
    assert a == json.dumps(again, indent=1, default=str, allow_nan=False)
    assert "set(" not in a


def test_sizewell_b_has_no_default():
    with pytest.raises(TypeError):
        BL.build(order="cheapest_first", runner=_stub_runner, checks=False, **RB)          # noqa: the named input is missing
    with pytest.raises(ValueError):
        BL.build(sizewell_b_close=2040, order="cheapest_first", runner=_stub_runner, checks=False, **RB)


def test_the_order_has_no_default_and_is_recorded(blk):
    with pytest.raises(TypeError):
        BL.build(sizewell_b_close=2035, runner=_stub_runner, checks=False, **RB)          # noqa: the named input is missing
    with pytest.raises(ValueError):
        BL.build(sizewell_b_close=2035, order="new_first", runner=_stub_runner, checks=False, **RB)
    assert blk["meta"]["order"] == "cheapest_first"


def test_the_block_is_registered_and_builds_on_the_settled_inputs_file(monkeypatch, tmp_path):
    """The registered block reads the five from `reference/forward/settled_inputs.json`; a file without Sizewell B's
    closing year, or without the order, is refused."""
    assert "gascf.forward.block" in X.BLOCK_MODULES
    assert X._BLOCKS["forward"] is BL.export_block
    monkeypatch.setattr(BL, "build", lambda **k: {"called_with": (k["sizewell_b_close"], k["order"])})
    assert BL.export_block({}) == {"called_with": (2035, "cheapest_first")}
    full = json.loads(BL.SETTLED_INPUTS.read_text())
    for name in ("sizewell_b_close", "order"):
        bad = {**full, "inputs": {k: v for k, v in full["inputs"].items() if k != name}}
        p = tmp_path / f"without_{name}.json"
        p.write_text(json.dumps(bad))
        monkeypatch.setattr(BL, "SETTLED_INPUTS", p)
        with pytest.raises(BL.SettledInputRefused, match=name):
            BL.export_block({})


def test_no_existing_run_file_block_changes_with_the_forward_block_registered(monkeypatch):
    """Every top-level block of a payload (stubbed builders) is equal with and without `forward` registered, and the
    payload with it has exactly one more key, last."""
    STUBBED = ["_meta", "_years", "_bills", "_gap", "_fleet", "_all_new", "_firm", "_carbon_check", "_cm", "_sens",
               "_methods_page", "_answers", "provenance", "_tests"]
    monkeypatch.setattr(X.B, "build", lambda *a, **k: {"built": True})
    monkeypatch.setattr(X.B, "ranges", lambda *a, **k: {})
    monkeypatch.setattr(X.W, "waterfall", lambda *a, **k: {y: {"y": y} for y in X.B.YEARS})
    monkeypatch.setattr(X.R, "bridge", lambda *a, **k: {y: {"b": y} for y in X.B.YEARS})
    monkeypatch.setattr(X.R, "clock_cm_correction", lambda *a, **k: {})
    for name in STUBBED:
        monkeypatch.setattr(X, name, lambda *a, n=name, **k: {"stub": n})
    monkeypatch.setattr(X, "BLOCK_MODULES", [])
    monkeypatch.setattr(X, "_BLOCKS", {})
    without = X.build_payload("2026-11-23")
    real = BL.build
    monkeypatch.setattr(BL, "build", lambda **k: real(runner=_stub_runner, checks=False, **k))
    monkeypatch.setattr(X, "_BLOCKS", {"forward": BL.export_block})
    with_ = X.build_payload("2026-11-23")
    assert list(with_) == list(without) + ["forward"]
    assert with_["forward"]["meta"]["sizewell_b_close"] == 2035
    for k in without:
        assert with_[k] == without[k], k


def test_the_run_level_checks_read_from_the_stages():
    """The join (C31: 9.782304698340752 GW, its five parts adding to it; J2's first result 37.7576 GW, 20.58% low);
    R2: the starting station list adds to v4-s43's blocks exactly; case b's 2050 demand exactly 580 (C10); the plan's
    printed generation 270, 274, 316, 434 TWh."""
    t = BL.run_level_checks(R.D.Reading(**RB))
    assert t["join.sizing_peak_gw"] == pytest.approx(9.782304698340752, rel=1e-9)
    assert sum(t["check.sizing_join"].values()) == pytest.approx(t["join.sizing_peak_gw"], abs=1e-6)
    assert t["join.j2"]["as_designed"]["sizing_peak_gw"] == pytest.approx(37.7576, abs=1e-4)
    assert t["join.j2"]["with_join"]["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-9)
    s = t["check.start_blocks_mw"]
    for k in s["v4_s43"]:
        assert s["station_list"][k] == pytest.approx(s["v4_s43"][k], rel=1e-12), k
    assert t["b.demand_2050_twh"] == 580
    assert t["check.plan_generation"] == {2023: 270, 2025: 274, 2030: 316, 2035: 434}
    assert t["check.ensf"]["increase"] == [40, 110]
    assert len(t["check.less_all_peak_design_2_8"]) == 25


def test_the_run_level_checks_carry_j1_and_j3_under_each_order():
    """J1 by ruling C39 and J3 are run under each order side by side (brief 7; ruling C38), whatever order the block's
    runs take; J1's first run is kept beside under its own name (C39: `fwd.join.j1.<order>.on_customer_demand.*`)."""
    t = BL.run_level_checks(R.D.Reading(**RB))
    assert set(t["join.j1"]) == {"existing_first", "cheapest_first"} == set(t["join.j3"])
    for o in ("existing_first", "cheapest_first"):
        assert {"result", "on_customer_demand", "beside_gbp_m"} <= set(t["join.j1"][o])
        assert t["join.j1"][o]["result"]["forward"]["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-12)
        assert t["join.j3"][o]["from_gbp_m"] == pytest.approx(t["join.j1"][o]["no1"]["cost_power_gbp_m"])
    w = BL.words(R.D.Reading(**RB))
    assert "customer demand" in w["fwd.words.join.j1.on_customer_demand"]
    assert "v4-s43" not in w["fwd.words.join.j1.result"]


def test_the_run_level_checks_carry_the_decreases_and_the_routes_demand_beside_the_cccs():
    """C45: the decreases left out of the things by year (2030: -17.854286835456627 UK TWh, the fixer's own sum from
    the dataset), and route a's whole demand beside the Balanced Pathway's own final and gross demand (2050: final
    682.3951338738594, gross 692.0252594617826; route a under `net` 356.5896969321593 + 358.3545979140647 -
    22.792668579141328)."""
    t = BL.run_level_checks(R.D.Reading("whole_2025", "off", "net"))
    assert len(t["check.decreases_twh"]) == 25
    assert t["check.decreases_twh"][2030] == pytest.approx(-17.854286835456627, rel=1e-12)
    rd = t["check.route_demand"]
    assert rd["ccc_final_twh"][2050] == pytest.approx(682.3951338738594, rel=1e-12)
    assert rd["ccc_gross_twh"][2050] == pytest.approx(692.0252594617826, rel=1e-12)
    assert rd["route_a_twh"][2050] == pytest.approx(356.5896969321593 + 358.3545979140647 - 22.792668579141328,
                                                    rel=1e-12)
    labels = BL._labels(R.D.Reading("whole_2025", "off", "net"), sizewell_b_close=2035)
    assert "below" in labels["check.decreases_twh"]["label"] and labels["check.route_demand"]["label"]


def test_the_labels_that_follow_the_inputs_are_the_ones_built_on():
    """The check of the release candidate, R2 and R3: the block's labels for demand and nuclear output are those of
    the inputs the block is built on."""
    from gascf.forward import demand, kept
    for rd in R.D.ROUTE_DEMANDS:
        for sb in R.SIZEWELL_B_YEARS:
            reading = R.D.Reading("as_written", "off", rd)
            got = BL._labels(reading, sizewell_b_close=sb)
            assert got["demand_twh"] == demand.labels(reading=reading)["demand_twh"]
            assert got["plant.nuclear.twh"] == kept.labels(sizewell_b_close=sb)["plant.nuclear.twh"]
    assert "less what it saves" in BL._labels(R.D.Reading("as_written", "off", "route_at_pathway"),
                                              sizewell_b_close=2035)["demand_twh"]["label"]


def test_the_block_carries_the_labels_of_its_own_inputs(blk):
    """Built on Sizewell B 2035 and the route's demand the baseline plus the increases only (RB)."""
    assert "except Sizewell B, closed from 2035" in blk["labels"]["plant.nuclear.twh"]["label"]
    assert "less what it saves" not in blk["labels"]["demand_twh"]["label"]
    assert "case b, a straight line" in blk["labels"]["demand_twh"]["label"]


# -- aios-harness#310: the things and the cost after 2050 on the onshore-only grid, from each run's sibling total

ON = {"whole": 50.0, "less_heat": 40.0, "less_road": 45.0, "less_rest": 48.0, "less_all": 30.0}


def _stub_with_siblings(route, case, setting, **kw):
    r = _stub_runner(route, case, setting, **kw)
    for q in r["years"].values():
        q["cost.total.onshore_share.real"] = q["cost.total.real"] + ON[case]
    return r


def test_the_things_and_after_2050_on_the_onshore_only_grid():
    """2026 by hand: whole 1,050, less_all 630: things 420; the one-part differences 1,050 - (733.33 + 40) = 276.67,
    1,050 - (933.33 + 45) = 71.67, 1,050 - (933.33 + 48) = 68.67, together 417, so heat 420 x 276.67 / 417 = 278.657,
    road 72.182, rest 69.161. After 2050: 2050's sibling total, whole 1,240 + 50 = 1,290. The old things and after
    2050 are as without the siblings."""
    b = BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_with_siblings, checks=False, **RB)
    t = b["things_onshore_share"]["a.central"]["2026"]
    assert t["all"] == pytest.approx(420.0)
    assert t["heat"] == pytest.approx(278.65707434052763, rel=1e-12)
    assert t["road"] == pytest.approx(72.18225419664267, rel=1e-12)
    assert t["rest"] == pytest.approx(69.16067146282973, rel=1e-12)
    assert sorted(b["things_onshore_share"]) == sorted(b["things"])
    assert b["after2050_onshore_share"]["a.whole.central"] == pytest.approx(1290.0)
    assert len(b["after2050_onshore_share"]) == 50
    plain = BL.build(sizewell_b_close=2035, order="cheapest_first", runner=_stub_runner, checks=False, **RB)
    assert b["things"] == plain["things"] and b["after2050"] == plain["after2050"]
    assert "things_onshore_share" not in plain and "after2050_onshore_share" not in plain
