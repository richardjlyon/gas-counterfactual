"""The year loop, the runs and the things' electricity (forward-spec.md §3, §4, §7, §10, §11; rulings C18, C28,
C31, C34; R4 and R7).

Seam: `gascf.forward.runs`' public functions (`SETTINGS`, `setting_inputs`, `start_state`, `run`, `things`).

Most tests here run the loop on SMALL MADE-UP INPUTS (`Made`, below): a flat 8,760-hour curve with a daily swing,
flat kept output, a few years; the stations, kit, fuel paths, merit build and keeping-or-closing are the real stage 1
to 3 modules. Expected values are hand sums typed from those made-up numbers and from the run file's printed fields
(v4-s43: the margin 0.07377049180327869, the interconnectors' contracted 6.958939999999999 GW, the `own` term
2.3110595517612382 GW; the join, ruling C31, 9.782304698340752 GW; fleet["2025"] new block: OCGT 7.4698711102539965
GW and spare 0.565076584417374 GW, no new CCGT or coal). One short real run (two years, route a, whole, central)
checks the plumbing against the real inputs.
"""
from __future__ import annotations

import math

import pytest

from gascf.forward import runs as R

MARGIN, CONTRACTED, OWN, JOIN = 0.07377049180327869, 6.958939999999999, 2.3110595517612382, 9.782304698340752
N = 8760

# The readings of the demand as built at 8e08986 (C43, C44, C45), passed by name like Sizewell B's year.
RB = {"things_start": "whole_2025", "heat_plan": "off", "route_demand": "increases_only"}


def _curve(mean_gw: float, swing_gw: float) -> list[float]:
    return [mean_gw + swing_gw * math.sin(2 * math.pi * (h % 24) / 24) for h in range(N)]


class Made(R.Inputs):
    """Made-up inputs: demand curve mean 30 GW, daily swing 5 GW, 1987 curve 1 GW higher, 2010 the same as 2012;
    nuclear 3 GW, imports 2 GW, hydro 0.4 GW flat; no pumped storage; volume 262.8 TWh (30 x 8.76) every year."""

    def __init__(self, mean_gw=30.0):
        self.mean = mean_gw

    def demand(self, route, case, year, reading):
        return {"demand_twh": self.mean * 8.76 / 0.9, "volume_twh": self.mean * 8.76,
                "parts_twh": {"heat": 1.0, "road": 2.0, "rest": 3.0}}

    def curves(self, route, case, year, reading):
        c = _curve(self.mean, 5.0)
        return {2012: c, 1987: [x + 1.0 for x in c], 2010: c}

    def kept(self, year, curve, sizewell_b_close):
        z = [0.0] * N
        return {"nuclear": [3000.0] * N, "imports": [2000.0] * N, "hydro": [400.0] * N, "pumped_storage": z,
                "pumping": z}

    def nuclear_gw(self, year, sizewell_b_close):
        return 3.0


@pytest.fixture(scope="module")
def made_run():
    return R.run("a", "whole", "central", sizewell_b_close=2035, order="existing_first", **RB,
                 years=range(2026, 2029), inputs=Made())


def test_settings_change_exactly_what_section_11_says():
    """Each setting against `central`: the inputs that differ, typed from §11's table."""
    want = {"central": {}, "fuel_low": {"fuel_case": "low"}, "fuel_high": {"fuel_case": "high"},
            "firm_w2010": {"standard": "firm_w2010"}, "firm_beis_low": {"backup": "beis_low"},
            "firm_beis_high": {"backup": "beis_high"}, "kit_desnz": {"price_list": "kit_desnz"},
            "merit_off": {"merit_on": False}, "coal_life_ext": {"coal_life_ext": True}}
    assert list(R.SETTINGS) == list(want)
    base = R.setting_inputs("central")
    assert base == {"price_list": "central", "fuel_case": "reference", "standard": "central", "backup": "nea",
                    "merit_on": True, "coal_life_ext": False}
    for name, diff in want.items():
        s = R.setting_inputs(name)
        assert {k: v for k, v in s.items() if base[k] != v} == diff, name


def test_fifty_runs():
    rs = R.run_list()
    assert len(rs) == 50
    assert sum(1 for r in rs if r[0] == "a") == 45 and {r[2] for r in rs if r[0] == "b"} == {"central"}
    assert {r[1] for r in rs} == {"whole", "less_heat", "less_road", "less_rest", "less_all"}


def test_sizewell_b_has_no_default():
    with pytest.raises(TypeError):
        R.run("a", "whole", "central", order="existing_first", **RB, years=range(2026, 2027), inputs=Made())   # noqa
    with pytest.raises(ValueError):
        R.run("a", "whole", "central", sizewell_b_close=None, order="existing_first", **RB, years=range(2026, 2027),
              inputs=Made())


