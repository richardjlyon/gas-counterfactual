"""The forward model's keys, `fwd.*` (forward-spec.md §10; rulings C29, C30), written from the run file's `forward`
block (`gascf.forward.block`), never working a value out again.

Names (ruling C36: one key per run and quantity, its value a map of year, 2026 to 2050, to value, with one meta;
§10's names without the year slot):
- `fwd.<route>.<case>.<setting>.<quantity>`: every quantity of every run, the quantity named by §10's suffix
  (`cost.total.real`, `plant.ccgt_existing.gw`, ...);
- `fwd.<route>.<case>.<setting>.check.<name>`: the run's own checks (R4's supply identity, the surplus, C35's coal
  running cut);
- `fwd.<route>.<setting>.things.<all|heat|road|rest>.real`: the things' electricity and T2's shares;
- `fwd.<route>.<case>.<setting>.after2050.real`: 2050's `cost.total.real` (S5);
- `fwd.join.*`, `fwd.check.*`, `fwd.b.demand_2050_twh`: the run-level checks, nested fields joined by dots, a
  by-year check as one map, a single-year figure a single value;
- `fwd.words.*`: every printed sentence.

Meta in No. 1's form (`road_past.py`): label, basis, provisional, units, period, price_base (money keys), run_field,
ticket, status, notes, print. Basis "modelled" throughout (C29: a model output; Richard's ruling R23 (a),
`tests/test_v11_w2_modelled.py`); where the design calls a quantity estimated, the notes say so in words. Status
"PENDING": the forward figures wait on the rulings put to Richard (C1, C24, C31, C32) and the release.

An older run file has no `forward` block and gives no `fwd.*` key (its figures file is unchanged).
"""
from __future__ import annotations

import re

from gascf.figures import PRICE_BASE_LABEL

TICKET = "aios-harness#289"
TICKET_ONSHORE_SHARE = "aios-harness#310"      # the keys on the onshore-only grid, new in v4-s46
STATUS = "PENDING"
DECLARED: dict = {}

KIND_WORDS = {"ccgt_existing": "the combined-cycle gas stations Britain has", "ccgt_new": "new combined-cycle gas "
              "plant", "other_gas_existing": "the other gas stations Britain has", "ocgt_new": "new open-cycle gas "
              "plant", "coal_kept": "the coal stations kept open", "coal_new": "new coal plant", "oil": "the oil "
              "stations", "nuclear": "nuclear", "imports": "the interconnectors (net imports; the capacity is their "
              "contracted firm capacity, held at 2025's)", "pumped_storage": "pumped storage", "hydro":
              "natural-flow hydro", "onshore_wind": "onshore wind", "offshore_wind": "fixed offshore wind", "solar":
              "large-scale solar", "spare": "open-cycle gas plant bought as spare (the new block's own and that "
              "bought for the standard)", "pumping": "pumped storage's pumping (negative)", "fleet": "the fossil "
              "fleet (the plant Britain has and new plant)", "kept": "kept output (nuclear, net imports and pumped "
              "storage, less pumping)", "none": "no plant (nothing running)"}

