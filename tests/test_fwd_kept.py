"""Kept output: nuclear, net imports, pumped storage and natural-flow hydro (forward-spec.md P1, P9, P10; rulings C10,
C18).

Seam: `gascf.forward.kept`. Printed cells used: DUKES 2026 Table 5.11 nuclear capacities (Hartlepool 1,185, Heysham
1 1,060, Heysham 2 1,240, Torness 1,200, Sizewell B 1,198 MW; item 3), EDF's "to March 2030" for the four AGRs,
Sizewell B's 2035 (no contract) and 2055 (with it); DUKES 2026 Table 5.6.E nuclear supplied 2025 33,002.4776 GWh;
Energy Trends 5.1b pumped storage generated 2025 1,437.3 GWh; DUKES 5.7.A pumped hydro end-2025 2,744 MW; v4-s43's
`years[2025].nuclear_ic_ps_net_twh` 62.06612260000001 TWh (item 14)."""
from __future__ import annotations

import pytest

NUC_2025 = 33.0024776
AGR = 1185 + 1060 + 1240 + 1200
ALL = AGR + 1198


@pytest.fixture(scope="module")
def K():
    from gascf.forward import kept
    return kept


def test_capacities_are_dukes_2026s(K):
    assert K.nuclear_capacity_mw() == {"Hartlepool": 1185.0, "Heysham 1": 1060.0, "Heysham 2": 1240.0,
                                       "Torness": 1200.0, "Sizewell B": 1198.0}


def test_every_quote_is_in_its_saved_file(K):
    K.check_sources()                   # raises if any quote is missing


@pytest.mark.parametrize("year,close,want", [
    (2026, 2035, NUC_2025),
    (2029, 2035, NUC_2025),
    (2030, 2035, NUC_2025 * (AGR * 3 / 12 + 1198) / ALL),     # C10: March 2030 counts 3/12 of 2030
    (2031, 2035, NUC_2025 * 1198 / ALL),
    (2035, 2035, 0.0),                                        # closes on 1 January 2035
    (2034, 2035, NUC_2025 * 1198 / ALL),
    (2035, 2055, NUC_2025 * 1198 / ALL),
    (2050, 2055, NUC_2025 * 1198 / ALL),
])
def test_nuclear_output_is_2025s_times_the_capacity_open(K, year, close, want):
    assert K.nuclear_twh(year, sizewell_b_close=close) == pytest.approx(want, rel=1e-12)


def test_the_input_file_says_why_a_year_with_no_month_closes_on_1_january(K):
    import json
    from pathlib import Path
    about = json.loads((Path(__file__).resolve().parents[1] / "reference/forward/nuclear_stations.json").read_text())["about"]
    assert "1 January" in about and "from 2035, the original closure date" in about


def test_sizewell_b_has_no_default(K):
    with pytest.raises(TypeError):
        K.nuclear_twh(2036)                                   # C18: the run must be told which
    with pytest.raises(ValueError, match="published"):
        K.nuclear_twh(2036, sizewell_b_close=2045)            # only the two published years


def test_2025s_parts_add_to_v4_s43s_kept_output(K):
    p = K.parts_2025_twh()
    assert p["nuclear"] == pytest.approx(NUC_2025, rel=1e-12)
    assert p["pumped_storage"] == pytest.approx(1.4373, rel=1e-12)
    assert p["nuclear"] + p["imports"] + p["pumped_storage"] - p["pumping"] == pytest.approx(62.06612260000001,
                                                                                               rel=1e-12)
    assert K.pumped_storage_mw() == 2744.0


def test_hydro_is_the_runs_own_2025_output(K):
    """item 14: NESO mix HYDRO 2025, 17,518 half-hours, 3.3657695 TWh; the run's reader fills the two missing
    half-hours with the year's mean, so its year is a little larger."""
    h = K.hydro_2025_twh()
    assert 3.3657695 < h < 3.3657695 * (1 + 2 / 17518) + 1e-9


