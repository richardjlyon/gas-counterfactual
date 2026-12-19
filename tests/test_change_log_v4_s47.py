"""aios-harness#311 (the closing fixes' ruling D2): the Annex E change log (reference/change_log_v4_s39.json, read into
annex_e_change_log) carries v4-s47's step, its correction (power stations' share of the onshore network's charge
only, taken off the normal grid), measured in the form of every earlier release's step: the headline as cut less the
same build with the setting at its earlier value (`bills.Settings.go5_stations_share="whole"`), which gives the
headline v4-s43 published and v4-s44 to v4-s46 kept (work/aios-harness-311/add_step_s47.py). So the v4-s47 step adds
up to the cut run file's headline less v4-s43's released headline, and Annex E prints nothing unexplained for the
release it ships with. Its words are fit to print for an outside reader."""
import json
import re
import sys
from pathlib import Path

from gascf import export_v4 as X
from gascf.figures import to_2024

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
LOG = json.loads((ROOT / "reference/change_log_v4_s39.json").read_text())
S47 = [s for s in LOG["steps"] if s.get("release") == "v4-s47"]
S48 = [s for s in LOG["steps"] if s.get("release") == "v4-s48"]
S49 = [s for s in LOG["steps"] if s.get("release") == "v4-s49"]
V43 = 140.31191674096607     # out/figures/v4-s43.json headline_2002_24_gbp_bn, kept by v4-s44, v4-s45 and v4-s46
V47 = 140.31026502849548     # out/figures/v4-s47.json headline_2002_24_gbp_bn


def _cut_run() -> dict:
    p = [q for q in sorted(Path(X.OUT).glob("*.json"))
         if json.loads(q.read_text())["meta"].get("engine_version") == X.ENGINE_VERSION]
    assert p, f"no out/v4 run file written by engine {X.ENGINE_VERSION}"
    return json.loads(p[-1].read_text())


def test_one_measured_v4_s47_step_last_in_the_log():
    assert len(S47) == 1 and len(S48) == 1 and len(S49) == 1
    assert LOG["steps"][-3] is S47[0] and LOG["steps"][-2] is S48[0] and LOG["steps"][-1] is S49[0]
    s = S47[0]
    assert s["status"] == "measured" and s["measured_on"].strip()
    # the step as measured, 140.31191674096604 -> 140.31026502849548 (two builds; the earlier value 3e-14 off v4-s43's)
    assert abs(s["headline_change_gbp_bn"] - (-0.001651712471)) < 1e-11
    for v in ("v4-s43", "v4-s44", "v4-s45", "v4-s46"):
        h = json.loads((ROOT / f"out/figures/{v}.json").read_text())["keys"]["headline_2002_24_gbp_bn"]["value"]
        assert h == V43, v


def test_v4_s47_step_adds_up_to_the_cut_headline_less_v4_s43():
    r = _cut_run()
    headline = sum(to_2024(r["gap"][str(y)]["national_gbp_bn_real"], r) for y in range(2002, 2025))
    assert abs(V47 - V43 - sum(s["headline_change_gbp_bn"] for s in S47)) < 1e-6
    assert abs(headline - V43 - sum(s["headline_change_gbp_bn"] for s in S47 + S48 + S49)) < 1e-6


def test_the_whole_log_leaves_nothing_unexplained_on_the_cut_run():
    """The printed remainder, as annex_e_change_log works it: the cut headline less v4-s37's less every step."""
    from tools.figures_keys import annex_v11
    r = _cut_run()
    headline = sum(to_2024(r["gap"][str(y)]["national_gbp_bn_real"], r) for y in range(2002, 2025))
    cl = annex_v11._change_log(r, {"headline_2002_24_gbp_bn": headline})
    assert cl["pending"] == [] and abs(cl["unexplained_gbp_bn"]) < 0.01
    s46 = json.loads((ROOT / "out/figures/v4-s46.json").read_text())["keys"]["annex_e_change_log"]["value"]
    assert abs(cl["unexplained_gbp_bn"] - s46["unexplained_gbp_bn"]) < 1e-6
    assert abs(cl["sum_of_measured_steps_gbp_bn"] - s46["sum_of_measured_steps_gbp_bn"]
               - S47[0]["headline_change_gbp_bn"] - S48[0]["headline_change_gbp_bn"]
               - S49[0]["headline_change_gbp_bn"]) < 1e-12
    assert cl["steps"][-1]["release"] == "v4-s49" and cl["steps"][-1]["order"] == len(LOG["steps"])


def test_its_words_are_fit_to_print():
    s = S47[0]
    text = " ".join(s[k] for k in ("item", "what", "decision", "measured_on"))
    assert s["card"] == "" and s["commits"] == []
    for bad in (r"\b\d{4}\b(?!/)(?<!20\d\d)", r"aios|harness|#\d", r"\bADR\b|[Rr]uling|[Dd]ecision|[Tt]icket|\bcard\b",
                r"Richard|Lyon|Montford|Cousins", r"[\w-]+/[\w./-]+\.\w+|\.py\b|\.json\b", r"_", r"\d{4}-\d\d-\d\d",
                r"\bGO5\b|\bNZ7\b|go5_stations_share|onshore_only"):
        assert not re.search(bad, text), (bad, re.search(bad, text))
    assert s["item"] == "The normal system's grid takes off power stations' share of the onshore network's charge only"
    assert "the normal system has no offshore wind farms" in s["what"]
    assert "The real system's grid keeps the share of the whole charge" in s["what"]
    assert "(2010/11, 2011/12, 2018/19 and 2020/21) take 75% of the offshore figure" in s["what"]
    assert s["what"].endswith("Moves 2010-25.")
    assert "140.312 -> 140.310" in s["measured_on"]
