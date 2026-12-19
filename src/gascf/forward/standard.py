"""The reliability standard: the sizing peak and the firm requirement (forward-spec.md 2.9; ruling C5).

No. 1's central rule, as its code applies it (`bills.sizing_peak`, `bills.firm_requirement`): the fleet is sized on
the highest hour of the year's curve less kept output (nuclear and pumped-storage output) and the merit block's
credit (M8), with imports not taken off. Hydro is not taken off (C5): its firm capacity is inside the `own` term,
held at v4-s43's 2025 value, and taking it off as well would count it twice. The requirement is
`sizing peak × (1 + margin) − contracted interconnector capacity` (No. 1's `firm_requirement_gw`); listed plant,
de-rated, must reach that less the `own` term (`listed_required_gw`). Margin, contracted capacity and `own` are
v4-s43's 2025 values from the released run file [A] (`run_s43.standard_terms_2025`).

Rules: `no1` (No. 1's rule alone, for the join tests J1 and J2); `central` (chapter 8's option 1: the sizing peak
× (1 + margin) replaced by the larger of itself and the sizing peak of the CCC's 1987 curve on the same scaling, with
no margin on top [A]); `firm_w2010` (option 2: the same with the CCC's 2010 curve). The curves (on weather years 2012,
1987 and 2010, each scaled to the year's volume by `shape`), the hourly kept output on each, and the merit credit are
arguments, supplied by stages 2 and 3.

Ruling C22: release check R4 ("never below No. 1's rule nor, under `central`, the 1987 sizing peak") is tested on
`sized_on_gw`, the figure "the larger of" is set on, before the interconnectors' contracted capacity and the `own`
term come off; the requirement left for listed plant is below both by construction.

Ruling C31 (J2 fails as the design fixes it; built as the conductor recommends, pending Richard's word): the peak the
fleet is sized on joins 2025 exactly, as the volume and the networks do. Each year's sizing peak on each weather year
is the forward series' own plus a fixed amount (`join_gw`): v4-s43's 2025 sizing peak less the forward series' 2025
one on the average weather year (the CCC's 2025 curve, weather 2012, on v4-s43's 2025 volume, less nuclear flat and
pumped storage placed by stage 2's rule; no merit credit). It is added before the margin and the larger-of. `join`
has no default: `join=False` is the design's first rule, for J2's first result (`j2_results`). The amount's five
parts are read from No. 1's half-hourly record for 2025 at its sizing half-hour (`sizing_join_parts`): what the
forward series leaves out at the peak, held at its 2025 size.
"""
from __future__ import annotations

from functools import lru_cache

from gascf.forward import run_s43

RULES = {"no1": None, "central": 1987, "firm_w2010": 2010}
CENTRAL_WEATHER = 2012

QUANTITIES = {
    "firm.sizing_peak_gw": {"unit": "GW", "basis": "modelled",
                            "label": "The hour the plant is sized on: the year's highest hour of demand less nuclear, "
                                     "pumped storage and the firm power wind and solar are credited with, imports not "
                                     "taken off (Report No. 1's rule)"},
    "firm.required_gw": {"unit": "GW", "basis": "modelled",
                         "label": "Firm capacity the normal system must have: the hour it is sized on plus NESO's "
                                  "margin (or, where larger, the CCC's 1-in-20 cold year's hour with no margin), less "
                                  "what the interconnectors are contracted to supply, held at 2025's"},
    "firm.own_gw": {"unit": "GW", "basis": "estimated",
                    "label": "Firm plant the system has that is not listed station by station (industrial plant, "
                             "hydro and other generators), held at Report No. 1's 2025 figure"},
}


JOIN_PARTS = ("exports", "station_load_pumping", "pumped_storage", "nuclear", "curve")
JOIN_YEAR = 2025
# Kept output in 2025 does not depend on Sizewell B's closing year (2035 or 2055, both later); 2035 is passed.
_SIZEWELL_B_ANY = 2035

