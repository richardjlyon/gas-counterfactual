"""The printed words of the forward model's cases, routes, settings, options and join (forward-spec.md §10, §11;
lessons log 49 and 69: printed words are figures, fit to print: no file path, no code name, no ISO date).

Seam: `gascf.forward.words.words(join_gw=...)`, and every word the block carries (`block.words()`)."""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from gascf.forward.demand import Reading

from gascf.forward import words as W

UNFIT = (r"\d{4}-\d{2}-\d{2}", r"[a-z]_[a-z]", r"\.py\b", r"data/", r"reference/", r"\bfwd\.")


def _fit(s: str) -> list[str]:
    return [p for p in UNFIT if re.search(p, s)]


@pytest.fixture(scope="module")
def w():
    return W.words(join_gw=9.782304698340752, route_demand="increases_only")


def test_every_case_route_setting_and_option_has_its_words(w):
    for c in ("whole", "less_heat", "less_road", "less_rest", "less_all"):
        assert f"fwd.words.case.{c}" in w
    for r in ("a", "b"):
        assert f"fwd.words.route.{r}" in w
    for s in ("central", "fuel_low", "fuel_high", "firm_w2010", "firm_beis_low", "firm_beis_high", "kit_desnz",
              "merit_off", "coal_life_ext"):
        assert f"fwd.words.setting.{s}" in w
    want = {8: (1, 2, 4, 5, 6), 9: (1, 2, 3, 4, 5), 10: (1, 2, 3), 11: (1, 2, 3, 4), 12: (1, 2, 3), 13: (1, 2, 3, 4),
            14: (1, 2)}                                     # 8.3 is the backup module's own words key
    for ch, opts in want.items():
        for o in opts:
            assert f"fwd.words.option.{ch}.{o}" in w, (ch, o)
    assert "fwd.words.option.8.3" not in w
    assert "fwd.words.join" in w


def test_options_say_run_or_waiting(w):
    assert "Run" in w["fwd.words.option.8.1"] and "Waits" in w["fwd.words.option.8.5"]
    assert "Run" in w["fwd.words.option.12.2"]
    for o in ("9.2", "9.3", "9.4", "10.2", "10.3", "13.4", "14.1"):     # S4: said plainly, no internal process word
        assert w[f"fwd.words.option.{o}"].count("Not run in this version: it waits on ") == 1, o
    assert "no demand of its own" in w["fwd.words.option.14.2"]


def test_the_join_words_carry_the_amount_read(w):
    assert "9.8 GW" in w["fwd.words.join"]
    assert "9.8 GW" not in W.words(join_gw=7.0, route_demand="increases_only")["fwd.words.join"]


def test_every_printed_word_is_fit_to_print(w):
    bad = {k: _fit(v) for k, v in w.items() if _fit(v)}
    assert bad == {}


def test_every_word_the_block_carries_is_fit_to_print():
    from gascf.forward import block
    bad = {k: _fit(v) for k, v in block.words(Reading("whole_2025", "off", "increases_only")).items() if _fit(v)}
    assert bad == {}


# -- item 6 of the fix (A-S2, A-S3, B-S4; C41, C46 to C50): every printed word of a built block, every label and
# every key's notes, and the release notes' text outside their headings, fit to print.

BANNED = {
    "a ruling": r"(?i)\bruling",
    "a decision number": r"\bC\d+\b",
    "a stage number": r"(?i)\bstage \d",
    "a test code": r"\b(J\d|R\d{1,2}|S\d{1,2}|B-?[RS]\d+|A-[RS]\d+)\b",
    "a function or variable name": r"\b[a-z]+_[a-z_]+\b|\w+\(\)",
    "an underscore": r"_",
    "a file path": r"\b(data|reference|src|out|tools|tests)/|\.(py|json|xlsx|tsv|md)\b",
    "for Richard": r"(?i)for Richard",
    "the cost of borrowing": r"(?i)the cost of borrowing",
    "a ticket": r"(?i)\bticket",
}


