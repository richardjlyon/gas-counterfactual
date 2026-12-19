"""The backup cost of the normal system's wind and solar (forward-spec.md B1 to B6, M6, M8; rulings C14, C23).

B1, B2: NEA 2012, *Nuclear Energy and Renewables: System Effects in Low-carbon Electricity Systems*, Table 4.6,
United Kingdom (printed p. 128), read from the saved text: of its four rows three are in, "Back-up costs (adequacy)",
"Balancing costs" and "Grid reinforcement and extension"; "Grid connection" is out (EGC 2025 Annex A note 5: capex
includes connection for onshore wind and solar; for offshore wind the link is paid through EGC's "Connection and use
of system charges", item 1). Its unit is NEA's own sentence: costs "are given in USD per unit of electricity produced
(USD/MWh)" (printed p. 148), each "normalised to the electricity produced by the specific technology" (printed p. 131).

B3: NEA prints no price year; 2011 is taken (the first year of its "USD 1.59/GBP ... the average market price in the
2011/2012 period", printed p. 124), and the conventions file's `exchange.rule` turns a dollar figure into 2024 pounds:
`money.usd_of_year_to_gbp_2024(v, 2011)`. The dollars are kept beside.

M6: the rows are read at the combined share of wind and solar in the volume: the 10% figure up to 10%, a straight
line to the 30% figure, nothing beyond 30% (a share above 30% stops: the build never reaches it).

B5 (i), a check printed beside: per kW of a technology, the gap `cc_mix x LF_tech / LF_mix - EFC_tech` (NEA's own
definition of what its back-up row buys, with the model's numbers), bought as new open-cycle plant at EGC 2025's
annualised fixed cost (stage 2's `Kit.fixed_gbp_kw_yr("ocgt")` of `kit.forward_edition(year)`, whatever the setting),
over the output `LF_tech x 8.76` MWh. `EFC_tech` is NESO's Electricity Capacity Report 2026 Data Workbook, Figure 24
("Interconnector, wind and solar fleet EFCs"): "Wind" for onshore and offshore alike, "Solar PV"; its 2030/31 column
from 2030 on (held after), its 2027/28 column before. The gap is taken as printed, in installed OCGT kW (no de-rating
of the OCGT), as the design's sentence has it.

B5 (ii) and B6: BEIS, *Electricity Generation Costs 2020*, Tables 7.1 to 7.3, columns B ("Wider System Impact (excl.
transmission network and other impacts)") and D ("Transmission Network Impacts"), read from the saved text as printed.
Option 3 puts B + D in NEA's rows' place: starting years 2030 to 2034 from Table 7.2, from 2035 Table 7.3, each range
at both ends (`low`: both low ends; `high`: both high ends). Price base: EGC 2020's own words are "the levelised costs
reported here are in 2018 prices" (printed p. 5) and "real 2018 prices"; it names no deflator, so ruling C23 applies:
DESNZ's own GDP deflator path, `money.other_body_real_to_cpih(v, year, 2018)`, an assumption, in the words.
"""
from __future__ import annotations

import re
from functools import lru_cache

import openpyxl

from gascf.forward import kit as K
from gascf.forward import money
from gascf.forward.sources import checked

NEA_TEXT = "data/raw/forward/oecd_nea/nea-2012-nuclear-energy-and-renewables-system-effects.txt"
BEIS_TEXT = "data/raw/forward/beis_egc2020/electricity-generation-cost-report-2020.txt"
ECR = "data/raw/desnz_cm/NESO_ECR_2026_Data_Workbook.xlsx"
NEA_PRICE_YEAR = 2011               # B3 [A]: NEA prints none
BEIS_PRICE_YEAR = 2018              # "the levelised costs reported here are in 2018 prices" (EGC 2020, printed p. 5)
SHARES = (0.10, 0.30)
ROWS_IN = ("backup", "balancing", "reinforcement")
NEA_LABELS = {"backup": "Back-up costs (adequacy)", "balancing": "Balancing costs", "connection": "Grid connection",
              "reinforcement": "Grid reinforcement and extension", "total": "Total grid-level system costs"}
