"""The forward model's copy of the series' conventions file (forward-spec.md §9.1, §8.1; release checks R5, R6).

Seam: `gascf.forward.conventions`, the only door the forward model has to the conventions file: `get(key, year)`,
`version()`, `keys_read()`. The copy is `reference/conventions/conventions-1.0.2.json`, pinned by sha256, with the
series' `versions.tsv` copied beside it (ruling C12). Expected values are typed from the frozen file's own printed
values (`deflator.cpih` 2024 132.9; `price_base.year` 2024) and from versions.tsv's line for 1.0.2, never computed
by the code under test."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
COPY = ROOT / "reference/conventions/conventions-1.0.2.json"
VERSIONS = ROOT / "reference/conventions/versions.tsv"
# versions.tsv, line "1.0.2", column 3, as the series froze it on 23 Nov 2026.
SHA_102 = "a85e1bf0226094b07c14eb50f3829b0337224fb43846bc06f8eefb1114237cb3"


@pytest.fixture
def C():
    from gascf.forward import conventions
    conventions.reset()
    yield conventions
    conventions.reset()


def test_the_copy_is_the_version_versions_tsv_froze(C):
    line = [ln.split("\t") for ln in VERSIONS.read_text().splitlines() if ln.startswith("1.0.2\t")]
    assert len(line) == 1 and line[0][2] == SHA_102
    assert hashlib.sha256(COPY.read_bytes()).hexdigest() == SHA_102
    assert C.PIN_SHA256 == SHA_102
    assert C.version() == "1.0.2"


def test_a_copy_whose_bytes_differ_from_the_pin_stops_the_run(C, tmp_path, monkeypatch):
    bad = tmp_path / "conventions-1.0.2.json"
    d = json.loads(COPY.read_text())
    d["keys"]["price_base.year"]["value"] = 2023
    bad.write_text(json.dumps(d))
    monkeypatch.setattr(C, "COPY", bad)
    with pytest.raises(C.ConventionsError, match="sha256"):
        C.get("price_base.year")


def test_a_pin_that_versions_tsv_does_not_hold_stops_the_run(C, tmp_path, monkeypatch):
    v = tmp_path / "versions.tsv"
    v.write_text(VERSIONS.read_text().replace(SHA_102, "0" * 64))
    monkeypatch.setattr(C, "VERSIONS", v)
    with pytest.raises(C.ConventionsError, match="versions.tsv"):
        C.get("price_base.year")


def test_a_value_and_a_years_value_are_read_by_key(C):
    assert C.get("price_base.year") == 2024                # "value": 2024
    assert C.get("deflator.cpih", 2024) == 132.9           # "2024": 132.9
    assert C.get("deflator.cpih_forecast", 2031) == 160.28246475


def test_a_missing_key_stops_the_run(C):
    with pytest.raises(C.ConventionsError, match="no key"):
        C.get("deflator.cpih_after_2031")


def test_a_missing_year_stops_the_run_never_a_fallback(C):
    with pytest.raises(C.ConventionsError, match="no year 2026"):
        C.get("deflator.cpih", 2026)                       # outturn ends at 2025


def test_a_year_asked_of_a_single_value_stops_the_run(C):
    with pytest.raises(C.ConventionsError, match="not a series"):
        C.get("price_base.year", 2024)


@pytest.mark.parametrize("key", [
    "prices.desnz.carbon.electricity_supply", "prices.desnz.carbon.industry_services",
    "prices.desnz.carbon.rule_northern_ireland",
])
def test_every_carbon_key_is_refused(C, key):
    with pytest.raises(C.RefusedKey):
        C.get(key, 2030) if "rule" not in key else C.get(key)


@pytest.mark.parametrize("case", ["reference", "low", "high"])
@pytest.mark.parametrize("which", ["electricity_baseload", "electricity_volume_weighted"])
def test_every_desnz_power_price_is_refused(C, case, which):
    with pytest.raises(C.RefusedKey):
        C.get(f"prices.desnz.{case}.{which}", 2030)


def test_a_refused_key_is_refused_before_it_is_read_and_is_not_recorded(C):
    with pytest.raises(C.RefusedKey):
        C.get("prices.desnz.carbon.electricity_supply", 2030)
    assert C.keys_read() == set()


def test_every_key_read_is_recorded(C):
    C.get("deflator.cpih", 2024)
    C.get("prices.desnz.reference.natural_gas", 2030)
    assert C.keys_read() == {"deflator.cpih", "prices.desnz.reference.natural_gas"}


def test_a_planted_carbon_read_is_caught_by_the_record(C, monkeypatch):
    """R5's planted fault: code that reaches past the refusal into the file still shows in the record, and the
    check of the record fails it."""
    monkeypatch.setattr(C, "_refused", lambda key: False)
    C.get("prices.desnz.carbon.electricity_supply", 2030)
    with pytest.raises(C.RefusedKey):
        C.assert_none_refused_read()


def test_a_clean_record_passes_the_check(C):
    C.get("deflator.cpih", 2024)
    C.assert_none_refused_read()
