"""v4-s47: the keys of power stations' share of the high-voltage grid charge, read from the run file's
`stations_share` block (`gascf.onshore_share_block`), never worked out again.

- `grid.stations_share.whole.cy.<2002..2025>`, `.normal.cy.<2002..2025>`: by calendar year, power stations' share of
  the whole charge by the calendar rule (the like-for-like figure; the real system's grid takes the share off charging
  year by charging year, so its share of a calendar year's charge differs by up to 0.28 points) and the share taken
  off the normal system's grid (exactly what it loses);
- `grid.stations_share.whole.fy.<2009..2025>`, `.onshore.fy.<2009..2025>`: the two by charging year (its start
  year), the share each grid takes off that year's charge;
- `grid.stations_share.offshore_local_ratio.fy.<fy>` for the charging years that print both, and its lowest and
  highest (`.printed_min`, `.printed_max`, the interconnector year left out);
- `grid.stations_share.rule_ratio` and `grid.words.stations_share.rule`: NESO's 75% and its sentence;
- `grid.words.stations_share.estimated_years`: the estimated years in words;
- the weak points: `grid.stations_share.weak.printed_generators.fy.2021`,
  `grid.stations_share.weak.later_offshore_history.fy.2020` and `.later_offshore_history_low.fy.2020` (2020/21 on
  each later record), `grid.stations_share.weak.estimated_low.fy.<fy>` and `.estimated_high.fy.<fy>` (each estimated
  charging year at the highest and the lowest printed ratio), `grid.words.stations_share.weak_points`;
- `grid.stations_share.offshore_owners_gap.fy.2023` and `.others_max`: the offshore row less the offshore owners'
  own revenue in the year left out of the ratio's range, and the largest either way in the other years.

An older run file has no `stations_share` block and gives no key (its figures file is unchanged). Basis: "measured"
for a share read from the documents, "estimated" for a charging year on NESO's 75% rule and for a calendar year that
takes a quarter or three quarters of one.
"""
from __future__ import annotations

TICKET = "v4-s47"
BLOCK = "stations_share"
DECLARED: dict = {}

ONSHORE_WHAT = ("their charges less offshore wind farms' own local charges, over the whole charge less the offshore "
                "networks' part")
CY_NOTE = "A calendar year takes a quarter of the charging year before it and three quarters of its own."
# Closing fix D5 (aios-harness#311): the real grid NZ7 takes each charging year's share off that year's charge before
# the calendar rule, so its share of a calendar year's charge is weighted by the two charges. The size, 0.28 points in
# 2021 (21.05% against 20.77%), and "the same to 2013" are held to a hand sum on the register by
# tests/test_figures_keys_stations_share.py (the block holds no charge, so the writer cannot work it).
WHOLE_CY_REAL = ("The real system's grid takes power stations' share off the charge charging year by charging year, "
                 "before the calendar rule, so the share of a calendar year's whole charge it takes off can differ "
                 "from this figure: by up to 0.28 points, in 2021 (21.05% against 20.77%); it is the same to 2013.")
BEFORE_2010 = "Before the 2010/11 charging year nothing was offshore, and the share is the whole charge's."
EST_NOTE = ("Estimated: a charging year that prints no revenue from offshore local tariffs takes that revenue as 75% "
            "of its printed offshore revenue, by NESO's own rule.")


def _fy(fy: int) -> str:
    return f"{fy}/{(fy + 1) % 100:02d}"


def _meta(label: str, period: str, field: str, basis: str = "measured", units: str = "fraction",
          notes=()) -> dict:
    m = {"label": label, "basis": basis, "provisional": False, "ticket": TICKET, "run_field": f"{BLOCK}.{field}",
         "units": units, "period": period, "status": "SOURCED", "print": True}
    if notes:
        m["notes"] = list(notes)
    return m