NEA_COLUMNS = ("nuclear", "coal", "gas", "onshore_wind", "fixed_offshore_wind", "solar")
TECHS = ("onshore_wind", "fixed_offshore_wind", "solar")
# the first word of each row's label as printed (Table 7.1 breaks "Offshore" / "Wind" and "Large-Scale" / "Solar")
BEIS_LABELS = {"onshore_wind": "Onshore Wind", "solar": "Large-Scale", "fixed_offshore_wind": "Offshore"}
BEIS_TABLES = {2025: "Table 7.1:", 2030: "Table 7.2:", 2035: "Table 7.3:"}
ECR_SHEET, ECR_ROWS = "Figure 24", {"onshore_wind": "Wind", "fixed_offshore_wind": "Wind", "solar": "Solar PV"}

QUANTITIES = {
    "merit.<tech>.backup_gbp_mwh": {"unit": "£/MWh, 2024 prices", "basis": "estimated",
                                    "label": "NEA 2012's back-up, balancing and grid reinforcement costs for the "
                                             "United Kingdom at the share of wind and solar reached"},
    "firm.backup_nea.real": {"unit": "£m, 2024 prices", "basis": "estimated",
                             "label": "NEA's back-up row on the wind and solar output"},
    "check.backup.<tech>.<year>": {"unit": "£/MWh, 2024 prices", "basis": "modelled",
                                   "label": "Check: the back-up cost by NEA's own definition with the model's numbers "
                                            "(firm capacity short of the fleet's, bought as new open-cycle plant)"},
    "check.backup_beis.<tech>.<year>": {"unit": "£/MWh, 2018 prices as printed", "basis": "measured",
                                        "label": "Check: BEIS 2020's wider system impact (B) and transmission network "
                                                 "impact (D), as printed"},
}

WORDS = {
    "fwd.words.source.backup": (
        "The backup cost of wind and solar is the OECD Nuclear Energy Agency's 2012 figure for the United Kingdom "
        "(Table 4.6, printed p. 128): its back-up (adequacy), balancing, and grid reinforcement and extension rows; its "
        "grid connection row is left out, since DESNZ's capital costs already hold the connection for onshore wind and "
        "solar and its yearly charges hold the offshore link. Its limits: (1) the United Kingdom's balancing costs and "
        "capacity credits come from \"Redpoint, 2008\" and its grid data from \"ILEX, 2002\" (printed p. 145); (2) the "
        "figures are in US dollars with no printed price year, taken as 2011 prices; (3) only two shares, 10% and 30%, "
        "each for one technology alone, read here at the combined share of wind and solar; (4) the back-up row is for a "
        "system whose existing plant is not already enough; (5) the back-up capacity is costed as \"the "
        "country-specific least-cost generating mix of dispatchable technologies\", with French values as the common "
        "reference for its shares, a mix chosen on plant costs that carry \"a carbon price of USD 30/tonne\" "
        "(printed p. 124): no carbon price is in the investment cost, but the mix was chosen with one; (6) NEA "
        "annualises at \"a single discount rate of 7% real\" (printed p. 148), not the return investors need here; (7) "
        "NEA's own caution: \"Results are not easy to compare\" and \"the large uncertainties associated\" (printed "
        "p. 126); (8) no profile cost (the lower value of output when all the wind runs at once), so the firm cost errs "
        "low; (9) a generator's use-of-system charge pays in part for the transmission NEA's reinforcement row also "
        "counts, so that row may be partly counted twice."),
    "fwd.words.check.beis": (
        "Printed beside as a check: BEIS's 2020 wider system impact (column B, excluding transmission and other "
        "impacts) and transmission network impact (column D), Tables 7.1 to 7.3, in 2018 prices. Its limits: six "
        "high-decarbonisation scenarios consistent with net zero by 2050; presented relative to the wider system "
        "impacts of a nuclear plant; modelled with \"investors' expectations over fossil fuel, carbon and wholesale "
        "electricity prices\" and \"the financial incentives from policies such as Contracts for Difference (CfDs) and "
        "the Capacity Market\"."),
    "fwd.words.check.backup_own_sum": (
        "Printed beside as a check: the back-up cost by NEA's own definition with this model's numbers. Per kW of wind "
        "or solar, the firm capacity of the fossil fleet that would make the same output, less NESO's equivalent firm "
        "capacity for the technology (Electricity Capacity Report 2026, Figure 24, its 2030/31 column held after; one "
        "\"Wind\" figure for onshore and offshore), bought as new open-cycle gas plant at DESNZ's 2025 yearly fixed "
        "cost, over the technology's output. NESO's credits are those of the real, wind-heavy fleet."),
    "fwd.words.option.8.3": (
        "Chapter 8, option 3: BEIS's 2020 wider system impact (column B) plus its transmission network impact (column "
        "D) in place of NEA's rows, for plants starting 2030 to 2034 from Table 7.2 and from 2035 from Table 7.3, each "
        "range run at both ends; restated from BEIS's 2018 prices by DESNZ's own GDP deflator path, an assumption "
        "(EGC 2020 names no deflator); NEA's grid connection row stays out."),
}


