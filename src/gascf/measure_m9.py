"""M9 crisis-period merit-order uplift measurement utility (promoted from work/t_99299395/measure_m9.py in v4-s49 H2/M-3
so the script ships openly inside public Zenodo/GitHub releases).

    uv run --frozen --offline python -m gascf.measure_m9 central OUT.json
    uv run --frozen --offline python -m gascf.measure_m9 range OUT.json RULE [RULE ...]

central: headline_2002_24_gbp_bn (Σ totals.gap_real_bn restated to 2024 prices, CPIH, as gascf.figures.to_2024),
the gap 2021, 2022, 2023 and their sum, and the uplift line (fleet moe £m nominal), for 'shao', the four M9 rules,
and the 95% confidence-interval rules ('m9_direct_mayon_ci_lo', 'm9_direct_mayon_ci_hi').
range: for each rule, every ranked option of the printed range (bills.switch_settings(), the registry
tools/figures_keys/range.py takes min and max over), each alone with the rule applied on top; low = min, high = max.
Single process. Clock times printed in UTC.
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from dataclasses import fields, replace
from datetime import datetime, timezone
from pathlib import Path

from gascf import bills as B
from gascf import moe_crisis as MC
from gascf.deflator_cpih import cpih

ROOT = Path(__file__).resolve().parents[2]
Y02_24 = [y for y in B.YEARS if 2002 <= y <= 2024]
TO_2024 = cpih()[2024] / cpih()[B.PRICE_BASE]
CRISIS = (2021, 2022, 2023)


def now() -> str:
    return datetime.now(timezone.utc).strftime("%H:%M:%SZ")


def head(built: dict) -> float:
    return TO_2024 * sum(built[y]["totals"]["gap_real_bn"] for y in Y02_24)


def _git_meta() -> tuple[str, str]:
    try:
        commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
        dirty = subprocess.run(["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT,
                               capture_output=True, text=True).stdout.strip()
        return commit or "release-archive", dirty
    except OSError:
        return "release-archive", ""


def central_row(rule: str) -> dict:
    t0 = time.time()
    s = replace(B.CENTRAL, moe_crisis=rule)
    b = B.build(s)
    gap = {y: TO_2024 * b[y]["totals"]["gap_real_bn"] for y in CRISIS}
    moe = {}
    for y in CRISIS:
        f = B.fleet_lfl(y, *B._lfl_args(s, y))
        moe[y] = {"moe_gbp_m_nominal": f["moe_gbp_m"], "moe_kept_gbp_m_nominal": f["moe_kept_gbp_m"],
                  "shao_mean_gbp_mwh": f["moe"]["shao_mean_gbp_mwh"],
                  "applied_on_fossil_output_gbp_mwh": f["moe"]["applied_on_fossil_output_gbp_mwh"]}
    from gascf import fossil_like_for_like as LFL
    k = {}
    for y in CRISIS:
        r = LFL.lfl_year(y, s.residual, s.margin, s.transport, s.closures, s.newbuild,
                         str(LFL.closures_path()) if s.closures == "legitimate" else None, s.coal_lf, s.ic_basis,
                         closure_test=s.closure_test, real_date_class=s.closures_real_date_class,
                         cost_case=s.cost_case, ccgt_seasonal_maint=s.ccgt_seasonal_maint,
                         ccgt_tranches=s.ccgt_tranches, moe_biomass=s.moe_biomass,
                         moe_shao_cpih_index=s.moe_shao_cpih_index)
        k[y] = {"k_by_month": MC.k_months(rule, y, max(0.0, r.moe_shao_mean), r.wind_gw_mean, r.solar_gw_mean,
                                          biomass_gw=r.biomass_gw_mean if s.moe_biomass else 0.0),
                "wind_gw_mean": r.wind_gw_mean, "solar_gw_mean": r.solar_gw_mean,
                "biomass_gw_mean": r.biomass_gw_mean, "shao_mean": r.moe_shao_mean}
    row = {"rule": rule, "headline_2002_24_gbp_bn": head(b), "gap_2024p_gbp_bn": gap,
           "gap_2021_23_sum_gbp_bn": sum(gap.values()), "uplift": moe, "k": k,
           "gap_2024p_gbp_bn_by_year": {y: TO_2024 * b[y]["totals"]["gap_real_bn"] for y in B.YEARS},
           "build_s": time.time() - t0, "finished": now()}
    print(f"{now()} {rule:22} headline {row['headline_2002_24_gbp_bn']:.4f}  gap21-23 "
          + " ".join(f"{gap[y]:.4f}" for y in CRISIS) + f"  sum {row['gap_2021_23_sum_gbp_bn']:.4f}"
          + f"  ({row['build_s']:.0f}s)", flush=True)
    return row


def range_rows(rule: str) -> dict:
    rows = []
    for name, sets in B.switch_settings().items():
        for st in sets:
            t0 = time.time()
            s = replace(st, moe_crisis=rule)
            h = head(B.build(s))
            diff = {f.name: getattr(st, f.name) for f in fields(st)
                    if getattr(st, f.name) != getattr(B.CENTRAL, f.name)}
            rows.append({"switch": name, "settings_diff": {k: repr(v) for k, v in diff.items()},
                         "headline_2002_24_gbp_bn": h})
            print(f"{now()} {rule:22} {name[:60]:60} {h:.4f} ({time.time() - t0:.0f}s)", flush=True)
            B.build.cache_clear()
    c = head(B.build(replace(B.CENTRAL, moe_crisis=rule)))
    lo = min(rows, key=lambda r: r["headline_2002_24_gbp_bn"])
    hi = max(rows, key=lambda r: r["headline_2002_24_gbp_bn"])
    print(f"{now()} {rule:22} central {c:.4f} low {lo['headline_2002_24_gbp_bn']:.4f} ({lo['switch']}) "
          f"high {hi['headline_2002_24_gbp_bn']:.4f} ({hi['switch']})", flush=True)
    return {"rule": rule, "central": c, "low": lo, "high": hi, "rows": rows, "finished": now()}


def main() -> None:
    phase, out = sys.argv[1], Path(sys.argv[2])
    commit, dirty = _git_meta()
    res = {"commit": commit, "dirty": dirty, "started": now(), "money": "£bn, 2024 prices (CPIH), restated from the "
           "run's 2025 money", "m9_window": MC.m9_window(), "results": []}
    print(f"{now()} START {phase} commit {commit} dirty={bool(dirty)}", flush=True)
    rules = ["shao", *MC.M9_RULES, *MC.M9_CI_RULES] if phase == "central" else sys.argv[3:]
    for rule in rules:
        res["results"].append(central_row(rule) if phase == "central" else range_rows(rule))
        out.write_text(json.dumps(res, indent=1, default=str))
    res["finished"] = now()
    out.write_text(json.dumps(res, indent=1, default=str))
    print(f"{now()} FINISH", flush=True)


if __name__ == "__main__":
    main()