def test_hours_nuclear_imports_and_hydro_flat_pumped_storage_at_the_peak(K):
    """Made-up curve: 8,760 hours at 30 GW with ten hours at 50 GW. Pumped storage's 2025 output (1,437.3 GWh) goes
    to the highest hours up to 2,744 MW; the flat parts are their TWh over 8,760 hours."""
    curve = [30.0] * 8760
    for i in range(0, 8760, 876):
        curve[i] = 50.0
    h = K.hourly_mw(2026, curve, sizewell_b_close=2035)
    assert h["nuclear"][0] == pytest.approx(NUC_2025 * 1e6 / 8760, rel=1e-12)
    assert len(set(h["nuclear"])) == 1 and len(set(h["imports"])) == 1 and len(set(h["hydro"])) == 1
    ps = h["pumped_storage"]
    assert sum(ps) == pytest.approx(1437.3e3, rel=1e-9)
    assert max(ps) <= 2744.0 + 1e-9
    assert all(ps[i] == pytest.approx(2744.0, rel=1e-9) for i in range(0, 8760, 876))     # the peaks first


def test_pumping_goes_to_the_lowest_hours_up_to_capacity_as_negative_kept_output(K):
    """C25. Made-up curve: 8,760 hours at 30 GW with 100 hours at 10 GW. Pumping's 2025 energy (1.5119865 TWh, from
    the run's reader) fills the lowest hours first, up to 2,744 MW: the 100 low hours take 274.4 GWh, the rest is
    spread over the flat hours."""
    curve = [30.0] * 8760
    low = list(range(0, 8760, 87))[:100]
    for i in low:
        curve[i] = 10.0
    h = K.hourly_mw(2026, curve, sizewell_b_close=2035)
    pump = h["pumping"]
    assert all(x <= 0 for x in pump)
    assert -sum(pump) == pytest.approx(1.5119865e6, rel=1e-9)
    assert min(pump) >= -2744.0 - 1e-9
    assert all(pump[i] == pytest.approx(-2744.0, rel=1e-9) for i in low)
    others = [pump[i] for i in range(8760) if i not in set(low)]
    assert max(others) > -2744.0


def test_the_years_kept_parts_net_to_v4_s43s_kept_total(K):
    """C25: in 2026 (nuclear as 2025's: every station open all year) the hourly parts add to the run file's
    62.06612260000001 TWh."""
    h = K.hourly_mw(2026, [30.0] * 8760, sizewell_b_close=2035)
    total = sum(sum(v) for k, v in h.items() if k != "hydro") / 1e6
    assert total == pytest.approx(62.06612260000001, rel=1e-9)


def test_pumping_leaves_the_sizing_peak_unchanged(K):
    """The sizing peak (stage 1's standard) on kept output with and without pumping: pumping sits in the lowest
    hours, so the highest hour less kept output is the same."""
    from gascf.forward import standard
    curve = [30.0 + 10.0 * ((i * 7) % 24) / 24 for i in range(8760)]
    h = K.hourly_mw(2026, curve, sizewell_b_close=2035)
    a = [(h["nuclear"][i] + h["pumped_storage"][i]) / 1e3 for i in range(8760)]
    b = [x + h["pumping"][i] / 1e3 for i, x in enumerate(a)]
    sa = standard.requirement({2012: curve}, {2012: a}, 0.0, "no1", join=False)["sizing_peak_gw"]
    sb = standard.requirement({2012: curve}, {2012: b}, 0.0, "no1", join=False)["sizing_peak_gw"]
    assert sa == pytest.approx(sb, rel=1e-12)


# -- the check of the release candidate, R3: the nuclear output label is a printed word and follows Sizewell B's
# closing year (EDF's published date 2055 exists only through the subsidy contract; without it, 2035).

def test_the_nuclear_output_label_follows_sizewell_bs_closing_year(K):
    at_2035 = K.labels(sizewell_b_close=2035)["plant.nuclear.twh"]["label"]
    at_2055 = K.labels(sizewell_b_close=2055)["plant.nuclear.twh"]["label"]
    assert at_2035.endswith("stations closing on their operators' published dates, except Sizewell B, closed from "
                            "2035, its date without the subsidy contract that would extend it")
    assert at_2055.endswith("stations closing on their operators' published dates")
    assert "except" not in at_2055
    assert K.labels(sizewell_b_close=2035)["plant.nuclear.twh"]["unit"] == "TWh"
    with pytest.raises(ValueError):
        K.labels(sizewell_b_close=2040)