@lru_cache(maxsize=None)
def _nea_text() -> str:
    return checked(NEA_TEXT).read_text(encoding="utf-8")


@lru_cache(maxsize=None)
def nea_rows_usd_mwh() -> dict[str, dict[str, tuple[float, float]]]:
    """Table 4.6, United Kingdom, as printed: {tech: {row: (10%, 30%)}}, USD/MWh."""
    t = _nea_text()
    if "given in USD per unit of electricity produced (USD/MWh)" not in t:
        raise ValueError("NEA 2012: the unit sentence is not in the saved text")
    m = re.search(r"Table 4\.6:\W*Grid-level system costs in selected OECD countries", t)
    if m is None:
        raise ValueError("NEA 2012: Table 4.6's caption is not in the saved text")
    lines = t[m.start():].splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.strip() == "United Kingdom")
    block = lines[i:i + 12]
    hdr = " ".join(block[1:4])
    if not re.search(r"Nuclear\s+Coal\s+Gas.*Solar", hdr) or "Onshore" not in hdr or "Offshore" not in hdr:
        raise ValueError("NEA 2012 Table 4.6, United Kingdom: column heads not as expected")
    if not any(ln.strip().startswith("Penetration level") and ln.count("10%") == 6 for ln in block):
        raise ValueError("NEA 2012 Table 4.6, United Kingdom: penetration levels not as expected")
    out = {c: {} for c in NEA_COLUMNS}
    for key, label in NEA_LABELS.items():
        ln = next(ln for ln in block if ln.strip().startswith(label))
        nums = [float(x) for x in re.findall(r"\d+\.\d+", ln[len(label) + ln.index(label):])]
        if len(nums) != 12:
            raise ValueError(f"NEA 2012 Table 4.6, United Kingdom, {label!r}: {len(nums)} figures")
        for k, c in enumerate(NEA_COLUMNS):
            out[c][key] = (nums[2 * k], nums[2 * k + 1])
    for c in NEA_COLUMNS:
        for j in (0, 1):
            parts = sum(out[c][r][j] for r in ("backup", "balancing", "connection", "reinforcement"))
            if abs(parts - out[c]["total"][j]) > 0.02:
                raise ValueError(f"NEA 2012 Table 4.6, United Kingdom, {c}: rows do not add to the total")
    return {c: out[c] for c in TECHS}


@lru_cache(maxsize=None)
def nea_rows_gbp_mwh() -> dict[str, dict[str, tuple[float, float]]]:
    """The same in 2024 pounds (B3)."""
    return {c: {r: tuple(money.usd_of_year_to_gbp_2024(v, NEA_PRICE_YEAR) for v in vals) for r, vals in rows.items()}
            for c, rows in nea_rows_usd_mwh().items()}


def nea_cost_gbp_mwh(tech: str, share: float) -> dict[str, float]:
    """NEA's three rows (and their total) for `tech` at the combined share of wind and solar (M6), £/MWh 2024."""
    if share > SHARES[1] + 1e-12:         # ruling C34: kept as a stop, never capped
        raise ValueError(f"share {share:.4f} above 30%: no figure beyond NEA's 30% (M6)")
    w = 0.0 if share <= SHARES[0] else (share - SHARES[0]) / (SHARES[1] - SHARES[0])
    rows = nea_rows_gbp_mwh()[tech]
    out = {r: rows[r][0] + w * (rows[r][1] - rows[r][0]) for r in ROWS_IN}
    out["total"] = sum(out[r] for r in ROWS_IN)
    return out


