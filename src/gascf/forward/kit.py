"""The kit list: each candidate plant's parameters for a year, in one form (forward-spec.md P4, P5, 1.3; rulings C9,
C17).

Ruling C17: the plant code never reads a cost set itself; it is handed one `Kit` giving each candidate's parameters
(new CCGT, new OCGT, new coal with pollution filters) for a year, with every money figure already in 2024 prices by
CPIH. This module builds two:

- `forward_edition(year)` (`kit_desnz`, P5): EGC 2025 Annex A from 2026, the columns No. 1 reads ("Gas CCGT 93% Load
  Factor", "Gas OCGT 760MW 30% Load Factor", by `official.read_desnz_plants`), each year taking the nearest printed
  starting year (2030 to 2050 by fives; 2026 to 2029 take 2030, "2030 is the nearest printed", No. 1's edition()).
  Parameters only, never EGC's levelised costs. New coal as No. 1's edition() builds it for EGC 2025's years: PB 2012
  "ASC with FGD" plus Leigh Fisher 2016's NOx retrofit, at the CCGT's medium hurdle (`coal_h =
  ccgt.hurdle["medium"]`, the branch of edition() for EGC 2025). Money: EGC 2025 is real 2024 prices by the GDP
  deflator, so each value is `money.desnz_real_to_cpih(value, year)` (9.2); PB 2012 and Leigh Fisher 2016 are
  restated as No. 1 restates them, by its CPIH from their price base (`fossil_fleet.restate`), here to 2024.
- `join_kit_2025()` (J1): No. 1's own `fossil_fleet.edition(2025)` (EGC 2023), every value as No. 1 states it in cash
  of 2025, times No. 1's CPIH 2024 / 2025 (1.2), i.e. its CPIH from each price base to 2024.

Stage 3 builds `central` (the CCC's M12) in the same form.

Efficiency basis: gross (C9: EGC 2025's gas efficiencies are CEPA/GHD's net figures times 0.90, and No. 1 reads them
as gross; PB 2012's LHV figures go through No. 1's `to_gross`). Each plant carries its basis; a kit with any plant
on another basis is refused (`Kit.__post_init__`).

Where No. 1's functions cannot run after 2025 (`edition`, `fixed_gbp_kw_yr`, `vom_gbp_mwh`, `keep_open_gbp_kw_yr`,
`abatement_gbp_kw_yr`: each restates to year y by No. 1's CPIH, which ends in 2025), the same sums are made here on
No. 1's own pieces (`plant.annualised_fixed_gbp_kw_yr`, `fossil_fleet.plant_from_table`, `fgd_retrofit`,
`scr_retrofit`), only the money step differing.
"""
from __future__ import annotations

import dataclasses
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from gascf import fossil_fleet as ff
from gascf.deflator_cpih import cpih as no1_cpih
from gascf.forward import money
from gascf.official import Plant, read_desnz_plants
from gascf.plant import annualised_fixed_gbp_kw_yr

ROOT = Path(__file__).resolve().parents[3]
EGC2025_REL = "data/raw/desnz_egc/s18d-EGC2025_AnnexA_current.xlsx"     # pinned by No. 1's register (A-S11)
EGC2025 = ROOT / EGC2025_REL
CCGT_COL, OCGT_COL = "Gas CCGT 93% Load Factor", "Gas OCGT 760MW 30% Load Factor"
TECHS = ("ccgt", "ocgt", "coal")
GROSS = "gross_cv"
BASE_YEAR = 2024


@dataclass(frozen=True)
class KitPlant:
    tech: str
    plant: Plant
    eff_basis: str              # 'gross_cv' only (C9)
    price_base: int
    money_factor: float         # the plant's money (price_base) to 2024 prices by CPIH, for this year
    source_id: str
    basis: str                  # measured / estimated, as No. 1 labels the set


