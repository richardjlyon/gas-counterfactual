"""R7: the design's thirteen planted faults (forward-spec.md §12, R7), in `spec.md` §12.3's form: each fault is put
into a copy of the code and the stage's own tests are run against it; each must make at least one of them fail.

How: `src/` is copied into a scratch folder whose other entries (data, reference, out, tests, ...) are links to this
working copy's, the fault is put in by replacing one exact passage of one module (it must occur once), and the
named test files are run in a fresh process with the copy first on the path. A control run with no fault must
pass, so a failure is the fault's and not the set-up's. A collection error does not count as caught: the run must
end in failed tests.
"""
from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]

# name: (module under src/gascf/forward, the passage, the fault, the stage test files that must catch it)
FAULTS = {
    "volume grown by gross demand": (
        "demand.py", "    base = ccc_final_twh(year, BASELINE)\n",
        "    base = ccc_final_twh(year, BASELINE) + gross_final_gap_twh(year)\n", ["test_fwd_demand.py"]),
    "NEA rows unconverted": (
        "backup.py", "tuple(money.usd_of_year_to_gbp_2024(v, NEA_PRICE_YEAR) for v in vals)",
        "tuple(v for v in vals)", ["test_fwd_backup.py"]),
    "grid connection counted for onshore wind": (
        "backup.py", 'ROWS_IN = ("backup", "balancing", "reinforcement")',
        'ROWS_IN = ("backup", "balancing", "reinforcement", "connection")', ["test_fwd_backup.py"]),
    "kept output in both cost.power and cost.kept": (
        "dispatch.py", '"power_gbp_m": rev_ex / 1e6 + rev_hy / 1e6 + new_cost + spare_cost,',
        '"power_gbp_m": rev_ex / 1e6 + rev_hy / 1e6 + new_cost + spare_cost + cost_kept,', ["test_fwd_dispatch.py"]),
    "spare plant bought for the merit block's firm capacity and NEA's back-up row both charged": (
        "runs.py", 'req = standard.requirement(curves, kept_gw, blk["credit_gw"], s.standard, join=True)',
        'req = standard.requirement(curves, kept_gw, 0.0, s.standard, join=True)', ["test_fwd_runs.py"]),
    "a carbon key read": (
        "conventions.py", "    if _refused(key):\n        raise RefusedKey(",
        "    if False:\n        raise RefusedKey(", ["test_fwd_conventions.py"]),
    "wind and solar at CEPA's CfD rate without the merchant uplift": (
        "merit.py", "        r += C.get(UPLIFT_KEY)\n", "        r += 0.0\n", ["test_fwd_merit.py"]),
    "the share read per technology": (
        "merit.py", "    return math.fsum(p.mwh for p in standing if p.alive(year)) / (volume_twh * 1e6)\n",
        "    t0 = standing[-1].tech if standing else None\n"
        "    return math.fsum(p.mwh for p in standing if p.alive(year) and p.tech == t0) / (volume_twh * 1e6)\n",
        ["test_fwd_merit.py"]),
    "the 2025 curve unscaled": (
        "shape.py", 'less_all = scaled_curve_gw(weather_year, BASE_SHAPE_YEAR,\n'
                    '                                   demand.volume_case_twh(route, year, "less_all", reading=reading))',
        "less_all = ccc_curve_gw(weather_year, BASE_SHAPE_YEAR)", ["test_fwd_shape.py"]),
    "a station closed at its life with no keep-or-close test": (
        "keep_close.py", '"decision": "covers" if margin >= stay_cost else None,',
        '"decision": "closed" if past else ("covers" if margin >= stay_cost else None),',
        ["test_fwd_keep_close.py"]),
    "the merit block credited at its average output while NEA's back-up row is paid": (
        "merit.py", "credit = math.fsum(p.mw * cc_mix * p.load_factor / lf_mix for p in alive) / 1000",
        "credit = math.fsum(p.mw * p.load_factor for p in alive) / 1000", ["test_fwd_merit.py"]),
    "a station's closing applied within the same year's dispatch": (
        "keep_close.py", '    nxt = tuple(x["station"] for x in rows if x["decision"] != "closed")\n',
        '    nxt = tuple(x["station"] for x in rows if x["decision"] != "closed")\n'
        '    r2 = dispatch.run_year(year, demand_gw, kept_mw=kept_mw, hydro_mw=hydro_mw, survivors=nxt, kit=kit,\n'
        '                           prices=prices, transport=transport, listed_required_gw=listed_required_gw,\n'
        '                           merit_mw=merit_mw, order=order, eta=eta, derating=der, coal_lf_cap=coal_lf_cap)\n'
        '    r2["cost"]["shortfall_paid_gbp_m"] = paid\n'
        '    r2["cost"]["power_gbp_m"] += paid\n'
        '    r = {**r2, "closed_mw": r["closed_mw"], "ocgt_cap_gbp_kw_derated": cap}\n',
        ["test_fwd_keep_close.py"]),
    "new plant run before the plant Britain has": (
        "dispatch.py", '    if order == "cheapest_first":\n        return_cf =',
        '    if order in ("cheapest_first", "existing_first"):\n        return_cf =', ["test_fwd_dispatch.py"]),
    # C40's, beside the design's thirteen
    "new plant at full capacity under cheapest_first": (
        "dispatch.py", '    nmw = {"new_coal": nb["coal_mw"] * der["ccgt"], "new_ccgt": nb["ccgt_mw"] * der["ccgt"],\n'
                       '           "new_ocgt": (nb["ocgt_mw"] + nb["spare_mw"]) * der["ocgt"]}',
        '    nmw = {"new_coal": nb["coal_mw"], "new_ccgt": nb["ccgt_mw"], "new_ocgt": nb["ocgt_mw"] + nb["spare_mw"]}',
        ["test_fwd_dispatch.py"]),
    # the recheck's F4: new coal alone left at full capacity (the plant above takes all three together)
    "new coal at full capacity under cheapest_first": (
        "dispatch.py", '"new_coal": nb["coal_mw"] * der["ccgt"]', '"new_coal": nb["coal_mw"]',
        ["test_fwd_dispatch.py"]),
}
DESIGNS = 13          # R7's list; the rest are rulings' own (C40, twice)


