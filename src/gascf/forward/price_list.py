"""The two price lists of the merit build, and EGC's levelised method as `plant.py` reproduces it (forward-spec.md
4.1, M2, M4; rulings C4, C17; spec.md §12.2 test 7).

A price list is what one setting hands both sides for a starting year: the fossil candidates in stage 2's `Kit`
form (new CCGT, new OCGT, new coal; ruling C17: "the plant code never reads a cost set itself") and the three merit
technologies (onshore wind, fixed offshore wind, large-scale solar) as `kit.KitPlant`s, every money figure in the
plant's source prices with its `money_factor` to 2024 prices by CPIH for the year. Two settings (4.1):

- `kit_desnz`: EGC 2025 Annex A throughout (No. 1's edition rule, P5): stage 2's `kit.forward_edition(year)` for the
  fossil plant, and Annex A's "Large Scale Solar PV", "Onshore Wind" and "Fixed Offshore Wind" columns, each year
  taking the nearest printed starting year (2030 to 2050 by fives; 2026 to 2029 take 2030), as stage 2 does.
- `central` (chapter 13's option 1, the CCC's learning): every parameter the CCC's `M12` prints is the CCC's: "Capex",
  "Fixed opex" and "Financial lifetime" for offshore wind, solar and unabated gas (read as combined-cycle plant, 4.1's
  [A]), the nearest printed `M12` year (2025 to 2050 by fives; 2026 and 2027 take 2025). Everything `M12` does not
  print is EGC 2025's: all of onshore wind, open-cycle plant, coal, and every other parameter (load factor, variable
  running cost, efficiency, phasing, insurance, "Connection and use of system charges").

How `M12` is read (4.1's [A], ruling C4, items 9 and 16):
- prices: "All costs are presented in real 2023 prices" (CCC method, pdf p. 63), by the GDP deflator tied to Annex M's
  reference scenario; a 2023 figure is put into DESNZ's real 2024 prices by Annex M's growth for 2024
  (`money.gdp_ratio(2024, 2023)`), and then restated with the rest of the plant by `money.desnz_real_to_cpih` (the
  same as `money.other_body_real_to_cpih(v, year, 2023)`: the growth factors multiply);
- "Capex" takes the place of EGC's pre-development, construction and infrastructure costs together (C4: "applied as
  the design has it"), spread by EGC's phasing: each of EGC's three lines for that column is scaled by the CCC's
  figure over EGC's medium total, so pre-development keeps EGC's share and EGC's pre-development phasing, and
  construction with infrastructure keep EGC's construction phasing. The reading of "spread by EGC's phasing" is
  this module's, stated for the checker;
- "Fixed opex" in "£/kW" is read as a yearly figure per kW and takes the place of EGC's "Fixed O&M" (£/MW/year) only;
  insurance and connection stay EGC's;
- "Financial lifetime" takes the place of EGC's "Operating lifetime".

Annex A's renewable columns are read here, not by No. 1's `official.read_desnz_plants` (it reads gas columns only:
"some renewable columns carry phasing that does not sum to 1"). The reading: a phasing row's "Year 6+" share is spread
evenly over the years from 6 to the column's medium period (onshore wind's pre-development, 8 years, puts 0.33 over
years 6 to 8; offshore wind's, 7 years, 0.3 over years 6 and 7); where the printed shares do not sum to 1 (onshore
wind's pre-development, 0.98, rounded: EGC's own calculator, Annex B, prints 0.1333 a year) they are taken in
proportion; a share printed for a year beyond the medium period is kept (solar's construction, period 1 year, shares
0.8 and 0.2), the phasing row governing. "N/A" infrastructure (offshore wind, note 5: connection "not included in the
capital costs") is nil. A load factor printed with its footnote mark ("48%11") is read as the per cent before the mark.

EGC's levelised method (`levelised_gbp_mwh`): `plant.annualised_fixed_gbp_kw_yr` at the rate given, over
`8.76 x load factor`, plus variable O&M; it equals DESNZ's pre-development and construction rows (`plant.
levelised_capital_gbp_mwh`) plus fixed O&M, insurance and connection over the year's output. Decommissioning is left
out, as `plant.py` leaves it (EGC prints "<1" £/MWh for all three). Test 7: Annex A's 2030 onshore wind and solar at
EGC's own 7.6% give EGC's printed totals (58 and 60 £/MWh) within 5% (3.2% and 3.4%). Ruling C33: the reproduction is
judged on the total, as spec.md §12.2 test 7 is; solar's construction row is 5.1% from EGC's printed row, which EGC's
own calculator (Annex B) puts down to rounded inputs, and is left.
"""
from __future__ import annotations

