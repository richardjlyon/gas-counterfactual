"""The kit list: each candidate plant's parameters for a year, in one form (forward-spec.md P4, P5, 1.3, R4; rulings
C9, C17).

Seams: `gascf.forward.kit.forward_edition(year)`, `kit.join_kit_2025()`, `kit.Kit`, and No. 1's own
`fossil_fleet.edition(year)` (1.3: unchanged for 2002 to 2025).

Printed cells used (EGC 2025 Annex A, `data/raw/desnz_egc/s18d-EGC2025_AnnexA_current.xlsx`, sheet "Technical and
cost assumptions", columns "Gas CCGT 93% Load Factor" and "Gas OCGT 760MW 30% Load Factor", starting years 2030 to
2050, every column printing the same): CCGT size 1,666 MW, pre-development 20 £/kW phased 0.43/0.57, construction
1,000 £/kW phased 0.35/0.45/0.20, infrastructure £24,400k, fixed O&M 16,000, insurance 2,500, connection and use of
system 4,400 £/MW/yr, variable O&M 5 £/MWh, efficiency 0.54, life 25, hurdle 8.9%; OCGT efficiency 0.36, variable
O&M 5. PB 2012 coal (`reference/cost_editions.yaml`): net efficiency 44.0% (LHV), life 35. DUKES Annex A NCV/GCV for
power-station coal 2012: 0.95 (`fossil_fleet.ncv_gcv_ratio`, item 7). Money (conventions 1.0.2, as
`tests/test_fwd_money.py`): Annex M growth 2025 0.0317848555617051, 2026 0.0167208741615519; CPIH 2024 132.9, 2026
142.46449325; No. 1's CPIH 2024 132.9, 2025 138.0, 2012 96.0 (data/raw/ons/s20c-l522_mm23.csv)."""
from __future__ import annotations

import dataclasses
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
F2026 = 1.0317848555617051 * 1.0167208741615519 * 132.9 / 142.46449325    # DESNZ 2024 prices -> 2024 CPIH, 2026


@pytest.fixture(autouse=True)
def clean():
    from gascf.forward import conventions
    conventions.reset()
    yield
    conventions.reset()


@pytest.fixture
def K():
    from gascf.forward import kit
    return kit


@pytest.mark.parametrize("year,start", [(2026, 2030), (2029, 2030), (2030, 2030), (2032, 2030), (2033, 2035),
                                        (2047, 2045), (2048, 2050), (2050, 2050)])
def test_each_year_takes_the_nearest_printed_starting_year(K, year, start):
    assert K.forward_edition(year).start_year == start


def test_gas_parameters_are_annex_as_printed_and_the_basis_is_gross(K):
    k = K.forward_edition(2026)
    c = k.plants["ccgt"].plant
    assert (c.construction_gbp_kw["medium"], c.fixed_om_gbp_mw_yr, c.variable_om_gbp_mwh) == (1000.0, 16000.0, 5.0)
    assert (c.efficiency_gcv, c.life_years, c.hurdle["medium"]) == (0.54, 25, 0.089)
    assert k.eta("ccgt") == 0.54 and k.eta("ocgt") == 0.36
    assert {p.eff_basis for p in k.plants.values()} == {"gross_cv"}
    assert k.plants["ccgt"].source_id == "desnz-egc2025-annexA"


def test_money_is_2024_prices_by_cpih_through_desnz_growth(K):
    k = K.forward_edition(2026)
    assert k.vom_gbp_mwh("ccgt") == pytest.approx(5.0 * F2026, rel=1e-12)
    # keep-open: (fixed O&M + insurance + connection) / 1,000, £/kW/yr
    assert k.keep_open_gbp_kw_yr("ccgt") == pytest.approx((16000 + 2500 + 4400) / 1000 * F2026, rel=1e-12)


def test_the_ccgts_yearly_fixed_cost_is_its_capital_annuity_plus_fixed_charges(K):
    """By hand: r = 8.9%; pre-development 20 x (0.43 + 0.57/1.089); construction (1,000 + 24,400/1,666) x
    (0.35/1.089^2 + 0.45/1.089^3 + 0.20/1.089^4); the operating years start at year 5 and run 25 years."""
    r = 0.089
    pv = 20 * (0.43 + 0.57 / (1 + r)) + (1000 + 24400 / 1666) * (0.35 / (1 + r) ** 2 + 0.45 / (1 + r) ** 3
                                                                   + 0.20 / (1 + r) ** 4)
    ops = sum((1 + r) ** -(5 + y) for y in range(25))
    want = (pv / ops + (16000 + 2500 + 4400) / 1000) * F2026
    assert K.forward_edition(2026).fixed_gbp_kw_yr("ccgt") == pytest.approx(want, rel=1e-12)


