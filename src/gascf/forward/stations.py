"""The stations the country has at the end of 2025 (forward-spec.md P1, P7, R2; rulings C2, C8, C13).

The plant Britain has starts as v4-s43's `fleet["2025"].existing_gw`, four blocks by fuel (coal, CCGT, other gas,
oil), read from the released run file (`run_s43.fleet_row`). Each block is made into a list of stations, for the
life rule (P7):

- CCGT, other gas and oil: DUKES 2026 Table 5.11 (`data/raw/DUKES_5.11.xlsx`, sheet "5.11 Full list", the edition
  for 2025, ruling C2), Great Britain only (Northern Ireland is outside the blocks), a station opened in 2026 left
  out (VPI Immingham B). CCGT: Type "CCGT"; other gas: every other "Natural Gas" station; oil: "Diesel/Gas Oil".
- Coal: the stations No. 1's closure register keeps open on the road (`fossil_like_for_like.kept_open(2025)`, at the
  register's capacities, which is what the block is made of), each with its year commissioned from the last DUKES
  edition that lists it (`reference/forward/kept_coal_last_listing.json` names the sheet, site and fuel; the year
  is read from the sheet), its pollution filters (`abatement_needed`) and, for the units 2025's coal rule holds to
  an IED hours cap, those hours (`fossil_like_for_like.ied_capped_units(2025, <2025's rule>)`, held after 2025, P6).

Each station's capacity is scaled so the list adds to its block exactly (R2); the factors are check quantities (C8,
`scale_factors`). The scaling keeps ages and unit sizes in proportion; the blocks are DUKES 5.7's December rows
for major power producers with "Mixed or dual fired" folded into other gas, a class 5.11 does not print.

Life by kind (P7): CCGT EGC 2025 Annex A "Operating lifetime" of "Gas CCGT 93% Load Factor"; other gas and oil the
open-cycle plant's ("Gas OCGT 760MW 30% Load Factor"; EGC prints no oil plant); coal PB 2012's "Plant Operating
Period", medium (`reference/cost_editions.yaml`, `pb2012_coal`). Each read from the 2030 column, the first EGC 2025
prints (every column prints the same). `life_end` = commissioned + life: from that year on a station is past its
life (it bears the extension cost where P6 gives one; it does not close for that reason).

R2's printed check beside: `real_2025_fleet_by_kind`, the Great Britain rows of the same sheet summed by
Technology and Type, wind and solar included.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import openpyxl

from gascf import fossil_fleet as ff
from gascf import fossil_like_for_like as LFL
from gascf.forward import run_s43
from gascf.official import read_desnz_plants

ROOT = Path(__file__).resolve().parents[3]
DUKES_511 = ROOT / "data/raw/DUKES_5.11.xlsx"
FULL_LIST = "5.11 Full list"
EDITION_YEAR = 2025                   # the 2025 fleet; DUKES 2026 is the edition for 2025 (C2)
LAST_LISTING = ROOT / "reference/forward/kept_coal_last_listing.json"
EGC2025 = ROOT / "data/raw/desnz_egc/s18d-EGC2025_AnnexA_current.xlsx"
CCGT_COL, OCGT_COL = "Gas CCGT 93% Load Factor", "Gas OCGT 760MW 30% Load Factor"
BLOCKS = ("coal", "ccgt", "other_gas", "oil")
KIT_TECH = {"coal": "coal", "ccgt": "ccgt", "other_gas": "ocgt", "oil": "ocgt"}   # No. 1's kept_costs mapping

QUANTITIES = {
    "check.station_scale": {"unit": "ratio", "basis": "modelled",
                            "label": "Each block's capacity in Report No. 1's 2025 fleet over the sum of its "
                                     "stations in DUKES 2026 Table 5.11 (each station's capacity is multiplied by it)"},
    "check.real_fleet_2025": {"unit": "MW", "basis": "measured",
                              "label": "Great Britain's power stations of major power producers by kind, DUKES 2026 "
                                       "Table 5.11 (end of May 2026, stations opened in 2026 left out)"},
}


@dataclass(frozen=True)
class Station:
    name: str
    unit: str
    block: str                    # coal, ccgt, other_gas, oil
    mw_source: float              # DUKES 5.11 (gas, oil) or the closure register (coal)
    mw: float                     # scaled so the block adds to v4-s43's
    commissioned: int
    life_years: int
    filters: str | None = None    # coal: the register's abatement_needed
    cap_hours: float | None = None   # coal: IED hours a year, 2025's rule held

    @property
    def life_end(self) -> int:
        return self.commissioned + self.life_years

    @property
    def tech(self) -> str:
        return KIT_TECH[self.block]


def blocks_2025_mw() -> dict[str, float]:
    """`fleet["2025"].existing_gw`, MW."""
    e = run_s43.fleet_row(EDITION_YEAR)["existing_gw"]
    return {k: e[k] * 1e3 for k in BLOCKS}


@lru_cache(maxsize=None)
def _sheet(name: str) -> tuple:
    wb = openpyxl.load_workbook(DUKES_511, read_only=True, data_only=True)
    return tuple(wb[name].iter_rows(values_only=True))


def _full_list() -> list[dict]:
    rows = _sheet(FULL_LIST)
    h = next(i for i, r in enumerate(rows) if r and r[1] == "Site Name")
    hdr = [str(x).strip() if x else "" for x in rows[h]]
    out = []
    for r in rows[h + 1:]:
        if not r or not r[1]:
            continue
        d = dict(zip(hdr, r))
        out.append(d)
    return out


def _mw(d: dict) -> float:
    return float(d["InstalledCapacity (MW)"])


def _gb_open_2025(d: dict) -> bool:
    return d["Country"] != "Northern Ireland" and int(str(d["Year Commissioned"])) <= EDITION_YEAR


def _block_of(d: dict) -> str | None:
    fuel, typ = str(d["Primary Fuel"] or "").strip(), str(d["Type"] or "").strip()
    if fuel == "Natural Gas":
        return "ccgt" if typ == "CCGT" else "other_gas"
    if fuel == "Diesel/Gas Oil":
        return "oil"
    return None


@lru_cache(maxsize=None)
def life_years() -> dict[str, int]:
    from gascf.forward.sources import checked
    p = read_desnz_plants(checked("data/raw/desnz_egc/s18d-EGC2025_AnnexA_current.xlsx"))     # No. 1's pin (A-S11)
    gas, ocgt = p[(CCGT_COL, 2030)].life_years, p[(OCGT_COL, 2030)].life_years
    coal = int(ff.cost_editions()["tables"]["pb2012_coal"]["rows"]["life_years"]["medium"])
    return {"ccgt": gas, "other_gas": ocgt, "oil": ocgt, "coal": coal}


def _year_in_sheet(sheet: str, site: str, fuel: str) -> int:
    rows = _sheet(sheet)
    h = next(i for i, r in enumerate(rows[:15]) if any(isinstance(x, str) and "ommission" in x for x in r))
    j = next(k for k, x in enumerate(rows[h]) if isinstance(x, str) and "ommission" in x)
    hits = [r for r in rows[h + 1:] if r and any(isinstance(x, str) and x.strip() == site for x in r)
            and any(isinstance(x, str) and x.strip() == fuel for x in r)]
    if len(hits) != 1:
        raise ValueError(f"{sheet}: {len(hits)} rows for {site!r} / {fuel!r}")
    return int(str(hits[0][j]).strip())


def _kept_coal() -> list[tuple[str, str, float, str | None, float | None, int]]:
    reg = str(LFL.CLOSURES_FILE)          # the register v4-s43 ran on, never a test fixture
    k = LFL.kept_open(EDITION_YEAR, path=reg)
    regs = {(r["station"], r["unit"]): r for r in LFL.read_closures(reg)}
    rule = run_s43.fleet_row(EDITION_YEAR)["coal_lf"]["rule"]
    capped = {(s, u): h for s, u, _, _, h in LFL.ied_capped_units(EDITION_YEAR, rule, reg)}
    where = {(e["station"], e["unit"]): e for e in json.loads(LAST_LISTING.read_text())["stations"]}
    out = []
    for st, unit, mw, _reason in k["stations"]:
        if (st, unit) not in where:
            raise ValueError(f"{LAST_LISTING.name}: no last listing for kept coal {st} / {unit}")
        if LFL.stack_kind(regs[(st, unit)]) != "coal":
            raise ValueError(f"kept station {st} / {unit} is not coal; the 2025 register keeps coal only")
        w = where[(st, unit)]
        out.append((st, unit, mw, regs[(st, unit)]["abatement_needed"], capped.get((st, unit)),
                    _year_in_sheet(w["sheet"], w["site"], w["fuel"])))
    return out


@lru_cache(maxsize=None)
def _lists() -> dict[str, list[tuple]]:
    """{block: [(name, unit, mw_source, commissioned, filters, cap_hours)]} before scaling."""
    out = {b: [] for b in BLOCKS}
    for d in _full_list():
        b = _block_of(d)
        if b and _gb_open_2025(d):
            out[b].append((str(d["Site Name"]).strip(), "all", _mw(d), int(str(d["Year Commissioned"])), None, None))
    for st, unit, mw, filt, hrs, yr in _kept_coal():
        out["coal"].append((st, unit, mw, yr, filt, hrs))
    return out


def scale_factors() -> dict[str, float]:
    """Block over the sum of its stations (C8)."""
    b, ls = blocks_2025_mw(), _lists()
    return {k: b[k] / math.fsum(x[2] for x in ls[k]) for k in BLOCKS}


@lru_cache(maxsize=None)
def fleet_2025() -> tuple[Station, ...]:
    """Every station of the four blocks, scaled so each block adds to v4-s43's exactly (the last station of a block
    takes the block less the rest, so the sum is the block to the last digit)."""
    b, ls, f, life = blocks_2025_mw(), _lists(), scale_factors(), life_years()
    out = []
    for k in BLOCKS:
        rows = ls[k]
        scaled = [x[2] * f[k] for x in rows]
        scaled[-1] = b[k] - math.fsum(scaled[:-1])
        for (name, unit, mw0, yr, filt, hrs), mw in zip(rows, scaled):
            out.append(Station(name, unit, k, mw0, mw, yr, life[k], filt, hrs))
    return tuple(out)


def real_2025_fleet_by_kind() -> dict[tuple[str, str], float]:
    """R2's printed check: Great Britain rows of DUKES 2026 Table 5.11's full list by (Technology, Type), MW."""
    out: dict[tuple[str, str], float] = {}
    for d in _full_list():
        if not _gb_open_2025(d):
            continue
        k = (str(d["Technology"]).strip(), str(d["Type"]).strip())
        out[k] = out.get(k, 0.0) + _mw(d)
    return out
