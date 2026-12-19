"""Networks and the rest: the high-voltage grid, local wires, balancing, metering and suppliers' own costs
(forward-spec.md §6, G1 to G3; rulings C11, C28, C29).

Each is a yearly charge, £m in 2024 prices by CPIH. The 2025 bases are v4-s43's own 2025 lines, read from the
released run file (`run_s43`, ruling C13) as cash of 2025 and restated by No. 1's CPIH (`money.s43_cash_2025_to_2024`,
design 1.2):

- **High-voltage grid (G1):** `GO5_2025 x peak(y) / peak(2025)`, GO5 the run file's `bills["2025"].gasonly` line.
- **Local wires (G1):** `S1.duos_2025 x peak(y) / peak(2025)`, the run file's `bills["2025"].same_in_both` line.
  Both peaks by ruling C28: the highest hour of the case's own curve on the average weather year (2012), before
  nuclear, pumped storage or the merit block come off it; `peak(2025)` is the CCC's 2025 curve, weather 2012, scaled to
  v4-s43's 2025 volume, so the ratio is 1 at the join.
- **Balancing (G2):** No. 1's GO4 in its own two parts (`spec.md` §7.2): the energy part moves with the gas price, the
  services part with CPIH (so flat in 2024 prices); both x `V(y) / V_2025`. The two parts are not typed: they are the
  engine's own reader, `balancing.go4`, for 2025 at the release's central settings (option "ibc", the NESO workbook's
  FY2018/19 share, the generators' share removed, 2025's gas-price feedback as the run file records it), and the
  reader is checked to give the released GO4 line exactly. After 2025 there is no gas-price feedback (P8), so the
  energy part is carried from its 2025 value at the actual gas price: `energy_2025 x gas(y) / gas(2025)`, gas(2025)
  No. 1's 2025 NBP mean (the reader's `gas_annual`), gas(y) stage 2's DESNZ path, both in 2024 prices. The
  generators' share of balancing is held at 2025's (nil since April 2023).
- **Metering (G3):** nil: the normal system has no smart-meter allowance, and legacy metering is inside suppliers'
  own costs.
- **Suppliers' own costs (G3):** v4-s43's 2025 `S1.supplier` per household, flat in real terms, x
  `households.to_come.gb` (conventions). The cap does not separate guarantees of origin or fuel mix disclosure inside
  its operating-cost allowance (C11), so nothing is left out.

ENSF 2022's Table 2 is printed beside, as words and a check (`ensf_table_2`, read from the saved text).
"""
from __future__ import annotations

import re
from functools import lru_cache

from gascf.forward import conventions as C
from gascf.forward import money, run_s43
from gascf.forward.sources import checked

ENSF = "data/raw/forward/desnz_ensf/ensf-2022-appendix-1-networks-modelling.txt"
YEAR = 2025
CENTRAL_WEATHER = 2012

QUANTITIES = {
    "cost.grid.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                       "label": "The high-voltage grid with power stations' share of the whole charge taken off: "
                                "Report No. 1's 2025 charge as first published, grown with peak demand"},
    "cost.grid.onshore_share.real": {
        "unit": "£m, 2024 prices", "basis": "modelled",
        "label": "The high-voltage grid on the onshore-only share: Report No. 1's 2025 charge with power stations' "
                 "share of the onshore network's charge taken off (their charges less offshore wind farms' own local "
                 "charges, over the whole charge less the offshore networks' part) in place of their share of the "
                 "whole charge, grown with peak demand"},
    "cost.local.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                        "label": "Local wires: Report No. 1's 2025 charge grown with peak demand"},
    "cost.balancing.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                            "label": "Balancing: Report No. 1's 2025 charge, its energy part moving with the gas price, "
                                     "its services part flat in real terms, both grown with the volume"},
    "cost.metering.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                           "label": "Metering above what is inside suppliers' own costs: nil"},
    "cost.supplier.real": {"unit": "£m, 2024 prices", "basis": "modelled",
                           "label": "Suppliers' own costs: Report No. 1's 2025 cost per household, flat in real terms, "
                                    "times the households of Great Britain"},
    "peak_gw": {"unit": "GW", "basis": "modelled",
                "label": "Peak customer demand: the year's highest hour on the average weather year, before nuclear, "
                         "pumped storage or wind and solar come off it"},
}