def values(run: dict) -> dict:
    DECLARED.clear()
    b = run.get(BLOCK)
    if b is None:
        return {}
    out: dict = {}

    def put(name, value, meta):
        DECLARED[name] = meta
        out[name] = value

    for y, v in b["whole"]["cy"].items():
        put(f"grid.stations_share.whole.cy.{y}", v, _meta(
            f"Power stations' share of the whole high-voltage grid charge, {y}, by the calendar rule: the "
            f"like-for-like figure beside the onshore-only share taken off the normal system's grid", str(y),
            f"whole.cy[{y}]", notes=[CY_NOTE, WHOLE_CY_REAL]))
    for y, v in b["normal"]["cy"].items():
        basis = b["basis"]["normal_cy"][str(y)]
        notes = [CY_NOTE] + ([BEFORE_2010] if int(y) < 2010 else []) + ([EST_NOTE] if basis == "estimated" else [])
        put(f"grid.stations_share.normal.cy.{y}", v, _meta(
            f"Power stations' share taken off the normal system's high-voltage grid, {y}: their share of the onshore "
            f"network's charge ({ONSHORE_WHAT})", str(y), f"normal.cy[{y}]", basis, notes=notes))
    for fy, v in b["whole"]["fy"].items():
        put(f"grid.stations_share.whole.fy.{fy}", v, _meta(
            f"Power stations' share of the whole high-voltage grid charge, charging year {_fy(int(fy))}: the share the "
            f"real system's grid takes off that year's charge",
            _fy(int(fy)), f"whole.fy[{fy}]"))
    for fy, v in b["normal"]["fy"].items():
        basis = b["basis"]["onshore_fy"][str(fy)]
        notes = ([BEFORE_2010] if int(fy) < 2010 else []) + ([EST_NOTE] if basis == "estimated" else [])
        put(f"grid.stations_share.onshore.fy.{fy}", v, _meta(
            f"Power stations' share of the onshore network's high-voltage grid charge ({ONSHORE_WHAT}), charging "
            f"year {_fy(int(fy))}", _fy(int(fy)), f"normal.fy[{fy}]", basis, notes=notes))
    r = b["offshore_local_ratio"]
    what = "Revenue from offshore local tariffs over the offshore networks' part of the whole charge"
    for fy, v in r["fy"].items():
        put(f"grid.stations_share.offshore_local_ratio.fy.{fy}", v, _meta(
            f"{what}, charging year {_fy(int(fy))}", _fy(int(fy)), f"offshore_local_ratio.fy[{fy}]"))
    left = _fy(int(r["left_out_fy"]))
    g = b["owners_gap"]
    for end, word in (("min", "lowest"), ("max", "highest")):
        put(f"grid.stations_share.offshore_local_ratio.printed_{end}", r[f"printed_{end}"], _meta(
            f"{what}: the {word} in the charging years that print both, {_fy(int(r[f'printed_{end}_fy']))}",
            "2012/13 to 2025/26", f"offshore_local_ratio.printed_{end}",
            notes=[f"{left} is left out: its offshore row nets off £{-g['left_out']:,.1f}m for the interconnectors, "
                   f"against at most £{_up(g['others_max'])}m either way in any other charging year from "
                   f"{_fy(int(g['from_fy']))}."]))
    put("grid.stations_share.rule_ratio", b["rule"]["ratio"], _meta(
        f"NESO's rule for the charging years that print no revenue from offshore local tariffs: the share of "
        f"offshore revenues recovered from them ({b['rule']['document']})", "2016/17", "rule.ratio"))
    for k, what in (("rule", "NESO's rule for the offshore local tariffs"),
                    ("estimated_years", "the charging years estimated by NESO's rule"),
                    ("weak_points", "the weak points of the onshore-only share's cells")):
        put(f"grid.words.stations_share.{k}", b["words"][k], _meta(
            f"Printed words: {what}", "2010/11 to 2025/26", f"words[{k}]", units="text"))
    for name, k, label in (
            ("printed_generators.fy.2021", "printed_generators_2021",
             "Weak point: power stations' share of the onshore network's charge in charging year 2021/22 on NESO's "
             "printed revenue from power stations in place of the printed percentage times the whole charge"),
            ("later_offshore_history.fy.2020", "later_offshore_history_2020",
             "Weak point: power stations' share of the onshore network's charge in charging year 2020/21 on a later "
             "table's record of that year's offshore revenue in place of the year's own document's"),
            ("later_offshore_history_low.fy.2020", "later_offshore_history_low_2020",
             "Weak point: power stations' share of the onshore network's charge in charging year 2020/21 on the "
             "other later table's record of that year's offshore revenue, the 2021/22 document's, in place of the "
             "year's own document's")):
        w = b["weak_points"][k]
        put(f"grid.stations_share.weak.{name}", w["share"], _meta(
            label, _fy(int(w["fy"])), f"weak_points.{k}.share", basis=b["basis"]["onshore_fy"][str(w["fy"])],
            notes=[f"The share used is {w['used'] * 100:.2f}%."]))
    hi_fy, lo_fy = _fy(int(r["printed_max_fy"])), _fy(int(r["printed_min_fy"]))
    for fy, e in b["estimated_range"].items():
        for end, word, at in (("low", "highest", hi_fy), ("high", "lowest", lo_fy)):
            put(f"grid.stations_share.weak.estimated_{end}.fy.{fy}", e[end], _meta(
                f"Weak point: power stations' share of the onshore network's charge in charging year "
                f"{_fy(int(fy))} with offshore local tariffs at the {word} ratio to the offshore revenue of the "
                f"charging years that print both ({at}'s) in place of NESO's 75%", _fy(int(fy)),
                f"estimated_range[{fy}].{end}", basis="estimated", notes=[f"The share used is {e['used'] * 100:.2f}%."]))
    gl = _fy(int(r["left_out_fy"]))
    put(f"grid.stations_share.offshore_owners_gap.fy.{r['left_out_fy']}", g["left_out"], _meta(
        f"The offshore row of the whole charge less the offshore owners' own revenue, charging year {gl}: the "
        f"interconnectors' part it nets off", gl, "owners_gap.left_out", units="£m nominal"))
    put("grid.stations_share.offshore_owners_gap.others_max", g["others_max"], _meta(
        f"The largest difference, either way, between the offshore row of the whole charge and the offshore owners' "
        f"own revenue in the other charging years from {_fy(int(g['from_fy']))} that print offshore local tariffs: "
        f"{_fy(int(g['others_max_fy']))}'s", f"{_fy(int(g['from_fy']))} to 2025/26", "owners_gap.others_max",
        units="£m nominal"))
    return out


def _up(x: float) -> str:
    """A bound to one place, rounded up, so "at most" it is true."""
    import math
    return f"{math.ceil(x * 10 - 1e-9) / 10:,.1f}"
