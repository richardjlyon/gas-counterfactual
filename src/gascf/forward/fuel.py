"""Fuel for the normal system's plant, yearly by case, in 2024 prices by CPIH (forward-spec.md P8, 8.1, 9.2; rulings
C6, C9, C16).

- Gas and coal: DESNZ's paths in the pinned conventions copy, `prices.desnz.<case>.natural_gas` (p/therm) and
  `.coal` ($/tonne), each real 2024 prices by the GDP deflator; the cases are the file's own (`reference` central,
  `low` and `high` bracket steps, `prices.desnz.rule_cases`); after 2050 "every year takes 2050's price"
  (`prices.desnz.rule_after_2050`). Restated by stage 1's money functions. Units turned by published factors read
  from saved files: therms to kWh and GJ to MWh by DUKES 2026 Annex A's "Standard conversion factors" (1 toe = 396.83
  therms = 41.868 GJ = 11,630 kWh); coal's tonnes by DUKES 2026 Annex A Table A.1.1, "Power stations [note 2]", the
  gross figure (the row and the gross basis No. 1's own `ncv_gcv_ratio` reads; item 7), its latest year (2025) held.
- Oil (C16): No. 1's 2025 price for the oil block (`fossil_like_for_like._oil_price`, QEP 3.2.1 "Major power
  producers: Oil", the year's mean of its months, cash of 2025) in 2024 prices by No. 1's CPIH, moved with DESNZ's
  crude oil path of the same case restated as gas is: price(y) = price(2025) x crude(y) / crude(2025).
- Gas transport (C6): `bills.transport_for` raises after 2025 (No. 1's CPIH ends in 2025). No. 1's own rule carried
  beside it: National Gas's 2026/27 final charges (`gastransport.read_transport()["2026/27"]`), treated as 2025
  money, held flat in real terms: in 2024 prices x No. 1's CPIH 2024 / 2025, the same in every year. The indicative
  2027/28 to 2030/31 charges are printed beside, not used (`transport_indicative`).
- Each existing station kind's efficiency: No. 1's DUKES 5.10.C figures held at 2025 (`fossil_like_for_like.
  _eta_dukes(kind, 2025)`: CCGT 2025's; coal, which DUKES prints as nil in 2025, the 2015-2023 fleet mean No. 1
  uses; other gas and oil No. 1's 0.30, `ETA_OTHER_GAS`, `ETA_OIL`).

Yearly prices; no gas-price feedback after 2025 (P8). No carbon in any: the carbon keys are refused by the
conventions reader before they are read.
"""
from __future__ import annotations

import re
from functools import lru_cache

import openpyxl

from gascf import fossil_fleet as ff
from gascf import fossil_like_for_like as LFL
from gascf.deflator_cpih import cpih as no1_cpih
from gascf.forward import conventions as C
from gascf.forward import money
from gascf.forward.sources import checked
from gascf.gastransport import GasTransport, read_transport

ANNEXES = "data/raw/forward/desnz_dukes2026/DUKES_2026_Annexes_A-J.txt"
CV_ROW, CV_TABLE, CV_SHEET = "Power stations [note 2]", "Table A.1.1", "A.1"
CV_YEAR = 2025                         # DUKES 2026's latest year, held
OIL_YEAR = 2025
TRANSPORT_YEAR = "2026/27"
BASE = 2024

QUANTITIES = {
    "fuel.gas_gbp_mwh": {"unit": "£/MWh (gross CV)", "basis": "estimated",
                         "label": "Wholesale gas price, DESNZ's path for the case, in 2024 prices"},
    "fuel.coal_gbp_mwh": {"unit": "£/MWh (gross CV)", "basis": "estimated",
                          "label": "Coal price, DESNZ's path for the case turned into pounds per megawatt hour of coal "
                                   "by the calorific value of power-station coal, in 2024 prices"},
    "fuel.oil_gbp_mwh": {"unit": "£/MWh (gross CV)", "basis": "estimated",
                         "label": "Oil price for the oil-fired stations: Report No. 1's 2025 price moved with DESNZ's "
                                  "crude oil path for the case, in 2024 prices"},
    "check.gas_transport_indicative": {"unit": "p/kWh/day, p/kWh", "basis": "measured",
                                       "label": "National Gas's indicative gas transport charges for later gas years, "
                                                "printed beside and not used; they rise"},
}


