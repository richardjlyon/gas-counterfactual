"""Run-file block `stations_share` (v4-s47, aios-harness#311): power stations' share of the high-voltage grid charge,
the whole charge's (which the real system's grid NZ7 takes off charging year by charging year; by calendar year the
like-for-like figure, not exactly NZ7's) and the onshore network's (taken off the normal system's
grid GO5), by calendar and charging year, with the cells' basis, NESO's 75% rule, the ratio of offshore local
tariffs to the offshore row in the years that print both, the cells' weak points and the printed words. Every value
is `gascf.onshore_share`'s; the figures writer (`tools/figures_keys/stations_share.py`) only reads them."""
from __future__ import annotations

from gascf import export_v4 as X
from gascf import grid
from gascf import onshore_share as O

CY = range(2002, 2026)
FY = range(2009, 2026)
INTERCONNECTOR_FY = 2023        # its offshore row nets off the interconnectors' part: left out of the printed range


def _fy(fy: int) -> str:
    return f"{fy}/{(fy + 1) % 100:02d}"


def _list(xs) -> str:
    xs = list(xs)
    return ", ".join(xs[:-1]) + " and " + xs[-1]


def _up(x: float) -> str:
    """A bound to one place, rounded up, so "within" it is true."""
    import math
    return f"{math.ceil(x * 10 - 1e-9) / 10:,.1f}"


def block(built) -> dict:
    c, rule, wp = O.cells(), O.rule(), O.weak_points()
    whole_fy = {fy: v["share"] for fy, v in grid.tnuos_gen_share_fy().items()}
    onshore_fy = O.share_fy()
    est_fy = sorted(O.estimated_fy())
    est_cy = sorted({y for y in CY if (y - 1) in est_fy or y in est_fy})
    ratio = {fy: v["offshore_local"] / v["offshore_row"] for fy, v in c.items() if v["basis"] == "measured"}
    printed = {fy: r for fy, r in ratio.items() if fy != INTERCONNECTOR_FY}
    lo, hi = min(printed, key=printed.get), max(printed, key=printed.get)
    a, b, bl = wp["printed_generators_2021"], wp["later_offshore_history_2020"], wp["later_offshore_history_low_2020"]
    s_fy = O.share_fy()
    rng = {fy: {"low": O.share_at_ratio(fy, printed[hi]), "high": O.share_at_ratio(fy, printed[lo]), "used": s_fy[fy]}
           for fy in est_fy}
    gap = O.owners_gap()
    others = {fy: v for fy, v in gap.items() if fy != INTERCONNECTOR_FY}
    far = max(others, key=lambda fy: abs(others[fy]))
    pct = lambda x: f"{x * 100:.2f}%"                  # noqa: E731
    left = (f"whose offshore row nets off £{-gap[INTERCONNECTOR_FY]:,.1f}m for the interconnectors")
    words = {
        "rule": (f"NESO's own rule for the share of offshore revenues recovered from offshore local tariffs, in its "
                 f"{rule['document']}: \"{rule['sentence']}\""),
        "estimated_years": (
            f"Four charging years do not print the revenue from offshore local tariffs: "
            f"{_list(_fy(fy) for fy in est_fy)}. In each, that revenue is taken as "
            f"{rule['ratio'] * 100:.0f}% of the year's printed offshore revenue, by NESO's own rule, and the share is "
            f"labelled estimated; so is each calendar year that takes a quarter or three quarters of one of them "
            f"({_list(str(y) for y in est_cy)}). In the charging years that print both, offshore local tariffs were "
            f"{printed[lo]:.2f} to {printed[hi]:.2f} of the offshore revenue, {_fy(INTERCONNECTOR_FY)} apart "
            f"({ratio[INTERCONNECTOR_FY]:.2f}), {left}; in the other years from {_fy(min(gap))} the offshore row is "
            f"within £{_up(abs(others[far]))}m of the offshore owners' own revenue, and in "
            f"{_list(_fy(fy) for fy in sorted(ratio) if fy < min(gap))} it is the owners' revenue alone."),
        "weak_points": (
            f"In six charging years (2010/11 to 2013/14, 2017/18 and 2021/22) power stations' part is the printed "
            f"share times the whole charge, so that the share taken off the real system's grid and the share taken "
            f"off the normal system's grid start from one number. For {_fy(a['fy'])} NESO also prints power "
            f"stations' revenue, £{a['cell_gbp_m']:,.1f}m; on it the onshore-only share would be "
            f"{pct(a['share'])}, not {pct(a['used'])}: higher, so the normal system's grid would be a "
            f"little cheaper. The offshore revenue of 2018/19 is a later table's record of the forecast made when "
            f"that year's tariffs were set; every later table that prints it gives it within £{O.RECORDS_2018_WITHIN}m, "
            f"so no second figure sizes it; a larger figure would make the share lower. The offshore revenue of "
            f"{_fy(b['fy'])} is that year's own document's, £{c[b['fy']]['offshore_row']:,.1f}m, net of an "
            f"interconnector's contribution; the later tables' records for the year disagree, "
            f"£{bl['cell_gbp_m']:,.1f}m, which would make the share {pct(bl['share'])}, and "
            f"£{b['cell_gbp_m']:,.1f}m, which would make it {pct(b['share'])}, so the {pct(b['used'])} used could "
            f"err either way (a higher share makes the normal system's grid cheaper, a lower one dearer). In the four "
            f"charging years taken by NESO's {rule['ratio'] * 100:.0f}% rule, the share at the highest and at the "
            f"lowest ratio of offshore local tariffs to the offshore revenue in the years that print both "
            f"({printed[hi]:.2f} and {printed[lo]:.2f}) is "
            + _list(f"{pct(r['low'])} to {pct(r['high'])} in {_fy(fy)} ({pct(r['used'])} used)"
                    for fy, r in rng.items()) + "."),
    }
    return {
        "whole": {"cy": grid.tnuos_gen_share_cy(CY), "fy": {fy: whole_fy[fy] for fy in FY}},
        "normal": {"cy": grid.tnuos_gen_share_normal_cy(CY), "fy": {fy: onshore_fy[fy] for fy in FY}},
        "basis": {"normal_cy": {y: "estimated" if y in est_cy else "measured" for y in CY},
                  "onshore_fy": {fy: "estimated" if fy in est_fy else "measured" for fy in FY}},
        "offshore_local_ratio": {"fy": ratio, "printed_min": printed[lo], "printed_max": printed[hi],
                                 "printed_min_fy": lo, "printed_max_fy": hi, "left_out_fy": INTERCONNECTOR_FY},
        "rule": rule, "estimated_fy": est_fy, "estimated_cy": est_cy,
        "cells": c, "weak_points": wp, "words": words, "estimated_range": rng,
        "owners_gap": {"fy": gap, "left_out": gap[INTERCONNECTOR_FY], "others_max": abs(others[far]),
                       "others_max_fy": far, "from_fy": min(gap)},
    }


X.register_block("stations_share", block)
