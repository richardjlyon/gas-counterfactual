"""Power stations' share of the high-voltage grid charge: the whole charge's, and onshore only's (aios-harness#310;
report-series ADR 0293; the conductor's rulings F1 to F3).

The normal system's high-voltage grid (`networks`, G1) is v4-s43's 2025 line, which has the generators' share of
NESO's whole charge taken off (`grid.tnuos_gen_share_cy`, 23.0% in 2025). Most of that share is offshore wind
farms' own local tariffs for their cables to shore, and the normal system starts with no offshore wind (the high
fuel prices build some, each farm's connection in its own use-of-system charge). This module reads,
from the saved NESO tariff tables of the two charging years calendar 2025 needs, the cells of each share:

- whole: G.R ÷ the total to collect (what `grid.tnuos_gen_share_fy` reads);
- onshore only (F1): (G.R − the offshore local tariffs' revenue) ÷ (the total − the row "Offshore (plus
  interconnector contribution / allowance)");
- the other reading (F1's weak point): the same over the total less the offshore owners' pass-through alone;
- the bound (F2's weak point): the onshore local circuit and substation tariffs alone over the onshore total;

each charging year's, and calendar 2025's by `grid.fy_to_cy`. Every cell is found by its printed label, in the
January Final column (the pass-through by its charging year's column); a label that is missing or printed twice
stops the run. Each workbook is read through `sources.checked`, so its sha256 is checked and the run records it.
"""
from __future__ import annotations

from functools import lru_cache

import openpyxl

from gascf.forward.sources import checked

WORKBOOKS = {2024: "data/raw/neso/tnuos/Final_TNUoS_Tariffs_2024-25_Tables.xlsx",
             2025: "data/raw/neso/tnuos/Final_TNUoS_Tariffs_2025-26_Tables.xlsx"}
CLOCK_EXPORT = "out/clock/v4-s43.json"     # v4-s43's released Clock export, checked by its row in releases.yaml
FINAL = "January Final"
LABELS = {"generators": "Revenue recovered from generation (£m)",
          "total": "Total to Collect from TNUoS",
          "offshore_local": "Revenue from Offshore Local tariffs",
          "offshore_row": "Offshore (plus interconnector contribution / allowance)",
          "onshore_local_circuit": "Revenue from Onshore Local Circuit tariffs",
          "onshore_local_substation": "Revenue from Onshore Local Substation tariffs"}
# the offshore owners' pass-through, printed by charging year (its label carries the line's code in one year only)
OWNERS = {2024: "Offshore Transmission Pass-Through (B7)", 2025: "Offshore Transmission Pass-Through"}


class LabelError(LookupError):
    pass


def _fy_name(fy: int) -> str:
    return f"{fy}/{(fy + 1) % 100:02d}"


@lru_cache(maxsize=None)
def _sheets_at(rel: str) -> dict:
    """Every sheet of the saved workbook `rel` as rows of values, after its fingerprint check."""
    wb = openpyxl.load_workbook(checked(rel), read_only=True, data_only=True)
    try:
        return {ws.title: [tuple(r) for r in ws.iter_rows(values_only=True)] for ws in wb.worksheets}
    finally:
        wb.close()


def _grid(fy: int) -> dict:
    """Every sheet of the year's workbook as rows of values."""
    return _sheets_at(WORKBOOKS[fy])


def _find(sheets: dict, text: str) -> list[tuple[str, int, int]]:
    return [(s, i, j) for s, rows in sheets.items() for i, r in enumerate(rows) for j, c in enumerate(r)
            if isinstance(c, str) and c.strip() == text]


def _cell_in(sheets: dict, rel: str, label: str, column: str) -> float:
    hits = _find(sheets, label)
    if len(hits) != 1:
        raise LabelError(f"{rel}: {label!r} printed {len(hits)} times, not once")
    s, i, _ = hits[0]
    cols = [(a, j) for (_, a, j) in _find({s: sheets[s]}, column)]
    if len(cols) != 1:
        raise LabelError(f"{rel}, sheet {s}: column {column!r} printed {len(cols)} times, not once")
    v = sheets[s][i][cols[0][1]]
    if not isinstance(v, (int, float)) or isinstance(v, bool):
        raise LabelError(f"{rel}, sheet {s}: {label!r} under {column!r} is {v!r}, not a number")
    return float(v)


