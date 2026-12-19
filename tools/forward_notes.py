"""The forward model's release notes, made from the figures file so no figure in them is typed (lessons log 8).

    python -m tools.forward_notes <run.json>

The notes' text is `tools/forward_notes_template.md`; each figure is a placeholder `{{expr|fmt}}`: `expr` is a key,
`key@year` for one year of a series, or keys joined by ` + ` and ` - `; `fmt` a Python format spec, or `%1` for a
share shown as a percentage to one place. The command writes the notes into `CHANGELOG.md` between the markers
below (the release's notes live in its CHANGELOG entry, as v4-s44's did: from v4-s46 the newest entry's, the earlier
entries' staying as released); `tests/test_fwd_release_checks.py` holds the entry equal to the template rendered from the
current run file's figures.
"""
from __future__ import annotations

import json
import re
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = ROOT / "tools/forward_notes_template.md"
CHANGELOG = ROOT / "CHANGELOG.md"
START, END = "<!-- v4-s47 notes: made by tools/forward_notes.py, do not edit by hand -->", "<!-- v4-s47 notes end -->"
_PH = re.compile(r"\{\{([^{}]+)\|([^|{}]+)\}\}")


def _value(term: str, keys: dict) -> float:
    k, _, y = term.strip().partition("@")
    if k not in keys:
        raise KeyError(f"the notes name {k!r}, which the figures do not hold")
    v = keys[k]["value"]
    return v[y] if y else v


def _eval(expr: str, keys: dict) -> float:
    parts = re.split(r"\s+([+-])\s+", expr.strip())
    total = _value(parts[0], keys)
    for op, term in zip(parts[1::2], parts[2::2]):
        total = total + _value(term, keys) if op == "+" else total - _value(term, keys)
    return total


def render(template: str, keys: dict) -> str:
    def one(m):
        v, fmt = _eval(m.group(1), keys), m.group(2)
        if fmt == "%1":
            return f"{v * 100:.1f}%"
        if fmt.startswith("+£"):                       # a signed sum of money: +£1.0 or -£1.0
            return ("-" if v < 0 else "+") + "£" + format(abs(v), fmt[2:])
        return format(v, fmt)
    return _PH.sub(one, template)


def figures_keys(run_path: Path) -> dict:
    from tools import figures as F
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "figures.json"
        F.write(Path(run_path), out, release=False, commit="0" * 40)
        return json.loads(out.read_text())["keys"]


def notes(keys: dict) -> str:
    return render(TEMPLATE.read_text(), keys)


def section(text: str) -> str:
    i, j = text.index(START) + len(START), text.index(END)
    return text[i:j].strip("\n")


def main(argv=None) -> int:
    run = Path((argv or sys.argv[1:])[0])
    text = CHANGELOG.read_text()
    new = text[:text.index(START) + len(START)] + "\n" + notes(figures_keys(run)) + "\n" + text[text.index(END):]
    CHANGELOG.write_text(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())
