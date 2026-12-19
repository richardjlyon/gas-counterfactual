"""v4-s44: keys on the road's past years that move no figure, read from the run file, never re-derived.

- `road.unit_cost.<year>.real`, 2002-2025 (2025 provisional), £/MWh in 2024 prices: the run file's
  `fleet[<year>].gbp_per_mwh`, which is the cash of its own year (bills.fleet_lfl applies no deflator), restated to
  2024 prices by CPIH (ONS L522, `gascf.deflator_cpih`). It is the fossil fleet's power line before the station-load
  cut, over the fleet's own generation: a cost of power only.
- `road.eesop_level.<year>.real` and `road.eesop_level_vat.<year>.real`, 2002-2026, £m in 2024 prices: the electricity
  side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it, without VAT and its VAT apart, from
  `on_the_road.years[<year>]`; 2026 is 2025's level carried on, flat in real terms (the road's own rule)."""
from __future__ import annotations

from gascf import deflator_cpih
from gascf.figures import PRICE_BASE_LABEL, PRICE_BASE_YEAR, RUN_DEFLATOR
from tools.figures_keys.on_the_road import _INTERIM

UNIT_YEARS = list(range(2002, 2026))
EESOP_YEARS = list(range(2002, 2027))
LAST_RUN_YEAR = 2025          # the run file's last year; 2026 carries it on
PROVISIONAL = {2025}

UNIT_NOTES = (
    "In it: the fossil fleet's fuel, running cost and gas transport; its new and spare plant's fixed cost and the pay "
    "of the coal kept open; and the output of the plant Britain had, actual and extra running, at the market price "
    "with the carbon taken out, with the merit-order uplift and the gas-price feedback on it, less the net-zero part "
    "of generators' grid and balancing charges.",
    "Not in it: the kept nuclear, imports and pumped storage, the high-voltage grid, balancing, the costs the same on "
    "both roads, and VAT. It is the fossil fleet's power only, not the whole bill.",
    "Per megawatt hour generated, station load included. The run file holds it in the cash of its own year; here "
    "that cash is restated to 2024 prices by CPIH (ONS L522).",
)
# The unit cost is a model output, so its basis is "modelled" (ruling R23 (a): only the labelled estimate modules say
# "estimated"; tests/test_v11_w2_modelled.py). A reader still sees the weakest input: values() reads the run file's own
# label for the fleet's cost in that year (fleet[y].basis, "estimated" in every year of v4-s43) into a fourth note,
# never typed (the pattern of fleet.py's rb.s7 meta). The EESoP fields carry no basis label in the run file.
LABEL_NOTE = 'The run file labels the fleet\'s cost in {y} "{b}", the weakest of its inputs.'


def _yr(y: int) -> str:
    return f"{y} (provisional)" if y in PROVISIONAL else str(y)


def _m(label: str, units: str, y: int, run_field: str, status: str, notes, basis: str = "modelled") -> dict:
    return {"label": label, "basis": basis, "provisional": y in PROVISIONAL, "ticket": "v4-s44",
            "run_field": run_field, "units": units, "period": str(y), "price_base": PRICE_BASE_LABEL,
            "status": status, "notes": list(notes), "print": True}


def _eesop_label(y: int, vat: bool) -> str:
    what = ("VAT on the electricity side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it" if vat
            else "Electricity side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it, without VAT")
    when = "2026, 2025's level carried on, flat in real terms" if y > LAST_RUN_YEAR else _yr(y)
    return f"{what}, {when}"


def _eesop_field(y: int, vat: bool) -> str:
    f = f"on_the_road.years[{min(y, LAST_RUN_YEAR)}].nz10_on_the_road{'_vat' if vat else ''}_gbp_m_2024"
    return f + (" (2025's level carried on, flat in real terms)" if y > LAST_RUN_YEAR else "")


DECLARED: dict = {}
for _y in UNIT_YEARS:
    DECLARED[f"road.unit_cost.{_y}.real"] = _m(
        f"The road's cost of power per MWh its fossil fleet generates, {_yr(_y)}", "£/MWh, 2024 prices", _y,
        f"fleet[{_y}].gbp_per_mwh (cash of its own year) x CPIH 2024 / CPIH {_y}", "SOURCED", UNIT_NOTES)
for _y in EESOP_YEARS:
    for _vat, _fam in ((False, "road.eesop_level"), (True, "road.eesop_level_vat")):
        DECLARED[f"{_fam}.{_y}.real"] = _m(_eesop_label(_y, _vat), "£m, 2024 prices", _y, _eesop_field(_y, _vat),
                                           "INTERIM_APPROVED", _INTERIM)


def values(run: dict) -> dict:
    fleet, otr = run.get("fleet"), (run.get("on_the_road") or {}).get("years")
    if fleet is None or otr is None:      # None: figures.assert_complete refuses it in release mode
        return {k: None for k in DECLARED}
    if run["meta"].get("deflator") != RUN_DEFLATOR:
        raise ValueError(f"run deflator {run['meta'].get('deflator')!r}, expected {RUN_DEFLATOR!r}")
    for y in UNIT_YEARS:                  # the run file's own label for the year, read into the notes
        DECLARED[f"road.unit_cost.{y}.real"]["notes"] = [*UNIT_NOTES, LABEL_NOTE.format(y=y, b=fleet[str(y)]["basis"])]
    c = deflator_cpih.cpih()
    out = {f"road.unit_cost.{y}.real": fleet[str(y)]["gbp_per_mwh"] * c[PRICE_BASE_YEAR] / c[y] for y in UNIT_YEARS}
    for y in EESOP_YEARS:
        row = otr[str(min(y, LAST_RUN_YEAR))]
        out[f"road.eesop_level.{y}.real"] = row["nz10_on_the_road_gbp_m_2024"]
        out[f"road.eesop_level_vat.{y}.real"] = row["nz10_on_the_road_vat_gbp_m_2024"]
    return out