def _hits(text: str) -> list[str]:
    return [what for what, rx in BANNED.items() if re.search(rx, text)]


def _stub(route, case, setting, **_):
    from gascf.forward import runs as R
    years = {y: {"volume_twh": 300.0, "cost.total.real": 1000.0 - (0.0 if case == "whole" else 100.0)}
             for y in R.YEARS}
    return {"route": route, "case": case, "setting": setting, "years": years}


@pytest.fixture(scope="module")
def built():
    from gascf.forward import block
    from tools.figures_keys import forward as FK
    blk = block.build(sizewell_b_close=2035, order="cheapest_first", things_start="whole_2025", heat_plan="on",
                      route_demand="net", runner=_stub)
    keys = FK.values({"forward": blk})
    return blk, keys, dict(FK.DECLARED)


def test_no_printed_word_of_a_built_block_carries_a_ruling_code_name_or_path(built):
    blk, keys, meta = built
    bad = {k: _hits(v) for k, v in blk["words"].items() if _hits(v)}
    assert bad == {}


def test_no_label_or_note_of_a_built_block_carries_one(built):
    blk, keys, meta = built
    bad = {k: _hits(m["label"]) for k, m in blk["labels"].items() if _hits(m["label"])}
    bad.update({k: _hits(m["label"]) for k, m in meta.items() if _hits(m["label"])})
    bad.update({k: _hits(" ".join(m.get("notes", []))) for k, m in meta.items() if _hits(" ".join(m.get("notes", [])))})
    assert bad == {}


def test_the_release_notes_text_outside_its_headings_carries_none():
    from tools import forward_notes as N
    text = re.sub(r"\{\{[^{}]+\}\}", "9", N.TEMPLATE.read_text())
    lines = [ln for ln in text.splitlines() if not ln.startswith("#")]
    bad = {i: _hits(ln) for i, ln in enumerate(lines) if _hits(ln)}
    assert bad == {}


def test_the_rates_words_are_in_the_block(built):
    blk, _, _ = built
    assert "the return investors need" in blk["words"]["fwd.words.kit.rate"]


def test_the_weak_points_of_rulings_c41_c46_c48_and_c49_have_their_words(built):
    """C48: Sizewell B's 2035 read as closed from 1 January 2035: 1.198 GW (DUKES 2026 Table 5.11), about 6.7 TWh in
    2035 (Report No. 1's 2025 nuclear output, 33.0025 TWh, x 1,198 / 5,883 MW = 6.72)."""
    w = built[0]["words"]
    assert "nuclear plant" in w["fwd.words.weak.firm_credit_beis"] and "cheap" in w["fwd.words.weak.firm_credit_beis"]
    sb = w["fwd.words.weak.sizewell_b_2035"]
    assert "1 January 2035" in sb and "1.198 GW" in sb and "6.7 TWh" in sb
    assert "twice" in w["fwd.words.weak.coal_cut_standard"]
    assert "running pattern" in w["fwd.words.weak.new_block_mix"]


# -- the recheck's closing fixes F1 to F3: words that must follow the reading in force


def test_the_words_of_the_route_and_of_the_case_without_the_things_follow_the_routes_demand():
    """F1. Under the design's reading route a is the baseline plus the increases and the case without the things is
    the baseline; where the route is run at the Balanced Pathway's own demand, route a is the Pathway's own, and the
    case without the things is the baseline with the Pathway's decreases kept (route at pathway) or the baseline
    (net)."""
    io, rp, net = (W.words(join_gw=9.78, route_demand=r) for r in ("increases_only", "route_at_pathway", "net"))
    assert "the CCC's baseline demand plus what its Balanced Pathway adds" in io["fwd.words.route.a"]
    assert "the demand of the CCC's baseline" in io["fwd.words.case.less_all"]
    for w in (rp, net):
        assert "the CCC Balanced Pathway's own demand" in w["fwd.words.route.a"]
        assert "less what it saves" in w["fwd.words.route.a"]
    assert "the demand of the CCC's baseline" not in rp["fwd.words.case.less_all"]
    assert "with the Pathway's decreases" in rp["fwd.words.case.less_all"]
    # the key is shared by both routes' runs: case b's demand without the things is the CCC baseline's final demand
    # (case b's line less its things, which are the line less the baseline) under every reading
    assert "in case b, the CCC's baseline" in rp["fwd.words.case.less_all"]
    assert "the demand of the CCC's baseline" in net["fwd.words.case.less_all"]
    with pytest.raises(KeyError):
        W.words(join_gw=9.78, route_demand="gross")