WORDS = {
    "fwd.words.networks.local": (
        "Local wires grow in step with peak demand: Report No. 1's 2025 charge, revenue as billed, times the year's "
        "peak customer demand over 2025's. The 2025 charge includes the spending on net zero in Ofgem's current price "
        "control for local wires, so the normal system's local wires are, if anything, dearer here than they should "
        "be. An estimate."),
    "fwd.words.networks.balancing": (
        "Balancing is Report No. 1's 2025 charge in its two parts: the part spent buying and selling energy moves "
        "with the gas price, the services part stays flat in real terms, and both grow with the volume of "
        "electricity. No published source sizes balancing against demand alone, so growing it with the volume is "
        "this model's own rule: an estimate."),
    "fwd.words.networks.metering": (
        "Metering is nil above suppliers' own costs: the normal system has no smart-meter allowance, and the older "
        "meters are paid for inside the suppliers' operating costs."),
    "fwd.words.networks.supplier": (
        "Suppliers' own costs are Report No. 1's 2025 cost per household, flat in real terms, times the number of "
        "households in Great Britain. Ofgem's price cap does not separate guarantees of origin or fuel mix disclosure "
        "inside its operating-cost allowance, so nothing is taken out for them. An estimate."),
}


@lru_cache(maxsize=None)
def _line(group: str, lid: str) -> dict:
    b = run_s43._run()["bills"][str(YEAR)][group]
    rows = [x for x in b if x["id"] == lid]
    if len(rows) != 1:
        raise run_s43.RunFileError(f"run file bills[2025].{group}: {len(rows)} rows for {lid}")
    return rows[0]


@lru_cache(maxsize=None)
def _balancing_parts() -> dict:
    """The engine's own GO4 reader for 2025 at the release's central settings, checked against the released line."""
    from gascf import balancing
    u = run_s43.fleet_row(YEAR)["gas_feedback"]["price_rise_frac"]
    r = balancing.go4(YEAR, balancing.energy_share_2018(), "ibc", range(YEAR, YEAR + 1), gen_share="removed",
                      gas_uplift={YEAR: u})[YEAR]
    want = _line("gasonly", "GO4")["national_gbp_m_nominal"]
    if abs(r["gbp_m"] - want) > 1e-9 * abs(want):
        raise ValueError(f"balancing.go4 gives {r['gbp_m']} for 2025, the released GO4 is {want}")
    return {"energy": r["energy_gbp_m_actual_gas"], "services": r["services_gbp_m"], "uplift": r["gas_uplift_frac"],
            "gas": balancing.gas_annual()[YEAR]}


@lru_cache(maxsize=None)
def base_2025() -> dict:
    """v4-s43's 2025 bases in 2024 prices (the balancing energy part at the actual gas price, its feedback apart)."""
    r = money.s43_cash_2025_to_2024
    bp = _balancing_parts()
    return {"grid_gbp_m": r(_line("gasonly", "GO5")["national_gbp_m_nominal"]),
            "local_gbp_m": r(_line("same_in_both", "S1.duos")["national_gbp_m_nominal"]),
            "supplier_gbp_per_household": r(_line("same_in_both", "S1.supplier")["per_household_nominal"]),
            "balancing_energy_gbp_m": r(bp["energy"]), "balancing_services_gbp_m": r(bp["services"]),
            "balancing_gas_gbp_mwh": r(bp["gas"]), "balancing_gas_uplift": bp["uplift"],
            "volume_twh": run_s43.volume_2025_twh()}


@lru_cache(maxsize=None)
def peak_2025_gw() -> float:
    """C28: the CCC's 2025 curve, weather 2012, scaled to v4-s43's 2025 volume, its highest hour."""
    from gascf.forward import shape
    return max(shape.scaled_curve_gw(CENTRAL_WEATHER, YEAR, run_s43.volume_2025_twh()))


