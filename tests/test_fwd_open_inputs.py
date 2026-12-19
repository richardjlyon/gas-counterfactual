"""The five open inputs of a run (rulings C18, C38, C43, C44, C45; C51), each with no default.

Seam: `gascf.forward.runs.run`, `gascf.forward.block.build` and the block registered with `export_v4`
(`block.export_block`, which reads the five from the environment, one reader for all five).

The three inputs added after the separate check of the build, at their "as built" values (the things' starting point
`whole_2025`, the plan's scaling of heat `off`, the route's demand `increases_only`), change no figure: a real run of
route a, less heat, central, under `existing_first` (which the mend of C40 does not touch), for 2026 and 2027, is held
to the values of the block made at commit 273bcea on the Mac Mini (`~/w288/s4/b-ef-2035.json`, run
`a.less_heat.central`, Sizewell B 2035), typed here as that block prints them.
"""
from __future__ import annotations

import pytest

from gascf.forward import block as BL
from gascf.forward import runs as R

AS_BUILT = {"things_start": "whole_2025", "heat_plan": "off", "route_demand": "increases_only"}

# ~/w288/s4/b-ef-2035.json, runs["a.less_heat.central"][year]: cost.total.real, volume_twh, price_gbp_mwh
OLD = {2026: (33830.14524558038, 269.22160992621735, 65.51077005043838),
       2027: (32171.8696528469, 277.0696430352934, 56.59836318021223)}


def test_with_the_three_new_inputs_as_built_no_figure_moves():
    out = R.run("a", "less_heat", "central", sizewell_b_close=2035, order="existing_first", years=range(2026, 2028),
                **AS_BUILT)
    for y, (total, vol, price) in OLD.items():
        q = out["years"][y]
        assert q["cost.total.real"] == pytest.approx(total, rel=1e-9)
        assert q["volume_twh"] == pytest.approx(vol, rel=1e-12)
        assert q["price_gbp_mwh"] == pytest.approx(price, rel=1e-9)


@pytest.mark.parametrize("missing", ["things_start", "heat_plan", "route_demand"])
def test_a_run_without_one_of_the_new_inputs_stops(missing):
    given = {k: v for k, v in AS_BUILT.items() if k != missing}
    with pytest.raises(TypeError):
        R.run("a", "whole", "central", sizewell_b_close=2035, order="existing_first", years=range(2026, 2027),
              **given)


@pytest.mark.parametrize("name,bad", [("things_start", "whole"), ("heat_plan", "yes"), ("route_demand", "gross")])
def test_a_run_with_a_value_not_built_stops(name, bad):
    with pytest.raises(ValueError):
        R.run("a", "whole", "central", sizewell_b_close=2035, order="existing_first", years=range(2026, 2027),
              **{**AS_BUILT, name: bad})


def _stub_runner(route, case, setting, *, sizewell_b_close, order, things_start, heat_plan, route_demand):
    years = {y: {"volume_twh": 300.0, "cost.total.real": 1000.0 - (0 if case == "whole" else 100.0),
                 "price_gbp_mwh": 60.0, "check.supply_identity": 0.0} for y in R.YEARS}
    return {"route": route, "case": case, "setting": setting, "years": years}


def test_the_block_records_all_five_and_has_no_default_for_any():
    blk = BL.build(sizewell_b_close=2055, order="existing_first", things_start="as_written", heat_plan="on",
                   route_demand="net", runner=_stub_runner, checks=False)
    m = blk["meta"]
    assert (m["sizewell_b_close"], m["order"], m["things_start"], m["heat_plan"], m["route_demand"]) == (
        2055, "existing_first", "as_written", "on", "net")
    for missing in AS_BUILT:
        with pytest.raises(TypeError):
            BL.build(sizewell_b_close=2035, order="existing_first", runner=_stub_runner, checks=False,
                     **{k: v for k, v in AS_BUILT.items() if k != missing})