def nea_line(tech: str) -> tuple[float, float]:
    """(total at 10%, total at 30%), £/MWh 2024: the two ends of M6's straight line."""
    rows = nea_rows_gbp_mwh()[tech]
    return tuple(sum(rows[r][j] for r in ROWS_IN) for j in (0, 1))


@lru_cache(maxsize=None)
def _ecr() -> dict:
    wb = openpyxl.load_workbook(checked(ECR), read_only=True, data_only=True)
    rows = list(wb[ECR_SHEET].iter_rows(values_only=True))
    wb.close()
    hdr = next(r for r in rows if "Technology Class" in r)
    j = {str(v): k for k, v in enumerate(hdr) if v}
    out = {}
    for r in rows:
        for name in set(ECR_ROWS.values()):
            if name in r:
                out[name] = {"2027/28": float(r[j["2027/28"]]), "2030/31": float(r[j["2030/31"]])}
    return out


def efc(tech: str, year: int) -> float:
    """NESO's equivalent firm capacity for the technology's fleet (Figure 24): 2030/31 from 2030, 2027/28 before."""
    return _ecr()[ECR_ROWS[tech]]["2030/31" if year >= 2030 else "2027/28"]


def ocgt_fixed_gbp_kw_yr(year: int) -> float:
    """EGC 2025's annualised fixed cost of a new OCGT, 2024 prices (stage 2's kit)."""
    return K.forward_edition(year).fixed_gbp_kw_yr("ocgt")


def check_own_sum_gbp_mwh(tech: str, year: int, *, cc_mix: float, lf_mix: float, lf_tech: float) -> float:
    """B5 (i), £/MWh 2024: (cc_mix x LF_tech / LF_mix - EFC_tech) x OCGT fixed cost / (LF_tech x 8.76)."""
    gap = cc_mix * lf_tech / lf_mix - efc(tech, year)
    return gap * ocgt_fixed_gbp_kw_yr(year) / (lf_tech * 8.76)


def _rng(s: str) -> tuple[int, int]:
    m = re.fullmatch(r"(-?\d+) to (-?\d+)", s.strip())
    if m:
        return int(m.group(1)), int(m.group(2))
    return int(s), int(s)


_BEIS_ROW = re.compile(r"(\d+)\s+(-?\d+ to -?\d+)\s+(-?\d+ to -?\d+)\s+(-?\d+(?: to -?\d+)?)\s+(-?\d+ to -?\d+)\s*$")


@lru_cache(maxsize=None)
def beis_tables() -> dict[int, dict[str, dict]]:
    """Tables 7.1 to 7.3 as printed: {commissioning year: {tech: {A, B, C, D, total}}}, ranges as (low, high)."""
    t = checked(BEIS_TEXT).read_text(encoding="utf-8")
    out = {}
    for year, head in BEIS_TABLES.items():
        start = t.index(head)
        if f"commissioning in {year}" not in t[start:start + 200]:
            raise ValueError(f"EGC 2020 {head}: not the {year} table")
        nxt = [t.index(h, start + 1) for h in BEIS_TABLES.values() if t.find(h, start + 1) > 0]
        lines = t[start:min(nxt) if nxt else start + 6000].splitlines()
        rows = {}
        for tech, label in BEIS_LABELS.items():
            i = next(k for k, ln in enumerate(lines) if ln.strip().startswith(label))
            m = next(_BEIS_ROW.search(ln) for ln in lines[i:i + 4] if _BEIS_ROW.search(ln))
            rows[tech] = {"A": int(m.group(1)), "B": _rng(m.group(2)), "C": _rng(m.group(3)), "D": _rng(m.group(4)),
                          "total": _rng(m.group(5))}
        out[year] = rows
    return out


def beis_cost_gbp_mwh(tech: str, start_year: int, end: str) -> float:
    """Option 3 (B6): BEIS's B + D at one end of the ranges, for a plant starting `start_year`, 2024 prices (C23)."""
    if start_year < 2030:
        raise ValueError(f"option 3: no plant starts before 2030 (M5); asked for {start_year}")
    j = {"low": 0, "high": 1}[end]
    r = beis_tables()[2030 if start_year < 2035 else 2035][tech]
    return money.other_body_real_to_cpih(r["B"][j] + r["D"][j], start_year, BEIS_PRICE_YEAR)
