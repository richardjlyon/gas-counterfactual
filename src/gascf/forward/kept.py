"""Kept output: nuclear, net imports, pumped storage, and natural-flow hydro (forward-spec.md P1, P9, P10; rulings
C10, C18).

- Nuclear (P9, C10): existing stations only, to their operators' published dates (`reference/forward/
  nuclear_stations.json`, each quote checked in its saved file). Output in year y = v4-s43's 2025 nuclear output
  (DUKES 2026 Table 5.6.E, electricity supplied, read with the engine's own `residual_neso.dukes_56`) x the capacity
  open in y / the 2025 capacity, each station counted for the months it is open, capacities from DUKES 2026 Table 5.11.
  Sizewell B's closing year has no default (C18): `sizewell_b_close` must be one of the two published years (2035
  without the contract, 2055 with it). A year printed with no month is read as closing on 1 January of it (a reading,
  for the conductor: EDF's "20-year Sizewell B life extension (2035-2055)").
- Net imports, pumped storage (P10): v4-s43's 2025 output. The run file holds only their sum with nuclear
  (`years[2025].nuclear_ic_ps_net_twh`); the split is taken from the engine reader the run used,
  `residual_neso.residual_neso_year(2025)` (its `kept` = nuclear + pumped-storage output - pumping + imports -
  exports), which gives the same total. Pumped storage at its 2025 capacity (DUKES 5.7.A, `dukes_57_pumped_hydro`).
- Natural-flow hydro (P10): v4-s43's 2025 output, `fossil_like_for_like.hydro_year(2025, ...)` on the run's own
  half-hours (NESO mix HYDRO, the two missing half-hours at the year's mean, as the run filled them).

Hours (P1): nuclear, net imports and hydro flat; pumped storage's output in the highest hours of the year's curve up
to its capacity (No. 1's `residual_neso.peak_shave`, called on hourly values).

Pumping (ruling C25): held at its 2025 energy (1.512 TWh, from the same reader, so the four parts add to the run
file's kept total exactly), placed as the mirror of P1's rule for the output: in the lowest hours of the year's curve
(less the flat parts), up to pumped storage's capacity (`peak_shave` on the curve turned upside down). It is a
negative kept part (`hourly_mw()["pumping"]`, MW <= 0): taken off kept output, so added to the demand the fleet must
meet in those hours, and netted inside kept output's money at the stand-in price of the hours it falls in
(`dispatch.run_year` pays every kept part at the hour's price). It sits in the lowest hours, so the sizing peak is
untouched. The model's own placing, labelled so.
"""
from __future__ import annotations

import html
import json
import re
from functools import lru_cache
from pathlib import Path

from gascf import fossil_like_for_like as LFL
from gascf import residual_neso as rn
from gascf.forward import run_s43
from gascf.forward.sources import checked
from gascf.forward.stations import _full_list

ROOT = Path(__file__).resolve().parents[3]
STATIONS = ROOT / "reference/forward/nuclear_stations.json"
YEAR = 2025

QUANTITIES = {
    "plant.nuclear.twh": {"unit": "TWh", "basis": "modelled",
                          "label": "Nuclear output: Report No. 1's 2025 output times the share of 2025's capacity "
                                   "still open, stations closing on their operators' published dates"},
    "plant.imports.twh": {"unit": "TWh", "basis": "estimated",
                          "label": "Net imports through the interconnectors, held at Report No. 1's 2025"},
    "plant.pumped_storage.twh": {"unit": "TWh", "basis": "estimated",
                                 "label": "Pumped storage's output, held at 2025's, in the highest hours"},
    "plant.pumping.twh": {"unit": "TWh", "basis": "estimated",
                          "label": "Electricity pumped storage takes to pump, held at 2025's, in the lowest hours (the "
                                   "model's own placing); netted inside kept output"},
    "plant.hydro.twh": {"unit": "TWh", "basis": "estimated",
                        "label": "Natural-flow hydro's output, held at Report No. 1's 2025"},
}

# Sizewell B's closing year is an input of every run (ruling C18; settled at 2035): the nuclear output label says it.
_NUCLEAR_EXCEPT = {2055: "", 2035: (", except Sizewell B, closed from 2035, its date without the subsidy contract "
                                    "that would extend it")}


def labels(*, sizewell_b_close: int) -> dict:
    """The labels of this module's quantities as printed under Sizewell B's closing year `sizewell_b_close`."""
    if sizewell_b_close not in _NUCLEAR_EXCEPT:
        raise ValueError(f"Sizewell B's closing year {sizewell_b_close!r}: one of {sorted(_NUCLEAR_EXCEPT)}")
    out = {k: dict(v) for k, v in QUANTITIES.items()}
    out["plant.nuclear.twh"]["label"] += _NUCLEAR_EXCEPT[sizewell_b_close]
    return out


@lru_cache(maxsize=None)
def _file() -> dict:
    return json.loads(STATIONS.read_text())


