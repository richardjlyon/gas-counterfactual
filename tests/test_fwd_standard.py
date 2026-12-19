"""The reliability standard (forward-spec.md 2.9, ruling C5).

Seam: `gascf.forward.standard.requirement(...)`. The year's curves and the hourly kept output (nuclear and pumped
storage) and the merit block's credit come in as arguments (stages 2 and 3 supply them). The margin, the
interconnectors' contracted firm capacity and the `own` term are v4-s43's 2025 values, read from the released run
file: `fleet["2025"].margin_fraction` 0.07377049180327869, `.imports_contracted_gw` 6.958939999999999,
`firm_capacity["2025"].gasonly_cm_split_gw.unlisted_gw` 2.3110595517612382 (items-1-16.md items 10 and 14).
Expected values are hand sums from those printed fields."""
from __future__ import annotations

import pytest

M, IC, OWN = 0.07377049180327869, 6.958939999999999, 2.3110595517612382


@pytest.fixture(scope="module")
def S():
    from gascf.forward import standard
    return standard


def curves(c12, c87=None, c10=None):
    return {2012: c12, 1987: c87 or c12, 2010: c10 or c12}


def test_no1s_rule_reproduces_v4_s43s_2025_requirement(S):
    """Item 10's hand check: 47.53985882 × 1.07377049 − 6.95894 = 44.08795 GW. A curve whose highest hour less kept
    output is v4-s43's 2025 sizing peak gives its printed firm requirement, 44.08795758918727 GW."""
    nuc, ps = 3.577508411933677, 0.690632764548406
    c = [30.0, 47.53985882351792 + nuc + ps, 40.0]
    kept = [nuc + ps] * 3
    r = S.requirement(curves(c), {w: kept for w in (2012, 1987, 2010)}, merit_credit_gw=0.0, rule="no1", join=False)
    assert r["sizing_peak_gw"] == pytest.approx(47.53985882351792, rel=1e-12)
    assert r["firm_requirement_gw"] == pytest.approx(44.08795758918727, rel=1e-12)


def test_the_sizing_peak_takes_off_kept_output_and_the_merit_credit_hour_by_hour_not_hydro_or_imports(S):
    c = [50.0, 52.0, 45.0]
    kept = [4.0, 8.0, 1.0]                       # residual 46, 44, 44 before the credit
    r = S.requirement(curves(c), {w: kept for w in (2012, 1987, 2010)}, merit_credit_gw=2.0, rule="no1", join=False)
    assert r["sizing_peak_gw"] == pytest.approx(44.0, rel=1e-15)          # 50 - 4 - 2
    assert r["firm_requirement_gw"] == pytest.approx(44.0 * (1 + M) - IC, rel=1e-12)
    assert r["own_gw"] == OWN
    assert r["listed_required_gw"] == pytest.approx(44.0 * (1 + M) - IC - OWN, rel=1e-12)


def test_central_takes_the_1987_peak_with_no_margin_where_it_is_larger(S):
    kept = {w: [0.0, 0.0] for w in (2012, 1987, 2010)}
    r = S.requirement(curves([40.0, 50.0], c87=[55.0, 40.0]), kept, merit_credit_gw=0.0, rule="central", join=False)
    assert r["sizing_peak_1in20_gw"] == 55.0
    assert r["sized_on_gw"] == 55.0                                       # 55 > 50 x 1.0738 = 53.69
    assert r["firm_requirement_gw"] == pytest.approx(55.0 - IC, rel=1e-12)


def test_central_keeps_no1s_rule_where_it_is_larger(S):
    kept = {w: [0.0, 0.0] for w in (2012, 1987, 2010)}
    r = S.requirement(curves([40.0, 50.0], c87=[52.0, 40.0]), kept, merit_credit_gw=0.0, rule="central", join=False)
    assert r["sized_on_gw"] == pytest.approx(50.0 * (1 + M), rel=1e-12)  # 53.69 > 52
    assert r["firm_requirement_gw"] == pytest.approx(50.0 * (1 + M) - IC, rel=1e-12)


def test_firm_w2010_uses_the_2010_curve(S):
    kept = {w: [0.0, 0.0] for w in (2012, 1987, 2010)}
    r = S.requirement(curves([40.0, 50.0], c87=[60.0, 0.0], c10=[56.0, 0.0]), kept, merit_credit_gw=1.0,
                      rule="firm_w2010", join=False)
    assert r["sizing_peak_w2010_gw"] == 55.0                              # 56 - 1
    assert r["sized_on_gw"] == 55.0                                       # 55 > 49 x 1.0738
    assert r["firm_requirement_gw"] == pytest.approx(55.0 - IC, rel=1e-12)


def test_an_unknown_rule_stops(S):
    with pytest.raises(ValueError):
        S.requirement(curves([1.0]), {w: [0.0] for w in (2012, 1987, 2010)}, 0.0, rule="nesos", join=False)


def test_curves_and_kept_output_of_different_lengths_stop(S):
    with pytest.raises(ValueError):
        S.requirement(curves([1.0, 2.0]), {w: [0.0] for w in (2012, 1987, 2010)}, 0.0, rule="no1", join=False)


def test_every_quantity_has_its_unit_label_and_basis(S):
    for name, m in S.QUANTITIES.items():
        assert m["unit"] and m["label"] and m["basis"] in ("measured", "modelled", "estimated"), name