import dataclasses
import re
from dataclasses import dataclass
from functools import lru_cache

from gascf import workbook_cache
from gascf.forward import kit as K
from gascf.forward import money
from gascf.forward.sources import checked
from gascf.official import Plant
from gascf.plant import annualised_fixed_gbp_kw_yr, levelised_capital_gbp_mwh

SETTINGS = ("central", "kit_desnz")
MERIT_TECHS = ("onshore_wind", "fixed_offshore_wind", "solar")
EGC_COLUMNS = {"solar": "Large Scale Solar PV", "onshore_wind": "Onshore Wind",
               "fixed_offshore_wind": "Fixed Offshore Wind"}
EGC_SHEET = "Technical and Cost Assumptions"
M12_FILE = "data/raw/forward/ccc_7cb/The-Seventh-Carbon-Budget-methodology-accompanying-data-v2-2025.xlsx"
M12_SHEET = "M12"
M12_TECHS = {"ccgt": "Unabated gas", "fixed_offshore_wind": "Offshore wind", "solar": "Solar"}
M12_ROWS = {"capex": "Capex", "fixed_om": "Fixed opex", "life": "Financial lifetime"}
# "All costs are presented in real 2023 prices" (CCC methodology report, pdf p. 63): a property of the source
CCC_PRICE_YEAR = 2023
PARAMETERS = ("capex", "phasing", "fixed_om", "variable_om", "insurance", "connection_uos", "load_factor", "life",
              "efficiency")
FOSSIL = ("ccgt", "ocgt", "coal")
PARAMETER_WORDS = {"capex": "capital cost", "phasing": "spending profile over the build", "fixed_om": "fixed running "
                   "and maintenance cost", "variable_om": "variable running and maintenance cost", "insurance":
                   "insurance", "connection_uos": "connection and use-of-system charges", "load_factor": "load factor",
                   "life": "operating lifetime", "efficiency": "efficiency"}

QUANTITIES = {
    "merit.<tech>.lcoe_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                                  "label": "Levelised cost of a new plant starting that year, by DESNZ's method, at "
                                           "the return investors need with the merchant uplift"},
}


@lru_cache(maxsize=None)
def _egc_rows() -> list[tuple]:
    return workbook_cache.sheet_rows(checked(K.EGC2025_REL), EGC_SHEET)        # No. 1's pin (A-S11)


def _row(t: list[tuple], name: str, sub: str = "") -> int:
    cur = ""
    for i, r in enumerate(t):
        a = str(r[0]).strip() if r[0] else ""
        b = str(r[1]).strip() if r[1] else ""
        cur = a or cur
        if cur.startswith(name) and (not sub or b == sub):
            return i
    raise ValueError(f"EGC 2025 Annex A layout changed: {name!r}/{sub!r}")


def _num(v) -> float:
    if isinstance(v, (int, float)):
        return float(v)
    s = str(v).strip()
    if s.upper() == "N/A":
        return 0.0
    m = re.match(r"^([\d.]+)%", s)
    if m:
        return float(m.group(1)) / 100
    return float(s)


def _phasing(t: list[tuple], name: str, period_name: str, j: int) -> tuple[float, ...]:
    i = _row(t, name)
    shares = [_num(t[k][j]) for k in range(i, i + 6)]
    period = int(_num(t[_row(t, period_name, "Medium")][j]))
    first, rest = shares[:5], shares[5]
    years = first + ([rest / (period - 5)] * (period - 5) if period > 5 else ([rest] if rest else []))
    while years and not years[-1]:
        years.pop()
    s = sum(years)
    if not 0.97 <= s <= 1.03:
        raise ValueError(f"EGC 2025 {name} at column {j}: shares sum to {s}")
    return tuple(x / s for x in years)