# Labels for quantities whose stage label is a template (`<kind>`, `<tech>`) or absent; each states what it is.
LABELS = {
    "plant.{k}.gw": "Capacity of {w}",
    "plant.{k}.twh": "Output of {w}",
    "plant.closed.{k}.gw": "Capacity of {w} closing at the end of the year",
    "merit.{k}.firm_cost_gbp_mwh": "Firm cost of {w} starting in the year: its levelised cost at the return investors "
                                   "need with the merchant uplift, plus its backup cost at the share of wind and solar "
                                   "at the start of the year",
    "merit.{k}.added_gw": "Capacity of {w} built in the year",
    "part.{k}_twh": "Electricity for {w} that the route adds (on the volume basis)",
    "price_setter_hours.{k}": "Hours of the year in which {w} set the stand-in price (the dearest plant running)",
    "plant.{k}.running_cost_gbp_mwh": "Running cost of {w} (fuel, gas transport's commodity charge and variable "
                                      "running cost, no carbon): the price in the hours it sets it",
}
PART_WORDS = {"heat": "heating homes", "road": "road transport", "rest": "everything else the route electrifies"}
EXTRA = {
    "merit.twh": ("TWh", "Output of the wind and solar built, a steady block"),
    "firm.sizing_peak_gw": ("GW", None), "firm.sized_on_gw": ("GW", "The peak the plant is sized on: the larger of "
                                                               "the sizing hour plus NESO's margin and the CCC's "
                                                               "cold-year hour"),
    "firm.listed_required_gw": ("GW", "Firm capacity the listed plant must reach: the requirement less the plant the "
                                      "system has that is not listed"),
    "m8.derating": ("fraction", None), "m8.load_factor": ("fraction", None),
    "check.supply_identity": ("fraction", "Check: the fleet's, kept, hydro and wind and solar output over the volume, "
                                          "less one (Report No. 1's identity: within half a per cent)"),
    "check.surplus_twh": ("TWh", "Check: kept output, hydro and wind and solar above the hour's demand"),
    "check.sized_on_at_least_no1": ("true or false", "Check: the peak sized on is never below Report No. 1's rule"),
}
ESTIMATES = {
    "cost.balancing.real": "growing balancing with the volume is the model's own rule; no source sizes balancing "
                           "against demand alone.",
    "cost.supplier.real": "suppliers' own costs per household held flat in real terms.",
    "cost.grid.real": "the high-voltage grid grown with peak demand is the model's own rule.",
    "cost.grid.onshore_share.real": "the high-voltage grid grown with peak demand is the model's own rule.",
    "cost.local.real": "local wires grown with peak demand, on a 2025 base that includes net zero spending.",
    "cost.merit_system.real": "the OECD Nuclear Energy Agency's 2012 figures for the United Kingdom, at the share "
                              "reached.",
    "plant.imports.twh": "net imports held at Report No. 1's 2025.",
    "plant.pumped_storage.twh": "pumped storage held at 2025's.",
    "plant.pumping.twh": "pumping held at 2025's, placed in the lowest hours.",
    "plant.hydro.twh": "natural-flow hydro held at Report No. 1's 2025.",
}


# The keys on the onshore-only grid (v4-s46): their notes, and the check keys' own labels and units.
ONSHORE_NOTES = [
    "Offshore wind farms also pay part of power stations' wider charges and the adjustment, which NESO does not "
    "print by kind of plant, so they stay in the share taken off here: where their wider charges outweigh their "
    "part of the adjustment, as the Scottish zones' tariffs do, a share for the onshore network alone would be "
    "lower still and the normal system's high-voltage grid dearer.",
    "It does not join Report No. 1's published 2025 line: its 2025 base is above that line, since the share taken "
    "off is smaller; the key with power stations' share of the whole charge taken off joins it exactly."]
# A total, a cost after 2050 or the things' electricity has no 2025 base of its own: their join note says whose grid.
JOIN_NOTES = {
    "grid": ONSHORE_NOTES[1],
    "total": "Its high-voltage grid does not join Report No. 1's published 2025 line: the grid's 2025 base on this "
             "share is above that line, since the share taken off is smaller; the grid with power stations' share of "
             "the whole charge taken off joins it exactly.",
    "things": "It comes from the difference of two of the normal system's whole yearly costs, each with its "
              "high-voltage grid "
              "on this share, and that grid does not join Report No. 1's published 2025 line: its 2025 base is above "
              "that line, since the share taken off is smaller; the grid with power stations' share of the whole "
              "charge taken off joins it exactly.",
}