def _lines(*, peak_gw: float, volume_twh: float, gas_gbp_mwh: float, households: float, uplift: float) -> dict:
    b = base_2025()
    pr, vr = peak_gw / peak_2025_gw(), volume_twh / b["volume_twh"]
    e = b["balancing_energy_gbp_m"] * gas_gbp_mwh / b["balancing_gas_gbp_mwh"] * (1 + uplift) * vr
    s = b["balancing_services_gbp_m"] * vr
    return {"grid_gbp_m": b["grid_gbp_m"] * pr, "local_gbp_m": b["local_gbp_m"] * pr,
            "balancing_energy_gbp_m": e, "balancing_services_gbp_m": s, "balancing_gbp_m": e + s,
            "metering_gbp_m": 0.0, "supplier_gbp_m": b["supplier_gbp_per_household"] * households / 1e6}


def year_lines(year: int, *, peak_gw: float, volume_twh: float, gas_gbp_mwh: float) -> dict:
    """The year's five lines, £m in 2024 prices. `peak_gw` by C28; `gas_gbp_mwh` stage 2's path (2024 prices)."""
    if year <= YEAR:
        raise ValueError(f"{year}: the forward lines start in 2026 (2025 is v4-s43's; see join_2025)")
    hh = C.get("households.to_come.gb", year) * 1e3
    return _lines(peak_gw=peak_gw, volume_twh=volume_twh, gas_gbp_mwh=gas_gbp_mwh, households=hh, uplift=0.0)


def join_2025() -> dict:
    """The five lines at 2025's own inputs (peak, volume, gas price and its feedback, households): each is v4-s43's."""
    b = base_2025()
    hh = run_s43.year_row(YEAR)["households"]
    return _lines(peak_gw=peak_2025_gw(), volume_twh=b["volume_twh"], gas_gbp_mwh=b["balancing_gas_gbp_mwh"],
                  households=hh, uplift=b["balancing_gas_uplift"])


@lru_cache(maxsize=None)
def base_2025_grid_onshore_share() -> float:
    """aios-harness#310: the 2025 grid base with power stations' share taken off onshore only, £m in 2024 prices:
    v4-s43's GO5 2025 (the whole charge's share off) x (1 - onshore only) / (1 - whole), calendar 2025's shares
    (`stations_share.shares_2025`). The old base is unchanged."""
    from gascf.forward import stations_share
    s = stations_share.shares_2025()
    return base_2025()["grid_gbp_m"] * (1 - s["onshore_only"]) / (1 - s["whole"])


def grid_onshore_share(year: int, *, peak_gw: float) -> float:
    """The year's high-voltage grid on the onshore-only share, £m in 2024 prices: grown with the peak as G1 grows the
    old line (`year_lines`), from the onshore-only base."""
    if year <= YEAR:
        raise ValueError(f"{year}: the forward lines start in 2026")
    return base_2025_grid_onshore_share() * peak_gw / peak_2025_gw()


@lru_cache(maxsize=None)
def ensf_table_2() -> dict:
    """ENSF 2022 Appendix 1, Table 2 (pdf p. 20), £bn present value 2021-2050, 2020 prices, as printed: the baseline
    demand's network costs and each net zero scenario's, for the two low-voltage capacity cases; and the summary's
    increase, "£40-110bn" (pdf p. 5)."""
    t = checked(ENSF).read_text(encoding="utf-8")
    i = t.index("Table 2: Cumulative network costs of achieving net zero in the power sector")
    blk = t[i:i + 4000]

    def rows(chunk: str) -> dict:
        out = {}
        for name, key in (("Transmission network costs", "transmission"), ("Distribution network costs",
                                                                              "distribution"),
                          ("Total network costs", "total")):
            m = re.search(re.escape(name) + r"\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)\s+(\d+)", chunk)
            out[key] = tuple(int(x) for x in m.groups())
        return out

    j = blk.index("Net Zero Higher demand")
    lo, hi = rows(blk[:j]), rows(blk[j:])
    if {k: v[:2] for k, v in lo.items()} != {k: v[:2] for k, v in hi.items()}:
        raise ValueError("ENSF Table 2: the two halves print different baselines")
    m = re.search(r"Net zero could increase electricity network costs by £(\d+)-(\d+)bn", re.sub(r"\s+", " ", t))
    return {"baseline": {k: v[:2] for k, v in lo.items()}, "nz_lower": {k: v[2:4] for k, v in lo.items()},
            "nz_higher": {k: v[2:4] for k, v in hi.items()}, "increase": (int(m.group(1)), int(m.group(2)))}