def test_the_order_has_no_default():
    """C38: the order the stations run in is a named input of every run, no default, one of the two."""
    with pytest.raises(TypeError):
        R.run("a", "whole", "central", sizewell_b_close=2035, **RB, years=range(2026, 2027), inputs=Made())   # noqa
    with pytest.raises(ValueError):
        R.run("a", "whole", "central", sizewell_b_close=2035, order="new_first", **RB, years=range(2026, 2027),
              inputs=Made())
    assert R.ORDERS == ("existing_first", "cheapest_first")


def test_identities_every_year(made_run):
    """R4: the fleet's output + kept output (hydro with it) + the merit block = the volume within 0.5%; the cost parts
    add to cost.total; kept output's money is in cost.kept only (R7's planted fault: kept output in both)."""
    for y, q in made_run["years"].items():
        supply = q["plant.fleet.twh"] + q["plant.kept.twh"] + q["plant.hydro.twh"] + q["merit.twh"]
        assert supply == pytest.approx(q["volume_twh"], rel=5e-3), y
        assert q["volume_twh"] == pytest.approx(262.8, rel=1e-12)
        parts = sum(q[f"cost.{p}.real"] for p in R.COST_PARTS)
        assert q["cost.total.real"] == pytest.approx(parts, rel=1e-12), y
        assert R.COST_PARTS == ("power", "kept", "merit_plant", "merit_system", "grid", "local", "balancing",
                                "metering", "supplier")
        d = q["check.power_parts"]
        assert q["cost.power.real"] == pytest.approx(d["existing"] + d["hydro"] + d["new"] + d["spare"]
                                                     + d["shortfall_paid"], rel=1e-12), y
        assert q["cost.kept.real"] == pytest.approx(d["kept"], rel=1e-12)


def test_the_standard_carries_the_join_and_the_peaks(made_run):
    """2026, made-up curve: sizing peak = 35 (the curve's top) - 3 (nuclear) + 9.7823 (C31) = 41.7823 GW; under
    central the larger of x 1.0738 and the 1987 hour (36 - 3 + 9.7823), so 44.8646; less 6.9589 contracted."""
    q = made_run["years"][2026]
    sp = 35.0 - 3.0 + JOIN
    assert q["firm.sizing_peak_gw"] == pytest.approx(sp, abs=1e-6)
    assert q["firm.sized_on_gw"] == pytest.approx(max(sp * (1 + MARGIN), 36.0 - 3.0 + JOIN), abs=1e-6)
    assert q["firm.required_gw"] == pytest.approx(sp * (1 + MARGIN) - CONTRACTED, abs=1e-6)
    assert q["firm.listed_required_gw"] == pytest.approx(sp * (1 + MARGIN) - CONTRACTED - OWN, abs=1e-6)
    assert q["peak_gw"] == pytest.approx(35.0, abs=1e-6) and q["peak_1in20_gw"] == pytest.approx(36.0, abs=1e-6)
    assert q["peak_w2010_gw"] == pytest.approx(35.0, abs=1e-6)


def test_a_station_closed_this_year_runs_this_year_and_is_gone_next(made_run):
    """R7's planted fault, a closing applied within the same year: the stations closed in 2026 are in 2026's fleet
    and not in 2027's."""
    y26, y27 = made_run["years"][2026], made_run["years"][2027]
    closed = sum(y26[f"plant.closed.{k}.gw"] for k in R.EXISTING_KINDS)
    assert closed > 0
    before = sum(y26[f"plant.{k}.gw"] for k in R.EXISTING_KINDS)
    after = sum(y27[f"plant.{k}.gw"] for k in R.EXISTING_KINDS)
    assert after == pytest.approx(before - closed, abs=1e-9)


def test_new_spend_is_the_capital_of_the_rise_over_the_year_before(made_run):
    """2026's rise is over v4-s43's 2025 new block (OCGT 7.4699 + spare 0.5651 GW, no CCGT or coal): each kind's
    rise, floored at nil, times its overnight capital."""
    ys = made_run["years"]
    prev = {"ccgt": 0.0, "coal": 0.0, "ocgt": 7.4698711102539965 + 0.565076584417374}
    for y in (2026, 2027, 2028):
        q = ys[y]
        new = {"ccgt": q["plant.ccgt_new.gw"], "coal": q["plant.coal_new.gw"],
               "ocgt": q["plant.ocgt_new.gw"] + q["plant.spare.gw"]}
        cap = q["check.capital_gbp_kw"]
        want = sum(max(0.0, new[k] - prev[k]) * 1e6 * cap[k] for k in new) / 1e6
        assert q["cost.power.new_spend.real"] == pytest.approx(want, rel=1e-12, abs=1e-9), y
        prev = new