@lru_cache(maxsize=None)
def egc2025_renewables() -> dict[tuple[str, int], Plant]:
    """Annex A's three merit columns, {(tech, starting year): Plant}, in EGC's real 2024 prices."""
    t = _egc_rows()
    out = {}
    tech = None
    for j in range(3, len(t[0])):
        tech = str(t[0][j]).strip() if t[0][j] else tech
        year = t[1][j]
        key = next((k for k, v in EGC_COLUMNS.items() if v == tech), None)
        if key is None or not isinstance(year, int):
            continue

        def val(name: str, sub: str = "") -> float:
            return _num(t[_row(t, name, sub)][j])

        def lmh(name: str) -> dict[str, float]:
            return {c: val(name, c.title()) for c in ("low", "medium", "high")}

        out[(key, year)] = Plant(
            name=f"EGC 2025 {tech}", commissioning=year, size_mw=val("Reference plant size"),
            net_load_factor=val("Average load factor"), efficiency_gcv=val("Average fuel efficiency"),
            life_years=int(val("Operating lifetime")), predev_gbp_kw=lmh("Pre-development Cost"),
            predev_phasing=_phasing(t, "Pre-development phasing", "Pre-development period", j),
            construction_gbp_kw=lmh("Construction Cost"),
            construction_phasing=_phasing(t, "Construction phasing", "Construction period", j),
            infrastructure_gbp_k=lmh("Infrastructure"), fixed_om_gbp_mw_yr=val("Fixed O&M"),
            variable_om_gbp_mwh=val("Variable O&M"), insurance_gbp_mw_yr=val("Insurance"),
            connection_uos_gbp_mw_yr=val("Connection and use of system charges"), hurdle=lmh("Hurdle Rate"))
    if {k for k, _ in out} != set(MERIT_TECHS):
        raise ValueError(f"EGC 2025 Annex A: merit columns {sorted(out)}")
    return out


@lru_cache(maxsize=None)
def m12() -> dict[tuple[str, str], dict[int, float]]:
    """`M12` as printed: {(parameter, tech): {printed year: value}} for the three technologies the CCC prints."""
    t = workbook_cache.sheet_rows(checked(M12_FILE), M12_SHEET)
    hdr = next(r for r in t if r[0] == "Assumption/ data name")
    years = {j: int(v) for j, v in enumerate(hdr) if isinstance(v, int)}
    out = {}
    for r in t:
        for par, label in M12_ROWS.items():
            for tech, name in M12_TECHS.items():
                if r[0] == label and r[1] == name:
                    out[(par, tech)] = {y: float(r[j]) for j, y in years.items()
                                        if isinstance(r[j], (int, float))}
    if len(out) != len(M12_ROWS) * len(M12_TECHS):
        raise ValueError(f"M12 layout changed: found {sorted(out)}")
    return out


def _m12(par: str, tech: str, year: int) -> float:
    printed = m12()[(par, tech)]
    return printed[K.nearest_start_year(year, list(printed))]


def _ccc_plant(p: Plant, tech: str, year: int) -> Plant:
    """An EGC 2025 column with `M12`'s capex, fixed opex and life put in (in DESNZ's real 2024 prices)."""
    to24 = money.gdp_ratio(2024, CCC_PRICE_YEAR)
    capex = _m12("capex", tech, year) * to24
    m = "medium"
    egc_total = p.predev_gbp_kw[m] + p.construction_gbp_kw[m] + p.infrastructure_gbp_k[m] / p.size_mw
    k = capex / egc_total
    one = lambda v: {"low": v, "medium": v, "high": v}  # noqa: E731
    return dataclasses.replace(
        p, name=f"{p.name} with CCC M12", predev_gbp_kw=one(p.predev_gbp_kw[m] * k),
        construction_gbp_kw=one(p.construction_gbp_kw[m] * k), infrastructure_gbp_k=one(p.infrastructure_gbp_k[m] * k),
        fixed_om_gbp_mw_yr=_m12("fixed_om", tech, year) * 1000 * to24, life_years=int(_m12("life", tech, year)))


@dataclass(frozen=True)
class PriceList:
    setting: str
    year: int
    kit: K.Kit                  # the fossil candidates, stage 2's form
    renewables: dict            # tech -> KitPlant
    words: dict                 # fwd.words.kit.<tech>.<parameter> -> words


def _egc_words(tech: str, par: str) -> str:
    if tech == "coal":
        return ("Parsons Brinckerhoff 2012's 'ASC with FGD' plant with Leigh Fisher 2016's NOx retrofit, as Report "
                "No. 1 prices new coal")
    name = {"ccgt": "Gas CCGT 93% Load Factor", "ocgt": "Gas OCGT 760MW 30% Load Factor"}.get(tech, EGC_COLUMNS.get(tech))
    return f"DESNZ, Electricity Generation Costs 2025, Annex A, column '{name}', its {PARAMETER_WORDS[par]}"