def _ensf_words() -> str:
    t = ensf_table_2()
    b, inc = t["baseline"]["total"], t["increase"]
    return (f"Beside the grid and local wires, the government's 2022 Electricity Networks Strategic Framework puts "
            f"the networks' cost from 2021 to 2050 at £{b[0]}bn to £{b[1]}bn (present value, 2020 prices) at its "
            f"baseline demand, and net zero's demand at £{inc[0]}bn to £{inc[1]}bn more. Its baseline includes the "
            f"government policies implemented, adopted or planned by August 2019, so it is not a system without "
            f"climate policy, and its figure is a total over thirty years, so it gives no growth by year.")


def _step_2025() -> float:
    """v4-s47: how far the 2025 base with power stations' share of the whole charge taken off (Report No. 1's 2025
    charge as first published) stands below the onshore-only base (Report No. 1's 2025 line as now corrected), £m in
    2024 prices: the two check keys' difference."""
    return base_2025_grid_onshore_share() - base_2025()["grid_gbp_m"]


def labels() -> dict:
    """QUANTITIES, the label of the grid with the whole charge's share taken off saying how far its base stands below
    Report No. 1's corrected 2025 line (v4-s47), from the values read."""
    out = {k: dict(v) for k, v in QUANTITIES.items()}
    out["cost.grid.real"]["label"] = (
        f"{QUANTITIES['cost.grid.real']['label']}; its 2025 base stands £{_step_2025():,.1f}m below Report No. 1's "
        f"2025 line as now corrected, which takes off power stations' share of the onshore network's charge only")
    return out


def _grid_words() -> str:
    return (f"The high-voltage grid grows in step with peak demand: its 2025 charge times the year's peak customer "
            f"demand over 2025's. In the main figures the 2025 charge is Report No. 1's as first published, with "
            f"power stations' share of the whole charge taken off, £{_step_2025():,.1f}m below Report No. 1's 2025 "
            f"line as now corrected; the figures on the onshore-only share start from that corrected line. NESO uses "
            f"peak customer demand as a stand-in for the size of the network; using it for the high-voltage grid is "
            f"this model's own rule, and an estimate.")


def _onshore_share_words() -> str:
    """aios-harness#310: what the two shares are, each share and base from the values read."""
    from gascf.forward import stations_share
    s = stations_share.shares_2025()
    return (f"Each run's high-voltage grid is also given with power stations' share taken off for the onshore "
            f"network only. The share taken off in this model's main figures is power stations' share of the whole "
            f"charge, {s['whole'] * 100:.1f}% in 2025, as Report No. 1 first published it; most of it is offshore wind farms' own local charges for the cables "
            f"that bring their power to shore, and the normal system starts with no offshore wind (it builds some "
            f"only under the high fuel prices, each farm paying for its connection in its own use-of-system "
            f"charge). On the onshore network "
            f"alone, power stations' charges less those local charges over the whole charge less the offshore "
            f"networks' part, the share is {s['onshore_only'] * 100:.1f}%, so the normal system's grid is dearer: "
            f"its 2025 base is £{base_2025_grid_onshore_share():,.0f}m against £{base_2025()['grid_gbp_m']:,.0f}m, in "
            f"2024 prices. Report No. 1's past years, as now corrected, take off the onshore-only share, so the keys "
            f"on it join Report No. 1's 2025 line exactly. The cost of the things' electricity, each run's whole "
            f"yearly cost and its yearly cost after 2050 are given both ways.")


def words() -> dict:
    """Every printed sentence of this module, ENSF's and the onshore-only grid's made from the values read."""
    w = {"fwd.words.networks.grid": _grid_words(), **WORDS}      # first, where v4-s46 printed it
    w["fwd.words.check.ensf"] = _ensf_words()
    w["fwd.words.networks.grid_onshore_share"] = _onshore_share_words()
    return w