def test_the_merit_blocks_credit_is_taken_off_before_spare_plant_is_bought():
    """R7's planted fault, spare plant bought for the merit block's firm capacity while NEA's back-up row is paid:
    1,000 MW of onshore wind standing from 2030 (load factor 0.4 made up), so in 2031 the sizing peak is lower by its
    credit, cc_mix x 0.4 / LF_mix per kW, cc_mix and LF_mix the fleet's of the year before."""
    from gascf.forward import merit as M
    st = R.start_state()
    plant = M.MeritPlant("onshore_wind", 2030, 1000.0, 25, 0.4, 70.0, 1200.0)
    st = R.State(survivors=st.survivors, standing=(plant,), m8=st.m8, new_mw=st.new_mw)
    out = R.run("a", "whole", "merit_off", sizewell_b_close=2035, order="existing_first", **RB,
                years=range(2031, 2032), inputs=Made(), state=st)
    q = out["years"][2031]
    m8 = st.m8
    credit = 1.0 * m8["derating"] * 0.4 / m8["load_factor"]
    assert q["merit.credit_gw"] == pytest.approx(credit, rel=1e-12)
    assert q["firm.sizing_peak_gw"] == pytest.approx(35.0 - 3.0 + JOIN - credit, abs=1e-6)
    assert q["merit.twh"] == pytest.approx(1.0 * 0.4 * 8.76, rel=1e-12)
    assert q["firm.backup_nea.real"] > 0


def test_a_share_above_30_percent_stops_with_its_numbers():
    """C34: standing wind and solar above 30% of a case's volume stops the run, with its numbers."""
    from gascf.forward import merit as M
    st = R.start_state()
    big = M.MeritPlant("solar", 2030, 100_000.0, 35, 0.11, 60.0, 500.0)      # 96.4 TWh of 262.8: 36.7%
    st = R.State(survivors=st.survivors, standing=(big,), m8=st.m8, new_mw=st.new_mw)
    with pytest.raises(R.ShareAbove30) as e:
        R.run("a", "less_all", "merit_off", sizewell_b_close=2035, order="existing_first", **RB,
              years=range(2031, 2032), inputs=Made(), state=st)
    assert e.value.numbers["year"] == 2031 and e.value.numbers["case"] == "less_all"
    assert e.value.numbers["share"] == pytest.approx(100 * 0.11 * 8.76 / 262.8, rel=1e-9)


def test_things_two_runs_and_the_shares():
    """T1 and T2 by hand: whole 100, less_all 60, less_heat 80, less_road 90, less_rest 95 (£m): the things 40;
    s = 20, 10, 5; shares 40 x 20/35, 40 x 10/35, 40 x 5/35, adding to 40 exactly."""
    t = R.things({"whole": {2030: 100.0}, "less_all": {2030: 60.0}, "less_heat": {2030: 80.0},
                  "less_road": {2030: 90.0}, "less_rest": {2030: 95.0}})[2030]
    assert t["all"] == 40.0
    assert t["heat"] == pytest.approx(40 * 20 / 35) and t["road"] == pytest.approx(40 * 10 / 35)
    assert t["rest"] == pytest.approx(40 * 5 / 35)
    assert t["heat"] + t["road"] + t["rest"] == pytest.approx(t["all"], abs=1e-12)    # planted fault: parts not adding


def test_things_refuse_a_zero_split():
    with pytest.raises(ValueError):
        R.things({"whole": {2030: 100.0}, "less_all": {2030: 60.0}, "less_heat": {2030: 100.0},
                  "less_road": {2030: 100.0}, "less_rest": {2030: 100.0}})


def test_volume_is_grown_by_final_demand_not_gross():
    """R7's planted fault: route a's 2050 volume is v4-s43's 2025 volume x the route's 2050 demand (the CCC baseline's
    final demand plus the parts, 714.9 TWh in stage 1's notes) over its 2025 demand (283.5498 TWh); the Balanced
    Pathway's gross-against-final gap in 2050 is 9.63 TWh, which a gross volume would add."""
    d = R.Inputs().demand("a", "whole", 2050, R.D.Reading(**RB))
    assert d["demand_twh"] == pytest.approx(714.9, abs=0.05)
    assert d["volume_twh"] == pytest.approx(264.899257 * d["demand_twh"] / 283.5498, rel=1e-4)
    assert d["volume_twh"] == pytest.approx(667.9, abs=0.1)