def test_case_bs_starting_words_follow_the_routes_demand():
    """F1. Under the design's reading route a's own 2025 demand is the baseline's final demand plus the increases,
    275.4 + 8.1 = 283.5 TWh, a third figure case b could have started from. At the Pathway's own demand route a's
    2025 is 275.4 + 8.1 - 4.9 = 278.6 TWh, the Pathway's own final demand, where case b starts: no third figure."""
    from gascf.forward import demand as D
    io = D.case_b_start_words(reading=Reading("whole_2025", "off", "increases_only"))
    assert "283.5 TWh" in io and "not a final demand the CCC prints" in io
    for r in ("route_at_pathway", "net"):
        s = D.case_b_start_words(reading=Reading("whole_2025", "off", r))
        assert "283.5" not in s and "not a final demand the CCC prints" not in s
        assert "275.4 TWh" in s and "the same 278.6 TWh" in s


def test_the_words_for_heat_left_on_the_committees_figures_do_not_say_what_the_plan_does_not():
    """F2 (ruling C44): the plan's row says only "Cumulative heat pumps installed domestically"; it does not say
    whether new homes are in its count."""
    from gascf.forward import demand as D
    hp = D.reading_words(reading=Reading("whole_2025", "off", "increases_only"))["fwd.words.reading.heat_plan"]
    assert "is not like the plan's" not in hp
    assert "the plan does not say whether its count includes new homes" in hp


def test_the_two_factors_weak_point_is_printed_where_it_arises_and_only_there():
    """F3 (rulings C43, C45). Grown from the route's whole 2025 demand with the route the baseline plus the increases
    only, route a's 2025 demand is 275.40629 + 8.136 = 283.542 TWh and case b's 278.650, so Report No. 1's 264.899 TWh
    gives factors 0.93425 and 0.95065: case b's volume without the things is 0.95065 / 0.93425 - 1 = 1.8% larger than
    route a's, on 2050's baseline of 356.59 TWh 356.59 x (0.95065 - 0.93425) = 5.85 TWh."""
    from gascf.forward import demand as D
    w = D.reading_words(reading=Reading("whole_2025", "off", "increases_only"))["fwd.words.weak.two_factors"]
    assert "1.8% larger" in w
    twh = float(re.search(r"([0-9.]+) TWh in 2050", w).group(1))
    assert twh == pytest.approx(5.85, abs=0.06)
    assert "one volume" not in w and "Under either reading" not in w


# The check of the release candidate, R4: weak point 32 is one sentence for each pair of the things' start and the
# route's demand, each true of that pair. By hand from the dataset's rows (the CCC baseline's final demand 275.40629
# TWh in 2025 and 356.58970 in 2050; the Balanced Pathway's decreases 4.89258 and 22.79267; its final demand for 2025,
# where case b starts, 278.650) and Report No. 1's 2025 volume, 264.899 TWh:
# - the systems without the things: under the baseline plus the increases only and under the net reading, both routes'
#   is the CCC baseline; at the Pathway's own demand route a's keeps the decreases, 275.406 - 4.893 = 270.514 TWh in
#   2025 and 356.590 - 22.793 = 333.797 in 2050, case b's the baseline, 356.590;
# - grown from the route's whole 2025 demand, the two routes' whole 2025 demands are the Pathway's 278.650 under both
#   readings at its own demand: one factor, 264.899 / 278.650 = 0.95065; in 2050 333.797 x 0.95065 = 317.3 and
#   356.590 x 0.95065 = 339.0 TWh for Great Britain;
# - grown from its own 2025 demand: route a's 264.899 x 333.797 / 270.514 = 326.9, case b's 264.899 x 356.590 /
#   275.406 = 343.0 TWh in 2050; every case 264.899 in 2025.