# v4-s47: a run whose past years take power stations' share of the onshore network's charge only (it carries the
# `stations_share` block) has Report No. 1's 2025 line as now corrected equal to the onshore-only base; the join notes
# say so, with the step of the whole-share base below it read from the run's own check keys.
JOIN_NOTES_CORRECTED = {
    "grid": "It joins Report No. 1's 2025 line as now corrected exactly: Report No. 1 takes power stations' share of "
            "the onshore network's charge off its normal system's grid in every past year; the key with power "
            "stations' share of the whole charge taken off starts {step} below that line.",
    "total": "Its high-voltage grid joins Report No. 1's 2025 line as now corrected exactly; the grid with power "
             "stations' share of the whole charge taken off starts {step} below it.",
    "things": "It comes from the difference of two of the normal system's whole yearly costs, each with its "
              "high-voltage grid on this share, and that grid joins Report No. 1's 2025 line as now corrected "
              "exactly; the grid with power stations' share of the whole charge taken off starts {step} below it.",
}
BASE_ONSHORE_CORRECTED = (
    "Check: the high-voltage grid's 2025 base with power stations' share of the onshore network's charge taken off, "
    "Report No. 1's 2025 line as now corrected, beside the base with their share of the whole charge taken off, as "
    "first published")


def corrected_join(run: dict) -> dict | None:
    """v4-s47: None for a run whose past years take the whole charge's share (no `stations_share` block). Otherwise
    the step of the whole-share base below the onshore-only base, after proving from the run itself that its own
    2025 GO5 (cash of 2025, in 2024 prices by the forward base's rule) is the onshore-only base to 1e-9."""
    if "stations_share" not in run:
        return None
    from gascf.forward import money
    c = run["forward"]["checks"]["check.networks_base_2025"]
    go5 = [ln for ln in run["bills"]["2025"]["gasonly"] if ln["id"] == "GO5"][0]["national_gbp_m_nominal"]
    own, base = money.s43_cash_2025_to_2024(go5), c["grid_onshore_share_gbp_m"]
    if abs(own - base) > 1e-9 * abs(base):
        raise ValueError(f"the run's own 2025 grid, {own} £m in 2024 prices, does not join the onshore-only base "
                         f"{base}: the join notes would be untrue")
    return {"step": f"£{base - c['grid_gbp_m']:,.1f}m"}


POWER_CORRECTED = {
    "check.no1_power_2025.corrected_gbp_m": (
        "Check: Report No. 1's 2025 cost of power (its power line plus its kept output) as now corrected, with power "
        "stations' share of the onshore network's charge only taken off its normal system's grid"),
    "check.no1_power_2025.step_gbp_m": (
        "Check: how far Report No. 1's 2025 cost of power as first published, which the first and third join tests "
        "compare with, stands above it as now corrected"),
}


def corrected_power(run: dict) -> dict | None:
    """v4-s47: None for a run whose past years take the whole charge's share (no `stations_share` block). Otherwise
    Report No. 1's 2025 cost of power as now corrected, the run's own 2025 GO1 + GO1k in 2024 prices by the forward
    base's rule, and the step down to it from the figure as first published, after proving that the figure the first
    and third join tests compare with (both orders) is v4-s43's released GO1 + GO1k and that the corrected one is
    lower, as the join tests' words say."""
    if "stations_share" not in run:
        return None
    from gascf.forward import money, run_s43
    s43 = run_s43.gasonly_lines(2025)
    first = money.s43_cash_2025_to_2024(s43["GO1"]["national_gbp_m_nominal"] + s43["GO1k"]["national_gbp_m_nominal"])
    c = run["forward"]["checks"]
    used = {f"the first join test ({o})": v["no1"]["cost_power_gbp_m"] for o, v in c["join.j1"].items()}
    used |= {f"the third join test ({o})": v["from_gbp_m"] for o, v in c["join.j3"].items()}
    for what, v in used.items():
        if abs(v - first) > 1e-9 * abs(first):
            raise ValueError(f"{what} compares with {v} £m, not Report No. 1's 2025 cost of power as first published, "
                             f"{first}: its words would be untrue")
    go = {ln["id"]: ln["national_gbp_m_nominal"] for ln in run["bills"]["2025"]["gasonly"]}
    own = money.s43_cash_2025_to_2024(go["GO1"] + go["GO1k"])
    if "pre_crisis_v48" not in run and not own < first:
        raise ValueError(f"the run's own 2025 cost of power, {own} £m in 2024 prices, is not lower than the figure as "
                         f"first published, {first}: the join tests' words would be untrue")
    return {"check.no1_power_2025.corrected_gbp_m": own, "check.no1_power_2025.step_gbp_m": first - own}