@lru_cache(maxsize=None)
def factors() -> dict[str, float]:
    t = checked(ANNEXES).read_text(encoding="utf-8")
    i = t.index("Standard conversion factors")
    block = t[i:i + 400]
    therms = float(re.search(r"([\d.]+) therms", block).group(1))
    gj = float(re.search(r"([\d.]+) GJ", block).group(1))
    kwh = float(re.search(r"([\d,]+) kWh", block).group(1).replace(",", ""))
    return {"kwh_per_therm": kwh / therms, "mwh_per_gj": kwh / 1000 / gj}


def cases() -> list[str]:
    return sorted(k.split(".")[2] for k in C.key_names("prices.desnz.") if k.endswith(".natural_gas"))


def _case(case: str) -> str:
    if case not in cases():
        raise ValueError(f"no DESNZ price case {case!r}; cases: {cases()}")
    return case


def _path(case: str, fuel: str, year: int) -> float:
    last = max(int(y) for y in C.get(f"prices.desnz.{_case(case)}.{fuel}"))
    return C.get(f"prices.desnz.{case}.{fuel}", min(year, last))


def gas_gbp_mwh(year: int, case: str) -> float:
    """£/MWh gross CV, 2024 prices by CPIH."""
    p_therm = _path(case, "natural_gas", year)
    return money.desnz_real_to_cpih(p_therm / 100 / (factors()["kwh_per_therm"] / 1000), year)


@lru_cache(maxsize=None)
def coal_cv_gj_t() -> float:
    wb = openpyxl.load_workbook(ff.CALORIFIC, read_only=True, data_only=True)
    rows = list(wb[CV_SHEET].iter_rows(values_only=True))
    t = next(i for i, r in enumerate(rows) if r[0] and str(r[0]).startswith(CV_TABLE))
    hdr = next(r for r in rows[t + 1:] if r[0] and str(r[1]).strip().isdigit())
    r = next(r for r in rows[t + 1:t + 40] if r[0] and str(r[0]).strip() == CV_ROW)
    j = next(k for k, h in enumerate(hdr) if h is not None and str(h).strip() == str(CV_YEAR))
    return float(r[j])


def coal_gbp_mwh(year: int, case: str) -> float:
    """£/MWh gross CV, 2024 prices by CPIH."""
    gbp_t = money.coal_usd_2024_to_gbp_cpih(_path(case, "coal", year), year)
    return gbp_t / (coal_cv_gj_t() * factors()["mwh_per_gj"])


@lru_cache(maxsize=None)
def oil_2025_gbp_mwh() -> float:
    """No. 1's 2025 oil price, the mean of its twelve months (each its quarter's QEP figure), in 2024 prices."""
    cash = sum(LFL._oil_price(OIL_YEAR, m) for m in range(1, 13)) / 12
    idx = no1_cpih()
    return cash * idx[BASE] / idx[OIL_YEAR]


def oil_gbp_mwh(year: int, case: str) -> float:
    """C16: price(2025) x crude(y) / crude(2025), crude restated to 2024 CPIH prices as gas is."""
    def crude(y: int) -> float:
        return money.desnz_real_to_cpih(_path(case, "crude_oil", y), y)
    return oil_2025_gbp_mwh() * crude(year) / crude(OIL_YEAR)


def fuel_gbp_mwh(kind: str, year: int, case: str) -> float:
    """The fuel price an existing or new plant kind burns: coal for coal; oil for oil; gas otherwise."""
    if kind == "coal":
        return coal_gbp_mwh(year, case)
    if kind == "oil":
        return oil_gbp_mwh(year, case)
    return gas_gbp_mwh(year, case)


@lru_cache(maxsize=None)
def transport() -> GasTransport:
    """C6: the 2026/27 charges as 2025 money, in 2024 prices, held flat."""
    t = read_transport()[TRANSPORT_YEAR]
    idx = no1_cpih()
    k = idx[BASE] / idx[2025]
    return GasTransport(f"{t.gas_year} held, 2024 prices", t.exit_capacity_p_kwh_day * k, t.commodity_p_kwh * k)


def transport_indicative() -> dict[str, dict[str, float]]:
    """National Gas's indicative later gas years, as printed (not used; C6)."""
    return {y: {"exit_capacity_p_kwh_day": t.exit_capacity_p_kwh_day, "commodity_p_kwh": t.commodity_p_kwh}
            for y, t in read_transport().items() if y != TRANSPORT_YEAR}


@lru_cache(maxsize=None)
def efficiencies() -> dict[str, float]:
    """Gross-CV efficiency of each existing kind, No. 1's figures held at 2025."""
    return {"coal": LFL._eta_dukes("coal", OIL_YEAR), "ccgt": LFL._eta_dukes("ccgt", OIL_YEAR),
            "other_gas": LFL.ETA_OTHER_GAS, "oil": LFL.ETA_OIL}
