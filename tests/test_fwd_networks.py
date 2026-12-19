"""Networks and the rest (forward-spec.md G1 to G3; rulings C11, C28, C29).

Seam: `gascf.forward.networks`' public functions. Expected values are hand sums typed from the released v4-s43 run
file's fields (`out/v4/2026-10-24-s43.json`, bills["2025"]: GO5 national_gbp_m_nominal 1878.8393989736628, S1.duos
7491.074304789697, S1.supplier per_household_nominal 161.9158611441888, GO4 1493.4462519660935 with
gas_feedback_gbp_m 148.23605095017956; fleet["2025"].gas_feedback.price_rise_frac 0.1761087467259813;
years[2025].volume_twh 264.899257, households 28,253,000), No. 1's CPIH (2024 132.9, 2025 138.0), the engine's own
balancing reader's two parts as `balancing.go4` prints them for 2025 (energy at the actual gas price
841.7302019690676, services 503.47999904684633, NBP 2025 mean 30.447115772855952 £/MWh), the conventions file's
`households.to_come.gb` 2030 (29,445.92995914725 thousand), and ENSF 2022 Appendix 1, Table 2, as printed.
"""
from __future__ import annotations

import re

import pytest

from gascf.forward import networks as N

K = 132.9 / 138.0                       # No. 1's CPIH 2024 / 2025: cash of 2025 to 2024 prices
GO5, DUOS, SUP_HH = 1878.8393989736628, 7491.074304789697, 161.9158611441888
GO4, GO4_FEEDBACK = 1493.4462519660935, 148.23605095017956
E_ACTUAL, SERVICES, NBP_2025, UPLIFT = 841.7302019690676, 503.47999904684633, 30.447115772855952, 0.1761087467259813
V_2025, HH_2025 = 264.899257, 28_253_000


def test_the_2025_bases_are_v4_s43s_lines_restated_to_2024_prices():
    b = N.base_2025()
    assert b["grid_gbp_m"] == pytest.approx(GO5 * K, rel=1e-12)
    assert b["local_gbp_m"] == pytest.approx(DUOS * K, rel=1e-12)
    assert b["supplier_gbp_per_household"] == pytest.approx(SUP_HH * K, rel=1e-12)
    assert b["balancing_energy_gbp_m"] == pytest.approx(E_ACTUAL * K, rel=1e-12)
    assert b["balancing_services_gbp_m"] == pytest.approx(SERVICES * K, rel=1e-12)
    assert b["balancing_gas_gbp_mwh"] == pytest.approx(NBP_2025 * K, rel=1e-12)
    assert b["balancing_gas_uplift"] == pytest.approx(UPLIFT, rel=1e-12)
    assert b["volume_twh"] == V_2025


def test_the_engine_readers_two_parts_add_to_the_released_go4():
    """The parts are not typed: they come from the engine's reader, which must give the released line (with 2025's
    own gas-price feedback on the energy part) exactly."""
    b = N.base_2025()
    assert (b["balancing_energy_gbp_m"] * (1 + b["balancing_gas_uplift"]) + b["balancing_services_gbp_m"]) / K \
        == pytest.approx(GO4, rel=1e-12)
    assert b["balancing_energy_gbp_m"] * b["balancing_gas_uplift"] / K == pytest.approx(GO4_FEEDBACK, rel=1e-9)


def test_peak_2025_is_the_ccc_2025_curve_on_v4_s43s_volume():
    """C28: the highest hour of the CCC's 2025 curve, weather 2012, scaled to v4-s43's 2025 volume (stage 1's notes:
    44.268960 GW)."""
    assert N.peak_2025_gw() == pytest.approx(44.268960, abs=5e-7)