# reference/forward/settled_inputs.json, typed by hand from the file (settled 24 November 2026)
SETTLED = {"sizewell_b_close": 2035, "order": "cheapest_first", "things_start": "as_written", "heat_plan": "off",
           "route_demand": "route_at_pathway"}


def test_the_settled_inputs_are_read_from_their_file():
    assert BL.settled_inputs() == SETTLED
    assert BL.SETTLED_INPUTS.relative_to(BL.ROOT).as_posix() == "reference/forward/settled_inputs.json"



def _write(tmp_path, inputs):
    import json
    p = tmp_path / "settled_inputs.json"
    p.write_text(json.dumps({"about": "x", "inputs": {k: {"value": v, "what": "x"} for k, v in inputs.items()}}))
    return p


@pytest.mark.parametrize("missing", list(SETTLED))
def test_the_reader_refuses_a_file_without_any_one_of_the_five(tmp_path, missing):
    p = _write(tmp_path, {k: v for k, v in SETTLED.items() if k != missing})
    with pytest.raises(BL.SettledInputRefused, match=missing):
        BL.settled_inputs(p)


@pytest.mark.parametrize("name,bad", [("sizewell_b_close", 2040), ("sizewell_b_close", "2035"),
                                      ("order", "new_first"), ("things_start", "whole"), ("heat_plan", "yes"),
                                      ("route_demand", "gross")])
def test_the_reader_refuses_a_value_not_built(tmp_path, name, bad):
    p = _write(tmp_path, {**SETTLED, name: bad})
    with pytest.raises(BL.SettledInputRefused, match=name):
        BL.settled_inputs(p)


def test_the_reader_takes_any_value_built(tmp_path):
    other = {"sizewell_b_close": 2055, "order": "existing_first", "things_start": "whole_2025", "heat_plan": "on",
             "route_demand": "net"}
    assert BL.settled_inputs(_write(tmp_path, other)) == other

# Names an earlier build read the five from; an export must ignore them, and any other variable.
OLD_NAMES = ("GASCF_" + n for n in ("SIZEWELL_B_CLOSE", "RUN_ORDER", "THINGS_START", "HEAT_PLAN", "ROUTE_DEMAND"))


def test_an_export_takes_the_files_values_whatever_the_environment_holds(monkeypatch):
    for var, v in zip(OLD_NAMES, ("2055", "existing_first", "whole_2025", "on", "increases_only")):
        monkeypatch.setenv(var, v)
    monkeypatch.setattr(BL, "build", lambda **k: k)
    assert BL.export_block({}) == SETTLED


def test_an_export_refuses_a_file_it_would_refuse(monkeypatch, tmp_path):
    monkeypatch.setattr(BL, "SETTLED_INPUTS", _write(tmp_path, {**SETTLED, "order": "new_first"}))
    monkeypatch.setattr(BL, "build", lambda **k: k)
    with pytest.raises(BL.SettledInputRefused, match="order"):
        BL.export_block({})


def test_c40_leaves_existing_first_alone_in_a_year_new_plant_runs():
    """C40 touches cheapest_first only: route a, whole, central, existing_first, 2031 (new combined-cycle plant 6.75 GW
    making 13.47 TWh) equals the 273bcea block (`~/w288/s4/b-ef-2035.json`: cost.total.real 62,896.10823328137, the
    price 128.69874328435554, new CCGT 13.47077487716065 TWh)."""
    q = R.run("a", "whole", "central", sizewell_b_close=2035, order="existing_first", years=range(2026, 2032),
              **AS_BUILT)["years"][2031]
    assert q["cost.total.real"] == pytest.approx(62896.10823328137, rel=1e-9)
    assert q["price_gbp_mwh"] == pytest.approx(128.69874328435554, rel=1e-9)
    assert q["plant.ccgt_new.twh"] == pytest.approx(13.47077487716065, rel=1e-9)