# -- the sizing peak's join at 2025 (ruling C31)
#
# v4-s43's 2025 sizing peak: run file fleet["2025"].sizing_peak_gross_gw 47.53985882351792. The forward series' own
# 2025 sizing peak, by hand: the CCC's 2025 curve, weather 2012, peaks at 51.4 GW (Data!F row 8328) on a column sum of
# 307,570.4 GWh, scaled to v4-s43's 2025 volume 264,899.257 GWh; nuclear flat, 33,002.4776 GWh (DUKES 2026 5.6.E, the
# run's reader) over 8,760 hours; pumped storage at its full 2,744 MW (DUKES 5.7) in that hour. No merit credit.
SP_S43 = 47.53985882351792
SP_FWD = 51.4 * 264899.257 / 307570.4 - 33002.4776 / 8760 - 2.744
JOIN = SP_S43 - SP_FWD                       # 9.7823 GW


def test_the_joins_fixed_amount_by_hand(S):
    assert S.join_gw() == pytest.approx(JOIN, rel=1e-9)
    assert S.join_gw() == pytest.approx(9.7823, abs=1e-4)


def test_with_the_join_2025_meets_v4_s43_exactly_under_no1s_rule(S):
    r = S.forward_2025_requirement(join=True)
    assert r["sizing_peak_gw"] == pytest.approx(47.53985882, abs=1e-8)
    assert r["firm_requirement_gw"] == pytest.approx(44.08795759, abs=1e-8)


def test_without_the_join_2025_is_j2s_first_result(S):
    r = S.forward_2025_requirement(join=False)
    assert r["sizing_peak_gw"] == pytest.approx(SP_FWD, rel=1e-9)                            # 37.76
    assert r["firm_requirement_gw"] == pytest.approx(SP_FWD * (1 + M) - IC, rel=1e-9)        # 33.58


def test_j2s_two_results_as_quantities(S):
    j = S.j2_results()
    assert j["as_designed"]["sizing_peak_gw"] == pytest.approx(SP_FWD, rel=1e-9)
    assert j["as_designed"]["sizing_peak_low"] == pytest.approx(1 - SP_FWD / SP_S43, rel=1e-9)     # 20.6%
    req = SP_FWD * (1 + M) - IC
    assert j["as_designed"]["firm_requirement_low"] == pytest.approx(1 - req / 44.08795758918727, rel=1e-9)
    assert round(j["as_designed"]["sizing_peak_low"], 3) == 0.206
    assert round(j["as_designed"]["firm_requirement_low"], 3) == 0.238
    assert j["with_join"]["sizing_peak_low"] == pytest.approx(0.0, abs=1e-12)


def test_the_join_is_added_on_every_weather_year_before_the_margin_and_the_larger_of(S):
    kept = {w: [0.0, 0.0] for w in (2012, 1987, 2010)}
    r = S.requirement(curves([40.0, 50.0], c87=[52.0, 40.0]), kept, merit_credit_gw=0.0, rule="central", join=True)
    assert r["sizing_peak_gw"] == pytest.approx(50.0 + JOIN, rel=1e-9)
    assert r["sizing_peak_1in20_gw"] == pytest.approx(52.0 + JOIN, rel=1e-9)
    assert r["sized_on_gw"] == pytest.approx(max((50.0 + JOIN) * (1 + M), 52.0 + JOIN), rel=1e-9)
    assert r["join_gw"] == pytest.approx(JOIN, rel=1e-9)


def test_the_join_must_be_chosen(S):
    with pytest.raises(TypeError):
        S.requirement(curves([1.0]), {w: [0.0] for w in (2012, 1987, 2010)}, 0.0, rule="no1")


def test_the_five_parts_from_no1s_record_add_to_the_join(S):
    """No. 1's half-hourly record for 2025 (residual_neso.residual_neso_year(2025)), its sizing half-hour 26 Nov 2025
    period 23 (the run file's "2025-11-26 SP23"): exports 5,056 MW; station load 600 and pumping 173 MW; nuclear
    3,577.508411933677 MW; pumped storage 690.632764548406 MW; ND plus embedded 45,979 MW. About 10 s."""
    p = S.sizing_join_parts()
    assert p["halfhour"] == "2025-11-26 SP23"
    assert p["exports"] == pytest.approx(5.056, abs=1e-9)
    assert p["station_load_pumping"] == pytest.approx(0.600 + 0.173, abs=1e-9)
    assert p["pumped_storage"] == pytest.approx(2.744 - 0.690632764548406, abs=1e-9)
    assert p["nuclear"] == pytest.approx(33002.4776 / 8760 - 3.577508411933677, abs=1e-9)
    assert p["curve"] == pytest.approx(45.979 - 51.4 * 264899.257 / 307570.4, abs=1e-9)
    total = sum(p[k] for k in S.JOIN_PARTS)
    assert total == pytest.approx(JOIN, abs=0.01)
    assert total == pytest.approx(S.join_gw(), abs=1e-9)


def test_the_joins_parts_have_their_words(S):
    for part in S.JOIN_PARTS:
        m = S.QUANTITIES[f"check.sizing_join.{part}"]
        assert m["unit"] == "GW" and m["label"]