def _onshore_notes(name: str, corrected: dict | None = None) -> list[str]:
    """The two notes of a key on the onshore-only grid: what stays in the share, and its family's join note."""
    family = "grid" if ".cost.grid." in name else ("things" if ".things." in name else "total")
    if corrected is None:
        return [ONSHORE_NOTES[0], JOIN_NOTES[family]]
    return [ONSHORE_NOTES[0], JOIN_NOTES_CORRECTED[family].format(**corrected)]
CHECKS_ONSHORE = {
    "check.networks_base_2025.grid_onshore_share_gbp_m": (
        "Check: the high-voltage grid's 2025 base with power stations' share of the onshore network's charge taken "
        "off, beside the base with their share of the whole charge taken off", "£m, 2024 prices"),
    "check.stations_share_2025.whole": (
        "Power stations' share of the high-voltage grid charge in 2025: their charges over the whole charge to "
        "collect, a quarter of the 2024/25 charging year and three quarters of 2025/26", "fraction"),
    "check.stations_share_2025.onshore_only": (
        "Power stations' share of the onshore network's charge in 2025: their charges less offshore wind farms' own "
        "local charges, over the whole charge less the offshore networks' part (which carries the interconnectors' "
        "term), a quarter of the 2024/25 charging year and three quarters of 2025/26", "fraction"),
    "check.stations_share_2025.owners_only": (
        "Another reading of the onshore-only share in 2025: the same over the whole charge less the offshore "
        "network owners' revenue alone, the interconnectors' term left in", "fraction"),
    "check.stations_share_2025.onshore_local_only": (
        "A low reading of the onshore-only share in 2025: power stations' local charges for onshore circuits and "
        "substations alone over the onshore network's charge, the share if every wider charge and the adjustment "
        "came out", "fraction"),
    "check.stations_share_2025.same_pounds": (
        "Another reading of the onshore-only share in 2025, from NESO's limit on power stations' average charge: the same pounds "
        "as today's power stations pay less offshore wind farms' own local charges, over the normal system's "
        "high-voltage grid in 2025 before the share is taken off, a quarter of the 2024/25 charging year and three quarters of 2025/26",
        "fraction"),
}


def _ticket(name: str) -> str:
    return TICKET_ONSHORE_SHARE if ("onshore_share" in name or "stations_share_2025" in name) else TICKET


def _units(q: str, stage_unit: str | None) -> str:
    if stage_unit:
        return stage_unit
    if q.endswith(".real"):
        return "£m, 2024 prices"
    if q.endswith("_gbp_mwh"):
        return "£/MWh, 2024 prices"
    if q.endswith("gw") or q.endswith("_gw"):
        return "GW"
    if q.endswith("twh"):
        return "TWh"
    if q.startswith("price_setter_hours."):
        return "hours"
    return "as named"


def _template(q: str):
    """(template, the concrete part) for a quantity whose label is a pattern."""
    for pat in LABELS:
        rx = "^" + re.escape(pat).replace(r"\{k\}", "([a-z_]+?)") + "$"
        m = re.match(rx, q)
        if m:
            return pat, m.group(1)
    return None, None