def _two_factors(ts, rd):
    from gascf.forward import demand as D
    return D.reading_words(reading=Reading(ts, "off", rd))["fwd.words.weak.two_factors"]


def _figures(s):
    return [float(x) for x in re.findall(r"\b(\d+\.\d)\b", s)]


@pytest.mark.parametrize("ts,rd", [("whole_2025", "net"), ("as_written", "increases_only"), ("as_written", "net")])
def test_where_both_systems_without_the_things_are_the_baseline_and_one_factor_or_own_growth_they_are_one(ts, rd):
    w = _two_factors(ts, rd)
    assert "both the CCC's baseline, so they are one volume for Great Britain" in w
    assert "larger" not in w and "differ" not in w
    assert ("every case joins 2025 exactly" in w) == (ts == "as_written")
    assert ("one factor" in w) == (ts == "whole_2025")
    if ts == "whole_2025":
        assert _figures(w) == [278.6]


def test_grown_from_the_routes_whole_2025_demand_at_the_pathways_own_one_factor_two_demands():
    w = _two_factors("whole_2025", "route_at_pathway")
    assert "one factor" in w and "the same, the Balanced Pathway's 278.6 TWh" in w
    assert "route a's keeps the Balanced Pathway's decreases, case b's is the CCC's baseline" in w
    assert _figures(w) == [278.6, 333.8, 356.6, 317.3, 339.0]
    assert "one volume" not in w and "joins 2025 exactly" not in w


def test_grown_from_its_own_2025_demand_at_the_pathways_own_each_joins_2025_and_the_two_differ():
    w = _two_factors("as_written", "route_at_pathway")
    assert w.startswith("Each case is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case "
                        "joins 2025 exactly")
    assert "route a's keeps the Balanced Pathway's decreases, case b's is the CCC's baseline" in w
    assert _figures(w) == [333.8, 356.6, 326.9, 343.0]
    assert "one volume" not in w and "one factor" not in w


# -- the five inputs are fixed (reference/forward/settled_inputs.json, settled 24 November 2026): the release's words
# say what the model does, never that an input is open.

OPEN_WORDS = ("not settled", "no default", "named input", "once they are settled", "both are built",
              "Both are built")


V4_S45_START = "<!-- v4-s45 notes: made by tools/forward_notes.py, do not edit by hand -->"