def test_at_the_join_each_line_is_v4_s43s_restated():
    """2025's ratios are 1: at 2025's own peak, volume, gas price and feedback, every line equals v4-s43's."""
    j = N.join_2025()
    assert j["grid_gbp_m"] == pytest.approx(GO5 * K, rel=1e-12)
    assert j["local_gbp_m"] == pytest.approx(DUOS * K, rel=1e-12)
    assert j["balancing_gbp_m"] == pytest.approx(GO4 * K, rel=1e-12)
    assert j["supplier_gbp_m"] == pytest.approx(SUP_HH * HH_2025 / 1e6 * K, rel=1e-12)
    assert j["metering_gbp_m"] == 0.0


def test_one_later_year_by_hand():
    """2030, made-up peak 55 GW, volume 300 TWh, gas 25 £/MWh (2024 prices): grid and local wires x 55 / 44.26896;
    balancing = (energy x 25 / NBP 2025 + services) x 300 / 264.899257, the energy part at the actual 2025 gas price
    (no feedback after 2025, P8); suppliers per household x GB households in 2030."""
    p25 = N.peak_2025_gw()
    y = N.year_lines(2030, peak_gw=55.0, volume_twh=300.0, gas_gbp_mwh=25.0)
    assert y["grid_gbp_m"] == pytest.approx(GO5 * K * 55.0 / p25, rel=1e-12)
    assert y["local_gbp_m"] == pytest.approx(DUOS * K * 55.0 / p25, rel=1e-12)
    assert y["balancing_energy_gbp_m"] == pytest.approx(E_ACTUAL * 25.0 / NBP_2025 * 300 / V_2025, rel=1e-12)
    assert y["balancing_services_gbp_m"] == pytest.approx(SERVICES * K * 300 / V_2025, rel=1e-12)
    assert y["balancing_gbp_m"] == pytest.approx(y["balancing_energy_gbp_m"] + y["balancing_services_gbp_m"])
    assert y["supplier_gbp_m"] == pytest.approx(SUP_HH * K * 29_445.92995914725e3 / 1e6, rel=1e-12)
    assert y["metering_gbp_m"] == 0.0
    # the numbers, so a reader can check them: grid 1,809.4 x 55/44.269 = 2,248.0; supplier 155.93 x 29.446m = 4,591.6
    assert y["grid_gbp_m"] == pytest.approx(2248.04, abs=0.05)
    assert y["supplier_gbp_m"] == pytest.approx(4591.6, abs=0.1)


def test_volume_grows_balancing_not_gross_demand():
    """R7's planted fault, volume by gross demand: balancing moves only with the volume it is given."""
    a = N.year_lines(2030, peak_gw=55.0, volume_twh=300.0, gas_gbp_mwh=25.0)
    b = N.year_lines(2030, peak_gw=55.0, volume_twh=330.0, gas_gbp_mwh=25.0)
    assert b["balancing_gbp_m"] == pytest.approx(a["balancing_gbp_m"] * 1.1, rel=1e-12)
    assert b["grid_gbp_m"] == a["grid_gbp_m"]


def test_ensf_table_2_read_from_the_saved_text():
    t = N.ensf_table_2()
    assert t["baseline"] == {"transmission": (100, 100), "distribution": (130, 140), "total": (230, 240)}
    assert t["nz_lower"]["total"] == (270, 290) and t["nz_higher"]["total"] == (300, 350)
    assert t["increase"] == (40, 110)


def test_the_words_are_fit_to_print():
    w = N.words()
    for k in ("fwd.words.networks.grid", "fwd.words.networks.local", "fwd.words.networks.balancing",
              "fwd.words.networks.metering", "fwd.words.networks.supplier", "fwd.words.check.ensf"):
        assert k in w, k
        s = w[k]
        assert not re.search(r"\d{4}-\d{2}-\d{2}", s), k            # no ISO date
        assert ".py" not in s and "data/raw" not in s and "_" not in s, k   # no file path or code name
    assert "guarantees of origin" in w["fwd.words.networks.supplier"]     # C11
    assert "does not separate" in w["fwd.words.networks.supplier"]
    assert "an estimate" in w["fwd.words.networks.balancing"]             # C29: modelled basis, estimate in words
    assert "£230" in w["fwd.words.check.ensf"] and "August 2019" in w["fwd.words.check.ensf"]
    for q in N.QUANTITIES.values():
        assert q["basis"] == "modelled"                                  # C29