def test_new_coal_is_pb2012_with_its_nox_retrofit_at_the_ccgts_hurdle(K):
    """No. 1's own EGC 2025 branch of edition(): coal_h = the CCGT's medium hurdle; PB 2012 'ASC with FGD' plus Leigh
    Fisher 2016's NOx retrofit; efficiency 44.0% LHV x 0.95 = 0.418 gross; money by No. 1's CPIH from 2012."""
    k = K.forward_edition(2026)
    assert k.plants["coal"].plant.hurdle["medium"] == 0.089
    assert k.plants["coal"].plant.life_years == 35
    assert k.eta("coal") == pytest.approx(0.44 * 0.95, rel=1e-12)
    assert k.coal_nox.source_id == "lf2016-coal-nox"
    assert k.plants["coal"].money_factor == pytest.approx(132.9 / 96.0, rel=1e-12)


def test_a_mixed_efficiency_basis_fails(K):
    """Planted fault (R7): a plant on a net (LHV) basis among gross ones stops the kit being made."""
    k = K.forward_edition(2026)
    bad = dict(k.plants)
    bad["ocgt"] = dataclasses.replace(bad["ocgt"], eff_basis="net_lhv")
    with pytest.raises(ValueError, match="basis"):
        dataclasses.replace(k, plants=bad)


def test_the_join_kit_is_no1s_own_2025_edition_egc_2023_in_2024_prices(K):
    """J1: EGC 2023 for 2025, which is edition(2025). Its yearly fixed cost and running cost are No. 1's (in cash of
    2025, the v4-s43 reference file) times No. 1's CPIH 2024 / 2025 = 132.9 / 138.0."""
    ref = json.loads((ROOT / "reference/forward/edition_v4_s43.json").read_text())["years"]["2025"]
    j = K.join_kit_2025()
    for t in ("ccgt", "ocgt", "coal"):
        assert j.fixed_gbp_kw_yr(t) == pytest.approx(ref["fixed_gbp_kw_yr"][t] * 132.9 / 138.0, rel=1e-12), t
        assert j.vom_gbp_mwh(t) == pytest.approx(ref["vom_gbp_mwh"][t] * 132.9 / 138.0, rel=1e-12), t
        assert j.keep_open_gbp_kw_yr(t) == pytest.approx(ref["keep_open_gbp_kw_yr"][t] * 132.9 / 138.0, rel=1e-12)
    assert j.plants["ccgt"].source_id == "desnz-egc2023-annexA"


def test_the_join_kits_filters_are_no1s_in_2024_prices(K):
    from gascf import fossil_fleet as ff
    j = K.join_kit_2025()
    for need in ("SCR", "FGD+SCR"):
        f, v, _ = ff.abatement_gbp_kw_yr(ff.edition(2025), need)
        jf, jv = j.filters(need)
        assert jf == pytest.approx(f * 132.9 / 138.0, rel=1e-12) and jv == pytest.approx(v * 132.9 / 138.0, rel=1e-12)
    assert j.filters(None) == (0.0, 0.0)


def test_the_kit_holds_each_plants_capital_for_the_years_spending(K):
    """For `cost.power.new_spend` (stage 4): overnight capital, pre-development + construction + infrastructure / size,
    20 + 1,000 + 24,400 / 1,666 £/kW for the CCGT, in 2024 prices."""
    assert K.forward_edition(2026).capital_gbp_kw("ccgt") == pytest.approx((20 + 1000 + 24400 / 1666) * F2026,
                                                                           rel=1e-12)


def test_edition_is_unchanged_for_2002_to_2025_against_the_v4_s43_reference_file():
    """1.3 and R4: `fossil_fleet.edition()` gives for every year 2002 to 2025 what the code at tag v4-s43 gives
    (reference/forward/edition_v4_s43.json, made by running the tagged code from a scratch copy; its 'about' says
    how)."""
    from gascf import fossil_fleet as ff
    ref = json.loads((ROOT / "reference/forward/edition_v4_s43.json").read_text())["years"]
    assert sorted(ref) == [str(y) for y in range(2002, 2026)]
    for y in range(2002, 2026):
        ed = ff.edition(y)
        r = ref[str(y)]
        assert (ed.year, ed.cost_case, ed.price_base, ed.source_id, ed.basis) == (
            r["year"], r["cost_case"], r["price_base"], r["source_id"], r["basis"]), y
        for k in ("ccgt", "ocgt", "coal", "coal_nox"):
            p = getattr(ed, k)
            got = None if p is None else json.loads(json.dumps(dataclasses.asdict(p)))
            assert got == r[k], (y, k)
        for k in ("ccgt", "ocgt", "coal"):
            assert ff.fixed_gbp_kw_yr(ed, k) == r["fixed_gbp_kw_yr"][k], (y, k)
            assert ff.vom_gbp_mwh(ed, k) == r["vom_gbp_mwh"][k], (y, k)
            assert ff.keep_open_gbp_kw_yr(ed, k) == r["keep_open_gbp_kw_yr"][k], (y, k)


def test_edition_still_refuses_years_after_2025():
    from gascf import fossil_fleet as ff
    with pytest.raises(ValueError, match="no edition rule for 2026"):
        ff.edition(2026)