def test_a_short_real_run_holds_its_identities():
    """Route a, whole, central, 2026 and 2027, the real inputs: the volume, the supply identity and the cost parts."""
    out = R.run("a", "whole", "central", sizewell_b_close=2035, order="cheapest_first", years=range(2026, 2028), **RB)
    for y, q in out["years"].items():
        supply = q["plant.fleet.twh"] + q["plant.kept.twh"] + q["plant.hydro.twh"] + q["merit.twh"]
        assert supply == pytest.approx(q["volume_twh"], rel=5e-3), y
        assert q["cost.total.real"] == pytest.approx(sum(q[f"cost.{p}.real"] for p in R.COST_PARTS), rel=1e-12)
        assert q["merit.twh"] == 0.0                                     # nothing before 2030 (M5)
        assert 0 < q["price_gbp_mwh"] < 200


def test_the_coal_cut_and_who_sets_the_price(made_run):
    """C35's cut is given by year (1.0: the made-up 30 GW year never needs it); the hours each kind sets the price add
    to the year's 8,760, and the price in those hours is that kind's running cost; the run records its order."""
    for y, q in made_run["years"].items():
        assert q["check.coal_running_cut"] == 1.0
        hrs = {k: q[f"price_setter_hours.{k}"] for k in R.SETTERS}
        assert sum(hrs.values()) == 8760, y
        for k in R.SETTERS:
            if k != "none":
                assert q[f"plant.{k}.running_cost_gbp_mwh"] > 0, (y, k)
        assert q["plant.oil.running_cost_gbp_mwh"] > q["plant.ccgt_new.running_cost_gbp_mwh"]
    assert made_run["order"] == "existing_first"


def test_both_orders_hold_the_identities_on_a_full_year():
    """A made-up year (2031) whose demand (mean 45 GW, swing 5 GW) outruns the plant Britain has: under each order
    supply meets the volume within 0.5% and the parts add to cost.total; under cheapest_first new plant can set the
    price, under existing_first the price is no lower than the dearest existing block running."""
    out = {}
    for o in R.ORDERS:
        r = R.run("a", "whole", "central", sizewell_b_close=2035, order=o, years=range(2031, 2032), **RB,
                  inputs=Made(mean_gw=45.0))
        q = r["years"][2031]
        supply = q["plant.fleet.twh"] + q["plant.kept.twh"] + q["plant.hydro.twh"] + q["merit.twh"]
        assert supply == pytest.approx(q["volume_twh"], rel=5e-3), o
        assert q["cost.total.real"] == pytest.approx(sum(q[f"cost.{p}.real"] for p in R.COST_PARTS), rel=1e-12)
        out[o] = q
    assert out["cheapest_first"]["price_gbp_mwh"] <= out["existing_first"]["price_gbp_mwh"]


def test_c40_on_a_full_year_new_plant_within_its_de_rated_capacity_and_no_hour_unserved():
    """C40 on the made-up full year (2031, mean 45 GW): under cheapest_first new combined-cycle plant makes no more than
    its capacity x ECR's CCGT factor (0.9047928565664226) x 8,760 hours, and the year's supply meets demand in every
    hour (the dispatch stops on an hour it cannot serve; the supply identity holds)."""
    r = R.run("a", "whole", "central", sizewell_b_close=2035, order="cheapest_first", years=range(2031, 2032), **RB,
              inputs=Made(mean_gw=45.0))
    q = r["years"][2031]
    assert q["plant.ccgt_new.gw"] > 0
    assert q["plant.ccgt_new.twh"] <= q["plant.ccgt_new.gw"] * 0.9047928565664226 * 8.76 * (1 + 1e-12)
    assert q["check.supply_identity"] == pytest.approx(0.0, abs=5e-3)


def test_each_year_gives_the_grid_and_the_total_on_the_onshore_only_share_beside(made_run):
    """aios-harness#310: the grid on the onshore-only share is the old grid x (1 - 0.095638) / (1 - 0.229652) =
    x 1.1739650319062978 (by hand, tests/test_fwd_stations_share.py), and the sibling total is the old total with the
    grid on it, every other part as now; the old quantities are unchanged."""
    for y, q in made_run["years"].items():
        assert q["cost.grid.onshore_share.real"] == pytest.approx(q["cost.grid.real"] * 1.1739650319062978,
                                                                  rel=1e-12), y
        assert q["cost.total.onshore_share.real"] == pytest.approx(
            q["cost.total.real"] - q["cost.grid.real"] + q["cost.grid.onshore_share.real"], rel=1e-12), y
        assert q["cost.total.real"] == pytest.approx(math.fsum(q[f"cost.{p}.real"] for p in R.COST_PARTS), rel=1e-15)