@dataclass(frozen=True)
class Kit:
    year: int
    start_year: int             # the printed starting year read (EGC 2025), or the edition's year (join)
    name: str
    plants: dict                # tech -> KitPlant
    coal_nox: KitPlant
    edition: ff.Edition = field(repr=False)     # No. 1's Edition form, for its filter functions

    def __post_init__(self):
        bad = {t: p.eff_basis for t, p in {**self.plants, "coal_nox": self.coal_nox}.items()
               if p.eff_basis != GROSS and t != "coal_nox"}
        if bad:
            raise ValueError(f"kit {self.name} {self.year}: mixed efficiency basis {bad}; every plant must be "
                             f"{GROSS} (P5, C9)")
        if set(self.plants) != set(TECHS):
            raise ValueError(f"kit {self.name}: plants {sorted(self.plants)}, want {TECHS}")

    def _p(self, tech: str) -> KitPlant:
        return self.plants[tech]

    def eta(self, tech: str) -> float:
        return self._p(tech).plant.efficiency_gcv

    def fixed_gbp_kw_yr(self, tech: str) -> float:
        """Capital at the plant's hurdle over its life plus fixed O&M, insurance, connection (No. 1's
        `fixed_gbp_kw_yr`); coal with its NOx retrofit. 2024 prices."""
        k = self._p(tech)
        v = annualised_fixed_gbp_kw_yr(k.plant) * k.money_factor
        if tech == "coal":
            v += annualised_fixed_gbp_kw_yr(self.coal_nox.plant) * self.coal_nox.money_factor
        return v

    def vom_gbp_mwh(self, tech: str) -> float:
        k = self._p(tech)
        v = k.plant.variable_om_gbp_mwh * k.money_factor
        if tech == "coal":
            v += self.coal_nox.plant.variable_om_gbp_mwh * self.coal_nox.money_factor
        return v

    def keep_open_gbp_kw_yr(self, tech: str) -> float:
        """No. 1's `keep_open_gbp_kw_yr`: fixed O&M, insurance and connection/use of system, no capital; coal without
        its NOx retrofit. 2024 prices."""
        k = self._p(tech)
        p = k.plant
        return (p.fixed_om_gbp_mw_yr + p.insurance_gbp_mw_yr + p.connection_uos_gbp_mw_yr) / 1000 * k.money_factor

    def capital_gbp_kw(self, tech: str) -> float:
        """Overnight capital: pre-development + construction + infrastructure / size, medium; coal with its NOx
        retrofit. 2024 prices (for the year's spending on new plant, stage 4)."""
        def cap(k: KitPlant) -> float:
            p = k.plant
            return (p.predev_gbp_kw["medium"] + p.construction_gbp_kw["medium"]
                    + p.infrastructure_gbp_k["medium"] / p.size_mw) * k.money_factor
        v = cap(self._p(tech))
        return v + cap(self.coal_nox) if tech == "coal" else v

    def life_years(self, tech: str) -> int:
        return self._p(tech).plant.life_years

    def filters(self, need: str | None) -> tuple[float, float]:
        """(£/kW/yr fixed, £/MWh running) of the pollution filters a kept coal station must fit, No. 1's
        `abatement_gbp_kw_yr` with the money to 2024 prices by No. 1's CPIH from each filter's price base."""
        if need is None:
            return 0.0, 0.0
        if need not in ff.ABATEMENT:
            raise ValueError(f"unknown filters {need!r}; one of {ff.ABATEMENT}")
        fixed = vom = 0.0
        if "FGD" in need:
            p, base, _ = ff.fgd_retrofit(self.edition)
            fixed += annualised_fixed_gbp_kw_yr(p) * _no1_to_2024(base)
        if "SCR" in need:
            p, base, _ = ff.scr_retrofit(self.edition)
            fixed += annualised_fixed_gbp_kw_yr(p) * _no1_to_2024(base)
            vom += p.variable_om_gbp_mwh * _no1_to_2024(base)
        return fixed, vom


def _no1_to_2024(price_base: int) -> float:
    """No. 1's CPIH restatement (`fossil_fleet.restate`) from a price base to 2024."""
    idx = no1_cpih()
    return idx[BASE_YEAR] / idx[price_base]