# -- aios-harness#310: the grid with power stations' share taken off onshore only, beside the old line. By hand
# (tests/test_fwd_stations_share.py): calendar 2025's whole share 0.22965199267518063 and onshore only
# 0.09563837700196559; the base 1,809.404029881158 x (1 - 0.095638) / (1 - 0.229652) = x 1.173965 = 2,124.177 £m.

BASE_ON = 1809.404029881158 * (1 - 0.09563837700196559) / (1 - 0.22965199267518063)


def test_the_onshore_only_base_by_hand():
    assert round(BASE_ON, 3) == 2124.177
    assert N.base_2025_grid_onshore_share() == pytest.approx(BASE_ON, rel=1e-12)
    assert N.base_2025_grid_onshore_share() / N.base_2025()["grid_gbp_m"] == pytest.approx(1.173965, abs=5e-7)


def test_a_later_years_onshore_only_grid_grows_with_the_peak_as_the_old_one():
    p25 = N.peak_2025_gw()
    assert N.grid_onshore_share(2030, peak_gw=55.0) == pytest.approx(BASE_ON * 55.0 / p25, rel=1e-12)
    assert N.grid_onshore_share(2030, peak_gw=55.0) / N.year_lines(2030, peak_gw=55.0, volume_twh=300.0,
                                                                   gas_gbp_mwh=25.0)["grid_gbp_m"] \
        == pytest.approx(BASE_ON / 1809.404029881158, rel=1e-12)
    with pytest.raises(ValueError):
        N.grid_onshore_share(2025, peak_gw=55.0)


def test_the_old_lines_and_bases_give_the_same_fields_as_before():
    """Nothing is added to the structures the released check keys are made from whole."""
    assert set(N.base_2025()) == {"grid_gbp_m", "local_gbp_m", "supplier_gbp_per_household", "balancing_energy_gbp_m",
                                  "balancing_services_gbp_m", "balancing_gas_gbp_mwh", "balancing_gas_uplift",
                                  "volume_twh"}
    assert set(N.join_2025()) == {"grid_gbp_m", "local_gbp_m", "balancing_energy_gbp_m", "balancing_services_gbp_m",
                                  "balancing_gbp_m", "metering_gbp_m", "supplier_gbp_m"}
    assert N.base_2025()["grid_gbp_m"] == pytest.approx(1809.404029881158, rel=1e-15)


def test_the_onshore_only_grids_words_carry_the_values_read(monkeypatch):
    """The sentence states the two shares and the two bases from the values read (23.0%, 9.6%; £2,124m and £1,809m,
    by hand above), never typed: planted other shares change it."""
    w = N.words()["fwd.words.networks.grid_onshore_share"]
    for s in ("23.0%", "9.6%", "£2,124m", "£1,809m", "offshore wind farms' own", "starts with no offshore wind",
              "only under the high fuel prices", "its own use-of-system charge", "both ways"):
        assert s in w, s
    # the high fuel prices build offshore wind (tests/test_fwd_release_checks.py, every run): never "has no"
    assert "has no offshore wind" not in w
    assert not re.search(r"\d{4}-\d{2}-\d{2}", w) and "_" not in w and ".py" not in w
    from gascf.forward import stations_share
    N.base_2025_grid_onshore_share.cache_clear()
    monkeypatch.setattr(stations_share, "shares_2025", lambda: {"whole": 0.25, "onshore_only": 0.12,
                                                                "owners_only": 0.13, "onshore_local_only": 0.02})
    w2 = N.words()["fwd.words.networks.grid_onshore_share"]
    assert "25.0%" in w2 and "12.0%" in w2 and "23.0%" not in w2 and "£2,124m" not in w2
    N.base_2025_grid_onshore_share.cache_clear()