QUANTITIES.update({
    "join.sizing_peak_gw": {"unit": "GW", "basis": "modelled",
                            "label": "The fixed amount added to every year's sizing peak so that 2025 meets Report "
                                     "No. 1's own: what the forward curve leaves out at the peak (exports, station "
                                     "load and pumping, how pumped storage and nuclear run at that hour, and the "
                                     "curve's own peak), held at its 2025 size"},
    "check.sizing_join.exports": {"unit": "GW", "basis": "measured",
                                  "label": "Exports at Report No. 1's 2025 sizing half-hour, which No. 1 counts as "
                                           "load on the fleet and the forward curve leaves out"},
    "check.sizing_join.station_load_pumping": {"unit": "GW", "basis": "measured",
                                               "label": "Station load and pumping at No. 1's 2025 sizing half-hour, "
                                                        "left out of the forward curve"},
    "check.sizing_join.pumped_storage": {"unit": "GW", "basis": "modelled",
                                         "label": "Pumped storage's output in the forward curve's 2025 peak hour "
                                                  "(placed in the highest hours, at full capacity) less what it "
                                                  "made at No. 1's sizing half-hour"},
    "check.sizing_join.nuclear": {"unit": "GW", "basis": "modelled",
                                  "label": "Nuclear spread flat over 2025 less what it made at No. 1's sizing "
                                           "half-hour"},
    "check.sizing_join.curve": {"unit": "GW", "basis": "modelled",
                                "label": "Customer demand (national demand plus embedded wind and solar) at No. 1's "
                                         "2025 sizing half-hour less the CCC's average-weather curve's 2025 peak, "
                                         "scaled to the 2025 volume"},
    "join.j2.as_designed": {"unit": "GW", "basis": "modelled",
                            "label": "The second join test as the design first had it: the 2025 sizing peak and firm "
                                     "requirement from the CCC's 2025 curve with nothing added, and how far below "
                                     "Report No. 1's they fall"},
})


@lru_cache(maxsize=None)
def _forward_2025() -> dict:
    """The forward series' own 2025 sizing peak and the hour it falls in (average weather, v4-s43's volume)."""
    from gascf.forward import kept, shape
    curve = shape.scaled_curve_gw(shape.WEATHER_YEARS["central"], JOIN_YEAR, run_s43.volume_2025_twh())
    k = kept.hourly_mw(JOIN_YEAR, curve, sizewell_b_close=_SIZEWELL_B_ANY)
    kept_gw = [(a + b) / 1e3 for a, b in zip(k["nuclear"], k["pumped_storage"])]
    res = [c - x for c, x in zip(curve, kept_gw)]
    h = max(range(len(res)), key=lambda i: res[i])
    return {"sizing_peak_gw": res[h], "hour": h, "curve_gw": curve[h], "nuclear_gw": k["nuclear"][h] / 1e3,
            "pumped_storage_gw": k["pumped_storage"][h] / 1e3, "curve": curve, "kept_gw": kept_gw}


def join_gw() -> float:
    """C31: v4-s43's 2025 sizing peak less the forward series' own 2025 sizing peak."""
    return run_s43.standard_terms_2025()["sizing_peak_gw"] - _forward_2025()["sizing_peak_gw"]