def _cell(fy: int, label: str, column: str) -> float:
    return _cell_in(_grid(fy), WORKBOOKS[fy], label, column)


def cell_at(rel: str, label: str, column: str) -> float:
    """The number printed once as `label` in the saved workbook `rel`, in the column headed `column` once on its sheet
    (v4-s47: the past years' reader, `gascf.onshore_share`, reads the earlier workbooks so)."""
    return _cell_in(_sheets_at(rel), rel, label, column)


@lru_cache(maxsize=None)
def cells(fy: int) -> dict:
    """The charging year's cells, £m nominal, by their printed labels."""
    out = {k: _cell(fy, lab, FINAL) for k, lab in LABELS.items()}
    out["offshore_owners"] = _cell(fy, OWNERS[fy], _fy_name(fy))
    return out


def _shares(c: dict) -> dict:
    onshore_total = c["total"] - c["offshore_row"]
    return {"whole": c["generators"] / c["total"],
            "onshore_only": (c["generators"] - c["offshore_local"]) / onshore_total,
            "owners_only": (c["generators"] - c["offshore_local"]) / (c["total"] - c["offshore_owners"]),
            "onshore_local_only": (c["onshore_local_circuit"] + c["onshore_local_substation"]) / onshore_total}


def shares_fy() -> dict[int, dict]:
    """Each charging year's four shares (keyed by its start year, 2024 = 2024/25)."""
    return {fy: _shares(cells(fy)) for fy in WORKBOOKS}


def clock_grid_2025_gbp_m() -> float:
    """The v4-s43 Clock export's 2025 high-voltage grid, generators' share included, £m cash of 2025; the file is
    checked against its sha256 in `releases.yaml` (v4-s43's row)."""
    import hashlib
    import json

    from gascf.forward import run_s43
    rows = [r for r in json.loads(run_s43.RELEASES.read_text())["releases"] if r["version"] == run_s43.RELEASE]
    if rows[0]["clock_export_file"] != CLOCK_EXPORT:
        raise run_s43.RunFileError(f"releases.yaml names {rows[0]['clock_export_file']}, not {CLOCK_EXPORT}")
    p = run_s43.ROOT / CLOCK_EXPORT
    b = p.read_bytes()
    if hashlib.sha256(b).hexdigest() != rows[0]["clock_export_sha256"]:
        raise run_s43.RunFileError(f"{p.name}: not {run_s43.RELEASE}'s released Clock export")
    return json.loads(b)["grid"]["years"]["2025"]["central_gbp"] / 1e6


def _go5_2025_gbp_m() -> float:
    from gascf.forward import run_s43
    return run_s43.gasonly_lines(2025)["GO5"]["national_gbp_m_nominal"]


@lru_cache(maxsize=None)
def shares_2025() -> dict:
    """Calendar 2025's four shares (`grid.fy_to_cy`). Stops unless the whole share is `grid.tnuos_gen_share_cy`'s to
    1e-12 and the released run file's GO5 2025 over the Clock export's share-included 2025 is one less it to 1e-9."""
    from gascf import grid
    f = shares_fy()
    out = {k: grid.fy_to_cy({fy: f[fy][k] for fy in f}, range(2025, 2026))[2025] for k in f[2025]}
    own = grid.tnuos_gen_share_cy(range(2025, 2026))[2025]
    if abs(out["whole"] - own) > 1e-12:
        raise ValueError(f"the whole share read here, {out['whole']}, is not Report No. 1's {own}")
    ratio = _go5_2025_gbp_m() / clock_grid_2025_gbp_m()
    if abs(ratio - (1 - out["whole"])) > 1e-9 * (1 - out["whole"]):
        raise ValueError(f"GO5 2025 over the Clock export's 2025 is {ratio}, not 1 - {out['whole']}")
    return out


def same_pounds_2025() -> dict:
    """F3's weak point: today's generators' pounds less the offshore local tariffs, calendar 2025 (£m cash), and
    their share of the normal grid with the share in (the Clock export's 2025)."""
    from gascf import grid
    c = {fy: cells(fy) for fy in WORKBOOKS}
    v = grid.fy_to_cy({fy: c[fy]["generators"] - c[fy]["offshore_local"] for fy in c}, range(2025, 2026))[2025]
    return {"gbp_m_nominal": v, "share": v / clock_grid_2025_gbp_m()}
