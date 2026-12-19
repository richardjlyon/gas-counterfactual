"""v4-s43's 2025, read from the released run file (forward-spec.md 1.4, 2.3, 2.9; ruling C13).

The forward model starts from the road's own 2025. It reads it from the released run file
`out/v4/2026-10-24-s43.json`, never a freshly built 2025, so the join is the same bytes on every machine (lessons
log 35). The file's sha256 is checked against its row in `releases.yaml` (the release named by RELEASE) when read.

Money read from here is cash of 2025 (`national_gbp_m_nominal`); restate it by `money.s43_cash_2025_to_2024` (1.2).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
RELEASES = ROOT / "releases.yaml"
RELEASE = "v4-s43"
RUN_FILE = ROOT / "out/v4/2026-10-24-s43.json"
YEAR = 2025


class RunFileError(LookupError):
    pass


_cache: dict = {}


def reset() -> None:
    _cache.clear()


def run_sha256() -> str:
    """The run file's sha256 as RELEASE's row in releases.yaml records it."""
    rows = [r for r in json.loads(Path(RELEASES).read_text())["releases"] if r["version"] == RELEASE]
    if len(rows) != 1:
        raise RunFileError(f"releases.yaml: {len(rows)} rows for {RELEASE}")
    return rows[0]["run_sha256"]


def _run() -> dict:
    if "run" not in _cache:
        b = Path(RUN_FILE).read_bytes()
        h, want = hashlib.sha256(b).hexdigest(), run_sha256()
        if h != want:
            raise RunFileError(f"{RUN_FILE}: sha256 {h} is not {RELEASE}'s released run file {want}")
        _cache["run"] = json.loads(b)
    return _cache["run"]


def year_row(year: int = YEAR) -> dict:
    rows = [r for r in _run()["years"] if r["year"] == year]
    if len(rows) != 1:
        raise RunFileError(f"run file: {len(rows)} rows for year {year}")
    return rows[0]


def volume_2025_twh() -> float:
    """`years[2025].volume_twh`: No. 1's "NESO ND + embedded wind + embedded solar" (spec.md §4.1), measured."""
    return year_row(YEAR)["volume_twh"]


def standard_terms_2025() -> dict:
    """The reliability standard's terms as v4-s43 holds them for 2025 (item 10): the margin
    (`fleet.margin_fraction`), the interconnectors' contracted firm capacity (`fleet.imports_contracted_gw`), the
    `own` term (`firm_capacity.gasonly_cm_split_gw.unlisted_gw`, the run's export of `unlisted_firm_gw`), and, for
    the join tests, the sizing peak (`fleet.sizing_peak_gross_gw`) and the firm requirement
    (`fleet.firm_requirement_gw`)."""
    run = _run()
    f, fc = run["fleet"][str(YEAR)], run["firm_capacity"][str(YEAR)]["gasonly_cm_split_gw"]
    return {"margin": f["margin_fraction"], "contracted_gw": f["imports_contracted_gw"], "own_gw": fc["unlisted_gw"],
            "sizing_peak_gw": f["sizing_peak_gross_gw"], "firm_requirement_gw": f["firm_requirement_gw"]}


def fleet_row(year: int = YEAR) -> dict:
    """`fleet[<year>]` of the released run file (stage 2: `existing_gw`, `coal_lf`, `kept_stations`)."""
    f = _run()["fleet"]
    if str(year) not in f:
        raise RunFileError(f"run file: no fleet row for {year}")
    return f[str(year)]


def gasonly_lines(year: int = YEAR) -> dict:
    """`bills[<year>].gasonly` of the released run file by line id (GO1, GO1k, ...), each line as the file holds it."""
    b = _run()["bills"]
    if str(year) not in b:
        raise RunFileError(f"run file: no bills row for {year}")
    return {ln["id"]: ln for ln in b[str(year)]["gasonly"]}