def _copy(tmp: Path) -> Path:
    for p in ROOT.iterdir():
        if p.name in ("src", ".git", ".venv"):
            continue
        (tmp / p.name).symlink_to(p)
    shutil.copytree(ROOT / "src", tmp / "src", ignore=shutil.ignore_patterns("__pycache__"))
    return tmp


def _run(tmp: Path, files: list[str]) -> subprocess.CompletedProcess:
    env = {**os.environ, "PYTHONPATH": str(tmp / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    probe = "import gascf, sys; assert gascf.__file__.startswith(sys.argv[1]), gascf.__file__"
    subprocess.run([sys.executable, "-c", probe, str(tmp / "src")], env=env, check=True)
    return subprocess.run([sys.executable, "-m", "pytest", "-q", "-x", "-p", "no:cacheprovider",
                           *[str(ROOT / "tests" / f) for f in files]],
                          cwd=ROOT, env=env, capture_output=True, text=True)


def test_r7_lists_the_designs_thirteen_faults_and_c40s():
    assert len(FAULTS) == DESIGNS + 2
    assert "new plant at full capacity under cheapest_first" in FAULTS
    assert "new coal at full capacity under cheapest_first" in FAULTS


def test_r7_control_no_fault_every_stage_test_passes(tmp_path):
    files = sorted({f for *_, fs in FAULTS.values() for f in fs})
    p = _run(_copy(tmp_path), files)
    assert p.returncode == 0, p.stdout[-3000:]


@pytest.mark.parametrize("name", list(FAULTS))
def test_r7_the_planted_fault_is_caught(name, tmp_path):
    module, old, new, files = FAULTS[name]
    tmp = _copy(tmp_path)
    f = tmp / "src/gascf/forward" / module
    s = f.read_text()
    assert s.count(old) == 1, f"{name}: the passage is not once in {module}"
    f.write_text(s.replace(old, new))
    p = _run(tmp, files)
    assert p.returncode == 1 and " failed" in p.stdout.splitlines()[-1], (
        f"{name}: not caught by {files}\n{p.stdout[-3000:]}")
