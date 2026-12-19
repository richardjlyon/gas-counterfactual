"""v4-s44: new keys for 2002 to 2025 (and 2026 for the 2001 energy-saving scheme's level) that move no figure.

Seam: the figures file's public writer, `tools.figures.write`, in release mode, on the released v4-s43 run file.
Expected values are hand sums typed from the run file's own rows and the stored CPIH file's rows (ONS L522 annual
averages, data/raw/ons/s20c-l522_mm23.csv: 2001 74.6, 2002 75.7, 2010 90.1, 2024 132.9, 2025 138.0), never the
code's own formula.

- `road.unit_cost.<year>.real`, 2002-2025: the run file's `fleet[<year>].gbp_per_mwh` (the cash of its own year)
  restated to 2024 prices by CPIH.
- `road.eesop_level.<year>.real` and `road.eesop_level_vat.<year>.real`, 2002-2026: the electricity side of the
  2001 scheme's level as the road keeps it, without VAT and its VAT apart, £m in 2024 prices. Its rule (the paper:
  "The road takes each at its 2001/02 cash level, then holds it flat in real terms"): £55m x 4,981 / 11,125 in
  2001 cash, x CPIH 2024 / CPIH 2001 = 132.9 / 74.6, every year; VAT at 5%. 2026 is 2025's level carried on."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

S43_RUN = ROOT / "out/v4/2026-10-24-s43.json"
S43_FIGS = ROOT / "out/figures/v4-s43.json"

# fleet[y].gbp_per_mwh as the v4-s43 run file holds it (cash of its year), and the CPIH annual row of that year
# (ONS L522), hand-typed from the two files, every year 2002-2025. The run file labels the fleet's cost "estimated" in
# every year (fleet[y].basis); the key is a model output, so its basis is "modelled" (ruling R23 (a), as
# tests/test_v11_w2_modelled.py holds), and its notes carry the run file's label for the year.
UNIT_COST_CASH = {
    2002: (12.364516072823362, 75.7), 2003: (21.597799061324704, 76.7), 2004: (23.451508611378728, 77.8),
    2005: (34.709394751261776, 79.4), 2006: (39.25250848713731, 81.4), 2007: (32.12429650899026, 83.3),
    2008: (66.52815510151564, 86.2), 2009: (31.664237458280695, 87.9), 2010: (35.8274124471401, 90.1),
    2011: (46.43260283263726, 93.6), 2012: (52.84408870456279, 96.0), 2013: (56.21704271678002, 98.2),
    2014: (41.66402442706314, 99.6), 2015: (36.99107280808795, 100.0), 2016: (40.170582841727395, 101.0),
    2017: (44.14088075246995, 103.6), 2018: (56.518501663064335, 106.0), 2019: (43.03011559114596, 107.8),
    2020: (45.81356491378678, 108.9), 2021: (156.73498923154642, 111.6), 2022: (246.60697830367837, 120.5),
    2023: (136.96112043213668, 128.6), 2024: (90.21611809648365, 132.9), 2025: (95.40018933296486, 138.0),
}
EESOP = 55.0 * 4981 / 11125 * 132.9 / 74.6      # 43.8698 £m, 2024 prices
EESOP_VAT = 0.05 * EESOP                        # 2.1935 £m


@pytest.fixture(scope="module")
def keys(tmp_path_factory):
    from tools import figures as F
    out = tmp_path_factory.mktemp("s44") / "figures.json"
    F.write(S43_RUN, out, release=True, commit=json.loads(S43_FIGS.read_text())["meta"]["commit"])
    return json.loads(out.read_text())["keys"]


@pytest.mark.parametrize("year", sorted(UNIT_COST_CASH))
def test_road_unit_cost_is_the_fleets_cash_cost_per_mwh_in_2024_prices(keys, year):
    cash, cpih = UNIT_COST_CASH[year]
    k = keys[f"road.unit_cost.{year}.real"]
    assert k["value"] == pytest.approx(cash * 132.9 / cpih, rel=1e-12)
    assert k["meta"]["units"] == "£/MWh, 2024 prices"
    assert k["meta"]["provisional"] is (year == 2025)
    assert k["meta"]["basis"] == "modelled"
    assert k["meta"]["notes"][3] == (f'The run file labels the fleet\'s cost in {year} "estimated", the weakest of its '
                                     f'inputs.')


def test_road_unit_cost_notes_carry_the_run_files_own_label_every_year(keys):
    run = json.loads(S43_RUN.read_text())
    for y in range(2002, 2026):
        note = keys[f"road.unit_cost.{y}.real"]["meta"]["notes"][3]
        assert f'in {y} "{run["fleet"][str(y)]["basis"]}"' in note, y


def test_road_unit_cost_covers_every_year_2002_to_2025_only(keys):
    got = sorted(int(k.split(".")[2]) for k in keys if k.startswith("road.unit_cost."))
    assert got == list(range(2002, 2026))
    assert keys["road.unit_cost.2002.real"]["value"] == pytest.approx(21.7073, abs=1e-4)   # 12.3645 x 132.9 / 75.7
    assert keys["road.unit_cost.2025.real"]["value"] == pytest.approx(91.8745, abs=1e-4)   # 95.4002 x 132.9 / 138.0


@pytest.mark.parametrize("year", range(2002, 2027))
def test_eesop_level_and_its_vat_in_2024_prices_every_year(keys, year):
    lvl, vat = keys[f"road.eesop_level.{year}.real"], keys[f"road.eesop_level_vat.{year}.real"]
    assert lvl["value"] == pytest.approx(EESOP, rel=1e-12) == pytest.approx(43.8698, abs=1e-4)
    assert vat["value"] == pytest.approx(EESOP_VAT, rel=1e-12) == pytest.approx(2.1935, abs=1e-4)
    for k in (lvl, vat):
        assert k["meta"]["units"] == "£m, 2024 prices"
        assert k["meta"]["provisional"] is (year == 2025)
        assert k["meta"]["period"] == str(year)


def test_eesop_2026_is_2025_carried_on_flat_in_real_terms(keys):
    for fam in ("road.eesop_level", "road.eesop_level_vat"):
        assert keys[f"{fam}.2026.real"]["value"] == keys[f"{fam}.2025.real"]["value"]
        assert "2025's level carried on, flat in real terms" in keys[f"{fam}.2026.real"]["meta"]["label"]
    got = sorted(int(k.split(".")[2]) for k in keys if k.startswith("road.eesop_level."))
    assert got == list(range(2002, 2027))


UNIT_LABEL = "The road's cost of power per MWh its fossil fleet generates, {}"
UNIT_NOTES = [
    "In it: the fossil fleet's fuel, running cost and gas transport; its new and spare plant's fixed cost and the pay "
    "of the coal kept open; and the output of the plant Britain had, actual and extra running, at the market price "
    "with the carbon taken out, with the merit-order uplift and the gas-price feedback on it, less the net-zero part "
    "of generators' grid and balancing charges.",
    "Not in it: the kept nuclear, imports and pumped storage, the high-voltage grid, balancing, the costs the same on "
    "both roads, and VAT. It is the fossil fleet's power only, not the whole bill.",
    "Per megawatt hour generated, station load included. The run file holds it in the cash of its own year; here "
    "that cash is restated to 2024 prices by CPIH (ONS L522).",
]


def test_the_unit_costs_printed_words_exactly(keys):
    """Printed words are figures too (they are checked like numbers): per MWh generated, station load included; the
    fossil fleet's power only, with grid and balancing named in what is not in it; cash of its year restated by CPIH."""
    for y in range(2002, 2026):
        m = keys[f"road.unit_cost.{y}.real"]["meta"]
        assert m["label"] == UNIT_LABEL.format("2025 (provisional)" if y == 2025 else y), y
        assert m["notes"][:3] == UNIT_NOTES and len(m["notes"]) == 4, y
    assert UNIT_NOTES[1].startswith("Not in it:") and "high-voltage grid" in UNIT_NOTES[1] and "balancing" in UNIT_NOTES[1]


def test_the_eesop_words(keys):
    assert keys["road.eesop_level.2010.real"]["meta"]["label"] == (
        "Electricity side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it, without VAT, 2010")
    assert keys["road.eesop_level_vat.2025.real"]["meta"]["label"] == (
        "VAT on the electricity side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it, "
        "2025 (provisional)")
    for k, e in keys.items():
        if k.startswith("road."):
            assert e["meta"]["print"] is True, k
            assert e["meta"]["price_base"] == "2024 £ (CPIH L522)", k
        if k.startswith("road.eesop_level"):
            assert e["meta"]["basis"] == "modelled", k    # the run file gives these fields no basis label of their own