def _label(q: str, labels: dict) -> tuple[str, str | None]:
    if q in labels and "<" not in q:
        return labels[q]["label"], labels[q].get("unit")
    pat, k = _template(q)
    if pat:
        w = PART_WORDS.get(k) if pat.startswith("part.") else KIND_WORDS.get(k, k.replace("_", " "))
        stage = labels.get(pat.replace("{k}", "<kind>")) or labels.get(pat.replace("{k}", "<tech>")) or {}
        return LABELS[pat].format(w=w), stage.get("unit")
    if q in EXTRA:
        u, lab = EXTRA[q]
        return lab or labels.get(q, {}).get("label") or q, u
    if q in labels:
        return labels[q]["label"], labels[q].get("unit")
    raise KeyError(f"forward quantity {q!r} has no label")


def _meta(label: str, units: str, period: str, run_field: str, notes: list[str], ticket: str = TICKET) -> dict:
    m = {"label": label, "basis": "modelled", "provisional": False, "ticket": ticket, "run_field": run_field,
         "units": units, "period": period, "status": STATUS, "print": True}
    if units.startswith("£"):
        m["price_base"] = PRICE_BASE_LABEL
    if notes:
        m["notes"] = notes
    return m


YEAR = re.compile(r"^(19|20)\d\d$")


def _flat(prefix: str, x, out: dict) -> None:
    """Nested fields joined by dots; a map of year to value stays one key (C36); a printed pair as .low and .high."""
    if isinstance(x, dict):
        if x and all(YEAR.match(str(k)) for k in x):
            out[prefix] = x
            return
        for k, v in x.items():
            _flat(f"{prefix}.{k}", v, out)
    elif isinstance(x, list) and len(x) == 2 and all(isinstance(v, (int, float)) for v in x):
        out[f"{prefix}.low"], out[f"{prefix}.high"] = x
    else:
        out[prefix] = x


def _span(years) -> str:
    ys = sorted(years)
    return f"{ys[0]} to {ys[-1]}, by year" if len(ys) > 1 else ys[0]


def _field(years) -> str:
    ys = sorted(years)
    return f"{ys[0]}..{ys[-1]}" if len(ys) > 1 else ys[0]