C4_WEAK_POINT = ("A weak point: the CCC does not print what its capital cost holds; its gas figure equals EGC "
                 "2023's construction cost alone and its offshore figure pre-development plus construction, so under "
                 "this setting the plant may be dearer than priced, by about 4% of capital cost for gas and offshore "
                 "wind and up to 13% for solar, where the connection sits.")


def _words(setting: str) -> dict[str, str]:
    w = {}
    for tech in MERIT_TECHS + FOSSIL:
        for par in PARAMETERS:
            ccc = setting == "central" and tech in M12_TECHS and par in M12_ROWS
            if ccc:
                row = M12_ROWS[par]
                s = (f"The Climate Change Committee, Seventh Carbon Budget, methodology accompanying data, sheet M12, "
                     f"'{row}', '{M12_TECHS[tech]}', in real 2023 prices by the GDP deflator")
                if par == "capex":
                    s += (", taking the place of EGC 2025's pre-development, construction and infrastructure costs "
                          "together, spread by EGC's phasing. " + C4_WEAK_POINT)
                elif par == "fixed_om":
                    s += ", read as a yearly figure per kW in place of EGC's fixed running and maintenance cost"
                w[f"fwd.words.kit.{tech}.{par}"] = s
            else:
                w[f"fwd.words.kit.{tech}.{par}"] = _egc_words(tech, par)
    w["fwd.words.kit.rate"] = ("Each plant is costed at the return investors need: CEPA's hurdle rate for its "
                               "technology, plus CEPA's merchant uplift of 1.5 percentage points for wind and solar, "
                               "which have no Contract for Difference here; gas takes none")
    return w


@lru_cache(maxsize=None)
def price_list(setting: str, year: int) -> PriceList:
    """The price list of `setting` for a starting `year` (2026 on)."""
    if setting not in SETTINGS:
        raise ValueError(f"no price list {setting!r}; one of {SETTINGS}")
    egc = egc2025_renewables()
    start = K.nearest_start_year(year, sorted({y for (_, y) in egc}))
    factor = money.desnz_real_to_cpih(1.0, year)
    fossil = K.forward_edition(year)
    ren = {}
    for tech in MERIT_TECHS:
        p = egc[(tech, start)]
        src = "desnz-egc2025-annexA"
        if setting == "central" and tech in M12_TECHS:
            p, src = _ccc_plant(p, tech, year), "ccc-7cb-m12+desnz-egc2025-annexA"
        ren[tech] = K.KitPlant(tech, p, "none", money.DESNZ_PRICE_YEAR, factor, src, "estimated")
    kit = fossil
    if setting == "central":
        g = fossil.plants["ccgt"]
        new = dataclasses.replace(g, plant=_ccc_plant(g.plant, "ccgt", year),
                                  source_id="ccc-7cb-m12+desnz-egc2025-annexA")
        plants = {**fossil.plants, "ccgt": new}
        kit = dataclasses.replace(fossil, name="ccc_m12+egc2025", plants=plants,
                                  edition=dataclasses.replace(fossil.edition, ccgt=new.plant))
    return PriceList(setting, year, kit, ren, _words(setting))


def levelised_rows_gbp_mwh(p: Plant, rate: float, load_factor: float | None = None) -> dict[str, float]:
    """DESNZ's rows, £/MWh in the plant's own prices: pre-development, construction (with infrastructure), fixed (fixed
    O&M, insurance, connection and use of system), variable O&M; at the given rate (a fraction)."""
    q = dataclasses.replace(p, hurdle={"low": rate, "medium": rate, "high": rate})
    lf = p.net_load_factor if load_factor is None else load_factor
    pre, con = levelised_capital_gbp_mwh(q, lf)
    fixed = (p.fixed_om_gbp_mw_yr + p.insurance_gbp_mw_yr + p.connection_uos_gbp_mw_yr) / 1000 / (8.76 * lf)
    return {"predevelopment": pre, "construction": con, "fixed": fixed, "variable": p.variable_om_gbp_mwh}


def levelised_gbp_mwh(p: Plant, rate: float, load_factor: float | None = None) -> float:
    """EGC's levelised cost with no fuel, as `plant.py` reproduces it: annualised fixed cost at `rate` over the year's
    output, plus variable O&M. £/MWh in the plant's own prices."""
    q = dataclasses.replace(p, hurdle={"low": rate, "medium": rate, "high": rate})
    lf = p.net_load_factor if load_factor is None else load_factor
    return annualised_fixed_gbp_kw_yr(q) / (8.76 * lf) + p.variable_om_gbp_mwh