def _changelog_entry() -> str:
    """The v4-s45 entry of the CHANGELOG down to its notes' marker line (the generated notes are remade from the
    export, not here; from v4-s46 the notes tool writes below the newer entry's marker)."""
    text = (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text()
    i = text.index("## v4-s45")
    return text[i:text.index(V4_S45_START)]


def test_the_notes_template_says_no_input_is_open():
    from tools import forward_notes as N
    t = N.TEMPLATE.read_text()
    assert [p for p in OPEN_WORDS if p in t] == []


def test_the_notes_template_says_the_five_fixed_values_in_words():
    """Typed from reference/forward/settled_inputs.json: Sizewell B 2035; cheapest first; each case from its own 2025
    demand; heat not scaled to the plan; the route at the Balanced Pathway's own demand, the things in full."""
    from tools import forward_notes as N
    para = next(p for p in N.TEMPLATE.read_text().split("\n\n") if p.startswith("Five inputs of every run are fixed"))
    for words in ("Sizewell B closes in 2035", "cheapest running cost first", "its own 2025 demand",
                  "not scaled to the government's plan", "the Balanced Pathway's own", "counted in full",
                  "built and tested but in no released run", "held in one input file"):
        assert words in para, words
    for old in ("whole 2025 demand, the heat part", "the route's demand the baseline plus the increases only;"):
        assert old not in para


def test_each_departure_line_on_the_five_says_the_other_value_is_in_no_released_run():
    from tools import forward_notes as N
    lines = N.TEMPLATE.read_text().splitlines()
    for start in ("- Sizewell B closes in 2035", "- The heat part is not scaled", "- Each case is grown from its own",
                  "- The route's demand is the Balanced Pathway's own", "- Every station, existing or new, runs"):
        hit = [ln for ln in lines if ln.startswith(start)]
        assert len(hit) == 1, start
        assert "built and tested but in no released run" in hit[0], start


def test_the_changelog_entry_says_where_the_five_are_held_and_that_nothing_is_set_by_hand():
    e = _changelog_entry()
    assert e.splitlines()[0].startswith("## v4-s45 (24 Nov 2026;")
    assert [p for p in OPEN_WORDS if p in e] == []
    assert "GASCF" not in e
    assert "settled_inputs.json" in e and "nothing set by hand" in e


def test_sizewell_bs_weak_point_says_it_closes_in_2035():
    from gascf.forward import block
    w = block._weak_words()["fwd.words.weak.sizewell_b_2035"]
    assert w.startswith("Sizewell B closes in 2035, read as closed from 1 January 2035")


# -- the check of the release candidate: the notes template's words under the five fixed values (R1, S1, S2, S3, S9)

def _template() -> str:
    from tools import forward_notes as N
    return N.TEMPLATE.read_text()


def test_the_opening_paragraph_gives_the_demand_rule_in_force():
    """R1: at the Balanced Pathway's own demand route a's demand is the baseline plus what the pathway adds less what
    it saves; case b's is a straight line to UK FIRES's 2050 figure."""
    para = next(p for p in _template().split("\n\n") if p.startswith("Report No. 1's engine"))
    assert ("demand follows, on route a, the Climate Change Committee's Balanced Pathway (its baseline plus what the "
            "pathway adds less what it saves), the things counted being what it adds, and in case b a straight line "
            "to UK FIRES's 2050 figure, each shaped by the Committee's hourly curves;") in para
    assert "baseline plus the electricity the things counted buy" not in para


def test_j1_c_says_the_step_was_accepted():
    """S1: the step went for a decision before the release and was accepted."""
    t = _template()
    assert ("which sent the result with its causes for a decision before the release; the step was accepted, and is "
            "printed here with its causes.") in t
    assert "which sends the result" not in t


def test_the_gas_delivery_line_says_which_onshore_years_it_decides():
    """S2: in route a's system without the things under the high fuel prices onshore wind passes in 2046 and 2047
    only with gas delivery (held to the run in test_fwd_release_checks)."""
    t = _template()
    assert "and in the system without the things onshore wind passes in 2046 and 2047 only with it." in t
    assert "stops later" not in t


def test_the_decreases_are_said_one_way():
    """S3: the baseline plus the increases less the decreases, as the reading's own words."""
    t = _template()
    assert "the baseline plus the increases and the decreases" not in t
    assert "- The route's demand is the Balanced Pathway's own, the baseline plus the increases less the decreases," in t


def test_weak_point_2_prints_no_empty_clause():
    """S9: no existing combined-cycle station closes in any run at the whole demand in any year to 2050 (held to the
    run in test_fwd_release_checks), so the clause says none, with no figure of nil."""
    wp2 = next(ln for ln in _template().splitlines() if ln.startswith("2. Keeping or closing"))
    assert "plant.closed" not in wp2
    assert wp2.endswith("no existing combined-cycle station closes before the end of 2050, and none closes at the end "
                        "of 2050 under the high fuel prices either.")


# -- aios-harness#310: the notes' section on the onshore-only grid. Its four typed sizes are held to hand sums on the
# released v4-s45 figures (the grid key does not move in v4-s46: tests/test_no_v4_s45_figure_moves.py) and the saved
# cells; the whole run's own are held in tests/test_fwd_release_checks.py. By hand: route a, whole, central, the grid
# 2026 to 2050 on v4-s45's key 82,938.398 £m; calendar 2025's whole share 0.229652, onshore only 0.095638, owners
# alone 0.096256, the floor 0.015302 (tests/test_fwd_stations_share.py): owners alone 82,938.398 x (1 - 0.096256) /
# (1 - 0.229652) = 97,300.29 against 97,366.78, £66m less; the floor 106,016.13, £8,649m more; the same pounds
# 371.2336 £m cash over the Clock export's 2,438.9489 = 15.22%, the grid 82,938.398 x (2,438.9489 - 371.2336) /
# 1,878.8394 = £91,276m.

def _onshore_section() -> str:
    t = _template()
    return t[t.index("### The high-voltage grid on the onshore-only share"):]


def test_the_notes_have_a_section_on_the_onshore_only_grid():
    sec = _onshore_section()
    assert "{{fwd.words.networks.grid_onshore_share|s}}" in sec
    for k in ("fwd.check.networks_base_2025.grid_onshore_share_gbp_m", "fwd.check.networks_base_2025.grid_gbp_m",
              "fwd.check.stations_share_2025.owners_only", "fwd.check.stations_share_2025.onshore_local_only",
              "fwd.check.stations_share_2025.same_pounds",
              "fwd.a.central.things.all.onshore_share.real@2050", "fwd.a.whole.central.cost.total.onshore_share.real"):
        assert k in sec, k
    for y in range(2026, 2051):                                   # the sums each way run over every year
        assert f"fwd.a.whole.central.cost.grid.onshore_share.real@{y}" in sec
        assert f"fwd.a.whole.central.cost.grid.real@{y}" in sec


def _hand():
    import json
    import math
    k = json.loads((Path(__file__).resolve().parents[1] / "out/figures/v4-s45.json").read_text())["keys"]
    g = math.fsum(k["fwd.a.whole.central.cost.grid.real"]["value"].values())
    w, on, ow, lo = 0.22965199267518063, 0.09563837700196559, 0.0962559522752541, 0.015301534971528145
    r = lambda s: g * (1 - s) / (1 - w)
    pounds = 0.25 * (1057.9547191779582 - 693.8488199252938) + 0.75 * (1129.3452566569988 - 755.7356918678718)
    return {"owners_less": r(on) - r(ow), "floor_more": r(lo) - r(on), "pounds": pounds, "on_grid": r(on),
            "pounds_share": pounds / 2438.94886611, "pounds_grid": g * (2438.94886611 - pounds) / 1878.8393989736628}


def test_the_sections_typed_sizes_are_the_hand_sums():
    h, sec = _hand(), _onshore_section()
    assert round(h["owners_less"]) == 66 and "the high-voltage grid £66m less" in sec
    assert round(h["floor_more"]) == 8649 and "the high-voltage grid would be £8,649m more" in sec
    assert f"£{h['pounds']:.2f}m in 2025, in cash" in sec and h["pounds"] == pytest.approx(371.23, abs=0.005)
    assert round(h["pounds_share"], 6) == 0.152211                         # printed by its key, not typed (S3)
    assert "{{fwd.check.stations_share_2025.same_pounds|.2%}} of the normal system's grid" in sec
    assert "15.22%" not in sec
    assert f"would come to £{h['pounds_grid']:,.0f}m" in sec and round(h["pounds_grid"]) == 91276
    # its direction and size (S3): 97,366.78 - 91,276.02 on the onshore-only share
    assert round(h["on_grid"] - h["pounds_grid"]) == 6091
    assert "would come to £91,276m, £6,091m less than on the onshore-only share." in sec


def test_weak_point_2_gives_its_direction_as_the_cells_bear_it():
    """The check's S2: the adjustment is negative for every generator (tests/test_fwd_stations_share.py), so the
    direction holds where offshore farms' wider charges outweigh their part of it, and the low reading is a floor
    only while onshore stations' own wider charges outweigh theirs."""
    wp2 = next(ln for ln in _onshore_section().splitlines() if ln.startswith("2. "))
    assert ("so they stay in the share taken off: where their wider charges outweigh their part of the adjustment, as "
            "the Scottish zones' tariffs do, a share for the onshore network alone would be lower still and the "
            "normal system's grid dearer.") in wp2
    assert wp2.endswith("it is a floor while onshore power stations' own wider charges outweigh their part of the "
                        "adjustment.")
    assert "The floor, if" not in wp2


# -- aios-harness#310: the v4-s46 entry. The v4-s45 entry stays as released (its sha256 at a6f1b81, from its heading
# to the v4-s44 heading: 56d4c3af...ac2e); the notes tool writes below v4-s46's own marker.

def _changelog() -> str:
    return (Path(__file__).resolve().parents[1] / "CHANGELOG.md").read_text()


def test_the_v4_s45_entry_is_as_released():
    import hashlib
    t = _changelog()
    e = t[t.index("## v4-s45"):t.index("## v4-s44")]
    assert hashlib.sha256(e.encode()).hexdigest() == "56d4c3afdf3d8ea883556eafc226f8f2b9047cfe4cf1c01c09978d799f43ac2e"


def test_the_v4_s46_entry_is_as_released_and_the_notes_went_below_its_marker():
    """v4-s47 (aios-harness#311), rewritten on purpose: until v4-s46 the v4-s46 entry headed the CHANGELOG and the
    notes command wrote below its marker; now v4-s47's does (tests/test_changelog_v4_s47.py), and the v4-s46 entry,
    released, is held byte for byte (its sha256 at tag v4-s46), its notes below its own marker as released."""
    import hashlib
    t = _changelog()
    heads = [ln for ln in t.splitlines() if ln.startswith("## ")]
    assert heads[3].startswith("## v4-s46 (29 Nov 2026; new keys only") and heads[4].startswith("## v4-s45")
    assert "no figure of v4-s45 moves" in heads[3]
    whole = t[t.index("## v4-s46"):t.index("## v4-s45")]
    assert hashlib.sha256(whole.encode()).hexdigest() == "caaf6a0709cdd9054dd35aad1468aac4713e22cf529874313e42288eac798beb"
    start, end = "<!-- v4-s46 notes: made by tools/forward_notes.py, do not edit by hand -->", "<!-- v4-s46 notes end -->"
    assert t.index("## v4-s46") < t.index(start) < t.index(end) < t.index("## v4-s45")
    e = t[t.index("## v4-s46"):t.index(start)]
    for words in ("onshore_share.real", "fwd.check.stations_share_2025.", "grid_onshore_share_gbp_m",
                  "tests/test_no_v4_s45_figure_moves.py", "197 keys",
                  "`.same_pounds`"):
        assert words in e, words
    assert [p for p in OPEN_WORDS if p in e] == [] and "Richard" not in e
    # the high fuel prices build offshore wind (tests/test_fwd_release_checks.py): the header says so, as the sentence
    flat = " ".join(e.split())
    assert "has no offshore wind" not in flat
    assert "starts with no offshore wind (it builds some only under the high fuel prices" in flat
    assert "(a low reading: the onshore local tariffs alone)" in flat and "floor" not in flat      # the check's S2
    assert "- Basis \"modelled\" and status \"PENDING\", as the other forward keys.\n" in e      # S4: as v4-s45's,
    assert "aios-harness" not in e and "ticket" not in e                                          # no ticket named