def values(run: dict) -> dict:
    """C36: one key per run and quantity, its value a map of year to value, one meta."""
    DECLARED.clear()
    b = run.get("forward")
    if b is None:
        return {}
    labels = b["labels"]
    corrected = corrected_join(run)
    out: dict = {}

    def put(name, value, label, units, period, field, notes=()):
        notes = list(notes) + (_onshore_notes(name, corrected) if ".onshore_share." in name else [])
        DECLARED[name] = _meta(label, units, period, field, notes, _ticket(name))
        out[name] = value

    for name, years in b["runs"].items():
        route, case, setting = name.split(".")
        series: dict = {}
        for y, qs in years.items():
            for q, v in qs.items():
                series.setdefault(q, {})[y] = v
        for q, m in series.items():
            lab, u = _label(q, labels)
            notes = [f"An estimate: {ESTIMATES[q]}"] if q in ESTIMATES else []
            put(f"fwd.{name}.{q}", m, f"{lab}; {_run_words(route, case, setting)}", _units(q, u), _span(m),
                f"forward.runs[{name}][{_field(m)}][{q}]", notes)
        checks: dict = {}
        for y, cs in b["run_checks"][name].items():
            for c, v in cs.items():
                if not isinstance(v, (dict, list)):              # the tests' working parts are not keyed
                    checks.setdefault(c, {})[y] = v
        for c, m in checks.items():
            lab, u = _label(f"check.{c}", labels)
            put(f"fwd.{name}.check.{c}", m, f"{lab}; {_run_words(route, case, setting)}", _units(c, u), _span(m),
                f"forward.run_checks[{name}][{_field(m)}][{c}]")
        put(f"fwd.{name}.after2050.real", b["after2050"][name],
            f"The normal system's yearly cost after 2050: 2050's whole yearly cost; {_run_words(route, case, setting)}",
            "£m a year, 2024 prices", "after 2050", f"forward.after2050[{name}]")
        if name in b.get("after2050_onshore_share", {}):
            put(f"fwd.{name}.after2050.onshore_share.real", b["after2050_onshore_share"][name],
                f"The normal system's yearly cost after 2050 with the high-voltage grid on the onshore-only share: "
                f"2050's whole yearly cost on that share; {_run_words(route, case, setting)}",
                "£m a year, 2024 prices", "after 2050", f"forward.after2050_onshore_share[{name}]")
    for rs, years in b["things"].items():
        route, setting = rs.split(".")
        for p in ("all", "heat", "road", "rest"):
            m = {y: t[p] for y, t in years.items()}
            what = ("The cost of supplying the electricity the things counted buy: the normal system's whole "
                    "yearly cost at the route's demand less its cost without the things' electricity"
                    if p == "all" else f"Its share for {PART_WORDS[p]}, scaled so the three add to it")
            put(f"fwd.{rs}.things.{p}.real", m, f"{what}; {_route_setting_words(route, setting)}",
                "£m, 2024 prices", _span(m), f"forward.things[{rs}][{_field(m)}][{p}]")
    for rs, years in b.get("things_onshore_share", {}).items():
        route, setting = rs.split(".")
        for p in ("all", "heat", "road", "rest"):
            m = {y: t[p] for y, t in years.items()}
            what = ("The cost of supplying the electricity the things counted buy, with the high-voltage grid on the "
                    "onshore-only share: the normal system's whole yearly cost on that share at the route's demand "
                    "less the same without the things' electricity"
                    if p == "all" else f"Its share for {PART_WORDS[p]}, scaled so the three add to it, with the "
                                       f"high-voltage grid on the onshore-only share")
            put(f"fwd.{rs}.things.{p}.onshore_share.real", m, f"{what}; {_route_setting_words(route, setting)}",
                "£m, 2024 prices", _span(m), f"forward.things_onshore_share[{rs}][{_field(m)}][{p}]")
    flat: dict = {}
    for k, v in b.get("checks", {}).items():
        _flat(f"fwd.{k}", v, flat)
    for k, v in flat.items():
        q = k[len("fwd."):]
        top = ".".join(q.split(".")[:2])
        lab = (labels.get(q) or labels.get(top) or {}).get("label") or _check_label(q)
        period = _span(v) if isinstance(v, dict) else ("2025" if "join" in q or "2025" in q else "2026 to 2050")
        lab, unit = CHECKS_ONSHORE.get(q, (lab, None))
        if corrected is not None and q == "check.networks_base_2025.grid_onshore_share_gbp_m":
            lab = BASE_ONSHORE_CORRECTED
        put(k, v, lab, _units(q, unit), period, f"forward.checks[{q}]")
    for q, v in (corrected_power(run) or {}).items():
        put(f"fwd.{q}", v, POWER_CORRECTED[q], "£m, 2024 prices", "2025", "bills[2025].gasonly[GO1, GO1k]")
    for k, v in b.get("words", {}).items():
        put(k, v, f"Printed words: {k[len('fwd.words.'):].replace('.', ', ').replace('_', ' ')}", "text",
            "2026 to 2050", f"forward.words[{k}]")
    return out


def _run_words(route: str, case: str, setting: str) -> str:
    r = "route a" if route == "a" else "case b"
    return f"{r}, {case.replace('_', ' ')}, {setting.replace('_', ' ')}"


def _route_setting_words(route: str, setting: str) -> str:
    return f"{'route a' if route == 'a' else 'case b'}, {setting.replace('_', ' ')}"


def _check_label(q: str) -> str:
    return "Check: " + q.replace("check.", "").replace("join.", "the join, ").replace(".", ", ").replace("_", " ")
