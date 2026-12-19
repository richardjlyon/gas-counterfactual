"""v4-s43's 2025, as the forward model reads it (forward-spec.md 1.4, 2.3, 2.9; ruling C13).

Seam: `gascf.forward.run_s43`: the released run file `out/v4/2026-10-24-s43.json`, its sha256 checked against its row
in `releases.yaml` when read. Expected values are typed from the run file's own fields as item 14 and item 10 of
`items-1-16.md` print them (sha256 dccd97d5...): `years[2025].volume_twh` 264.899257; `fleet["2025"]`
`.margin_fraction` 0.07377049180327869, `.imports_contracted_gw` 6.958939999999999, `.sizing_peak_gross_gw`
47.53985882351792, `.firm_requirement_gw` 44.08795758918727; `firm_capacity["2025"].gasonly_cm_split_gw.unlisted_gw`
2.3110595517612382."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def R():
    from gascf.forward import run_s43
    run_s43.reset()
    yield run_s43
    run_s43.reset()


def test_the_2025_volume(R):
    assert R.volume_2025_twh() == 264.899257


def test_the_standards_fixed_terms_held_at_2025(R):
    t = R.standard_terms_2025()
    assert t["margin"] == 0.07377049180327869
    assert t["contracted_gw"] == 6.958939999999999
    assert t["own_gw"] == 2.3110595517612382


def test_the_2025_sizing_peak_and_requirement_for_the_join(R):
    t = R.standard_terms_2025()
    assert t["sizing_peak_gw"] == 47.53985882351792
    assert t["firm_requirement_gw"] == 44.08795758918727
    # item 10's hand check: 47.53985882 x 1.07377049 - 6.95894 = 44.08795 GW
    assert 47.53985882 * 1.07377049 - 6.95894 == pytest.approx(t["firm_requirement_gw"], abs=1e-5)


def test_a_run_file_whose_bytes_are_not_the_released_ones_stops_the_run(R, tmp_path, monkeypatch):
    bad = tmp_path / "2026-10-24-s43.json"
    d = json.loads((ROOT / "out/v4/2026-10-24-s43.json").read_text())
    d["years"][-1]["volume_twh"] = 1.0
    bad.write_text(json.dumps(d))
    monkeypatch.setattr(R, "RUN_FILE", bad)
    with pytest.raises(R.RunFileError, match="sha256"):
        R.volume_2025_twh()


def test_the_release_row_names_this_run_file(R):
    assert R.RELEASE == "v4-s43"
    assert R.run_sha256() == "dccd97d56efa9b4b26bc68604b8ae7f0204e40a9c1126a653886e268d28b49e4"