def _text(rel: str) -> str:
    t = checked(rel).read_text(encoding="utf-8", errors="replace")
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t)))


def check_sources() -> None:
    for s in _file()["stations"]:
        for q in ([s] if s.get("generates_to") else s["published"]):
            if q["quote"] not in _text(q["source"]):
                raise ValueError(f"{STATIONS.name}: {s['site']}: quote not in {q['source']}")


@lru_cache(maxsize=None)
def nuclear_capacity_mw() -> dict[str, float]:
    sites = [s["site"] for s in _file()["stations"]]
    rows = [d for d in _full_list() if str(d["Technology"]).strip() == "Nuclear"]
    out = {}
    for site in sites:
        hit = [d for d in rows if str(d["Site Name"]).strip() == site]
        if len(hit) != 1:
            raise ValueError(f"DUKES 5.11: {len(hit)} nuclear rows for {site!r}")
        out[site] = float(hit[0]["InstalledCapacity (MW)"])
    if len(rows) != len(sites):
        raise ValueError(f"DUKES 5.11 lists {len(rows)} nuclear stations, the file {len(sites)}")
    return out


def _months_open(year: int, s: dict, sizewell_b_close: int) -> int:
    if s.get("generates_to"):
        y, m = (int(x) for x in s["generates_to"].split("-"))
        return 12 if year < y else (m if year == y else 0)
    years = {p["closes"] for p in s["published"]}
    if sizewell_b_close not in years:
        raise ValueError(f"{s['site']}: closing year {sizewell_b_close} is not one of the published {sorted(years)}")
    return 12 if year < sizewell_b_close else 0


def nuclear_2025_twh() -> float:
    return rn.dukes_56()["nuclear_supplied"][YEAR] / 1e3


def nuclear_open_mw(year: int, *, sizewell_b_close: int) -> float:
    cap = nuclear_capacity_mw()
    return sum(cap[s["site"]] * _months_open(year, s, sizewell_b_close) / 12 for s in _file()["stations"])


def nuclear_twh(year: int, *, sizewell_b_close: int) -> float:
    """C10: 2025's output x capacity open in `year` (months open) / 2025's capacity."""
    if year < YEAR:
        raise ValueError(f"{year}: the forward rule starts after {YEAR}")
    cap_2025 = sum(nuclear_capacity_mw().values())
    return nuclear_2025_twh() * nuclear_open_mw(year, sizewell_b_close=sizewell_b_close) / cap_2025


@lru_cache(maxsize=None)
def _rows():
    return rn.residual_neso_year(YEAR)


@lru_cache(maxsize=None)
def parts_2025_twh() -> dict[str, float]:
    """v4-s43's 2025 kept output by part, from the run's own reader; checked against the run file's sum."""
    rows = _rows()
    p = {"nuclear": sum(r.nuclear for r in rows) / 2e6,
         "imports": sum(r.imports - r.exports for r in rows) / 2e6,
         "pumped_storage": sum(r.ps_gen for r in rows) / 2e6,
         "pumping": sum(r.pumping for r in rows) / 2e6}
    total = run_s43.year_row(YEAR)["nuclear_ic_ps_net_twh"]
    got = p["nuclear"] + p["imports"] + p["pumped_storage"] - p["pumping"]
    if abs(got - total) > 1e-9 * total:
        raise ValueError(f"kept output parts add to {got} TWh, the run file holds {total}")
    return p


def pumped_storage_mw() -> float:
    return rn.dukes_57_pumped_hydro()[YEAR]


@lru_cache(maxsize=None)
def hydro_2025_twh() -> float:
    keys = tuple((r.day, r.period) for r in _rows())
    return sum(LFL.hydro_year(YEAR, keys)) / 2e6


def hourly_mw(year: int, curve_gw: list[float], *, sizewell_b_close: int) -> dict[str, list[float]]:
    """Each kept part's output hour by hour, MW, on the year's demand curve (GW, one value an hour)."""
    n = len(curve_gw)
    p = parts_2025_twh()
    flat = {"nuclear": nuclear_twh(year, sizewell_b_close=sizewell_b_close), "imports": p["imports"],
            "hydro": hydro_2025_twh()}
    out = {k: [v * 1e6 / n] * n for k, v in flat.items()}
    base = sum(v[0] for v in out.values())
    load = [c * 1e3 - base for c in curve_gw]
    # peak_shave works in half-hours (energy = sum x 0.5 h): half the energy gives the hourly placement
    out["pumped_storage"] = rn.peak_shave(load, p["pumped_storage"] * 1e6 / 2, pumped_storage_mw())
    # C25: the mirror, in the lowest hours: the highest hours of the curve turned upside down
    out["pumping"] = [-x for x in rn.peak_shave([-x for x in load], p["pumping"] * 1e6 / 2, pumped_storage_mw())]
    return out