@lru_cache(maxsize=None)
def sizing_join_parts() -> dict:
    """C31's five parts, GW, from No. 1's half-hourly record for 2025 at its sizing half-hour (the highest of demand
    plus station load, pumping and exports less nuclear and pumped storage's output); stops if that half-hour or its
    value is not the run file's, or if the parts do not add to `join_gw`."""
    from gascf import residual_neso as rn
    rows = rn.residual_neso_year(JOIN_YEAR)
    gross = [r.nd + r.station_load + r.pumping + r.exports + r.embedded - r.nuclear - r.ps_gen for r in rows]
    i = max(range(len(rows)), key=lambda k: gross[k])
    r, f = rows[i], _forward_2025()
    fleet = run_s43.fleet_row(JOIN_YEAR)
    hh = f"{r.day.isoformat()} SP{r.period}"
    if hh != fleet["sizing_peak_halfhour"] or abs(gross[i] / 1e3 - fleet["sizing_peak_gross_gw"]) > 1e-9:
        raise ValueError(f"No. 1's record gives {hh} {gross[i]} MW, not the run file's sizing half-hour")
    parts = {"exports": r.exports / 1e3, "station_load_pumping": (r.station_load + r.pumping) / 1e3,
             "pumped_storage": f["pumped_storage_gw"] - r.ps_gen / 1e3, "nuclear": f["nuclear_gw"] - r.nuclear / 1e3,
             "curve": (r.nd + r.embedded) / 1e3 - f["curve_gw"]}
    if abs(sum(parts.values()) - join_gw()) > 1e-6:
        raise ValueError(f"C31: the five parts add to {sum(parts.values())} GW, not the join's {join_gw()} GW")
    return {"halfhour": hh, **parts}


def forward_2025_requirement(*, join: bool) -> dict:
    """The forward series' 2025 sizing peak and firm requirement by No. 1's rule alone (J2)."""
    f = _forward_2025()
    c = {w: f["curve"] for w in (CENTRAL_WEATHER, 1987, 2010)}
    k = {w: f["kept_gw"] for w in c}
    return requirement(c, k, merit_credit_gw=0.0, rule="no1", join=join)


def j2_results() -> dict:
    """J2's two results: as the design first had it, and with the join (C31), each against v4-s43's 2025."""
    t = run_s43.standard_terms_2025()
    out = {}
    for name, join in (("as_designed", False), ("with_join", True)):
        r = forward_2025_requirement(join=join)
        out[name] = {"sizing_peak_gw": r["sizing_peak_gw"], "firm_requirement_gw": r["firm_requirement_gw"],
                     "sizing_peak_low": 1 - r["sizing_peak_gw"] / t["sizing_peak_gw"],
                     "firm_requirement_low": 1 - r["firm_requirement_gw"] / t["firm_requirement_gw"]}
    return out


def _sizing_peak(curve, kept, credit: float) -> float:
    if len(curve) != len(kept):
        raise ValueError(f"curve has {len(curve)} hours, kept output {len(kept)}")
    return max(c - k - credit for c, k in zip(curve, kept))


def requirement(curves: dict[int, list[float]], kept_gw: dict[int, list[float]], merit_credit_gw: float,
                rule: str, *, join: bool) -> dict:
    """The sizing peak(s) and the firm requirement under `rule`. `curves` and `kept_gw` are keyed by weather year
    (2012 always; 1987 for `central`, 2010 for `firm_w2010`), GW hour by hour; `merit_credit_gw` a flat GW."""
    if rule not in RULES:
        raise ValueError(f"no standard rule {rule!r}; rules: {sorted(RULES)}")
    t = run_s43.standard_terms_2025()
    m, ic, own = t["margin"], t["contracted_gw"], t["own_gw"]
    j = join_gw() if join else 0.0
    sp = _sizing_peak(curves[CENTRAL_WEATHER], kept_gw[CENTRAL_WEATHER], merit_credit_gw) + j
    out = {"rule": rule, "margin": m, "contracted_gw": ic, "own_gw": own, "join_gw": j, "sizing_peak_gw": sp}
    sized_on = sp * (1 + m)
    other = RULES[rule]
    if other is not None:
        sp_o = _sizing_peak(curves[other], kept_gw[other], merit_credit_gw) + j
        out["sizing_peak_1in20_gw" if other == 1987 else "sizing_peak_w2010_gw"] = sp_o
        sized_on = max(sized_on, sp_o)
    out["sized_on_gw"] = sized_on
    out["firm_requirement_gw"] = sized_on - ic
    out["listed_required_gw"] = sized_on - ic - own
    return out