def nearest_start_year(year: int, printed: list[int]) -> int:
    """The nearest printed starting year (a tie, which five-year steps from 2030 never give, takes the earlier)."""
    return min(sorted(printed), key=lambda s: abs(s - year))


@lru_cache(maxsize=None)
def _egc2025() -> dict:
    from gascf.forward.sources import checked
    return read_desnz_plants(checked(EGC2025_REL))


def _kit_from(year: int, start: int, name: str, ccgt: Plant, ocgt: Plant, gas_factor: float, gas_base: int,
              gas_src: str, coal: Plant, nox: Plant, coal_base: int, nox_base: int, coal_basis: str) -> Kit:
    plants = {
        "ccgt": KitPlant("ccgt", ccgt, GROSS, gas_base, gas_factor, gas_src, "measured"),
        "ocgt": KitPlant("ocgt", ocgt, GROSS, gas_base, gas_factor, gas_src, "measured"),
        # PB 2012's LHV efficiency is turned to gross by No. 1's plant_from_table (to_gross); its basis is then gross
        "coal": KitPlant("coal", coal, GROSS, coal_base, _no1_to_2024(coal_base), "pb2012-coal", coal_basis),
    }
    nox_k = KitPlant("coal_nox", nox, GROSS, nox_base, _no1_to_2024(nox_base), "lf2016-coal-nox", coal_basis)
    ed = ff.Edition(year, ccgt, ocgt, coal, nox, {"ccgt": gas_base, "ocgt": gas_base, "coal": coal_base,
                                                  "coal_nox": nox_base},
                    {"ccgt": gas_src, "ocgt": gas_src, "coal": "pb2012-coal", "coal_nox": "lf2016-coal-nox"},
                    {"ccgt": "measured", "ocgt": "measured", "coal": coal_basis}, "medium")
    return Kit(year, start, name, plants, nox_k, ed)


@lru_cache(maxsize=None)
def forward_edition(year: int) -> Kit:
    """EGC 2025 Annex A for a year from 2026 (P5), in 2024 prices by CPIH."""
    if year < 2026:
        raise ValueError(f"forward_edition: {year} is No. 1's (fossil_fleet.edition); the forward rule starts in 2026")
    p = _egc2025()
    printed = sorted({y for (n, y) in p if n == CCGT_COL})
    start = nearest_start_year(year, printed)
    ccgt, ocgt = p[(CCGT_COL, start)], p[(OCGT_COL, start)]
    coal_h = ccgt.hurdle["medium"]
    coal = ff.plant_from_table("pb2012_coal", coal_h, 2012)
    nox = ff.plant_from_table("lf2016_coal_nox", coal_h, 2014)
    base = ff.cost_editions()["tables"]
    return _kit_from(year, start, "egc2025", ccgt, ocgt, money.desnz_real_to_cpih(1.0, year), money.DESNZ_PRICE_YEAR,
                     "desnz-egc2025-annexA", coal, nox, base["pb2012_coal"]["price_base"],
                     base["lf2016_coal_nox"]["price_base"], "estimated")


@lru_cache(maxsize=None)
def join_kit_2025() -> Kit:
    """J1's kit: No. 1's `fossil_fleet.edition(2025)` (EGC 2023), in 2024 prices by No. 1's CPIH."""
    ed = ff.edition(2025)
    pb = ed.price_base
    if pb["ccgt"] != pb["ocgt"] or ed.source_id["ccgt"] != ed.source_id["ocgt"]:
        raise ValueError("edition(2025): CCGT and OCGT from different sets")
    k = _kit_from(2025, 2025, "egc2023_join", ed.ccgt, ed.ocgt, _no1_to_2024(pb["ccgt"]), pb["ccgt"],
                  ed.source_id["ccgt"], ed.coal, ed.coal_nox, pb["coal"], pb["coal_nox"], ed.basis["coal"])
    return dataclasses.replace(k, edition=ed)
