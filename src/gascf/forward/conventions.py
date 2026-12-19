"""The series' conventions file, as the forward model reads it (forward-spec.md §9.1, §8.1; release checks R5, R6).

The copy is `reference/conventions/conventions-<version>.json`, pinned by sha256 by `register_pin.py`'s pattern: copy
the new frozen file here (from report-series `programme/conventions/versions/`), copy the series' `versions.tsv`
beside it (ruling C12: the Mac Mini and an outside reader have no report-series folder), change COPY and PIN_SHA256,
rebuild, and record it, on purpose. A new version is never picked up automatically.

Keys by name; a missing key or year stops the run ("a model never falls back to a number of its own", the
conventions README). Two families are refused before they are read (8.1): every key under `prices.desnz.carbon.`
(the carbon price path) and every `prices.desnz.<case>.electricity_*` (DESNZ's power prices, carbon included).
Every key read is recorded, so a test can show none of those was (`assert_none_refused_read`).
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
COPY = ROOT / "reference/conventions/conventions-1.0.2.json"
VERSIONS = ROOT / "reference/conventions/versions.tsv"
PIN_SHA256 = "a85e1bf0226094b07c14eb50f3829b0337224fb43846bc06f8eefb1114237cb3"

_POWER_PRICE = re.compile(r"^prices\.desnz\.[^.]+\.electricity_")


class ConventionsError(LookupError):
    pass


class RefusedKey(ConventionsError):
    pass


_state: dict = {"keys": None, "version": None, "read": set()}


def reset() -> None:
    """Forget the loaded copy and the record of keys read (a run, or a test, starts clean)."""
    _state["keys"] = None
    _state["version"] = None
    _state["read"] = set()


def _refused(key: str) -> bool:
    return key.startswith("prices.desnz.carbon.") or bool(_POWER_PRICE.match(key))


def _load() -> dict:
    if _state["keys"] is not None:
        return _state["keys"]
    b = Path(COPY).read_bytes()
    h = hashlib.sha256(b).hexdigest()
    if h != PIN_SHA256:
        raise ConventionsError(f"{COPY}: sha256 {h} is not the pinned copy {PIN_SHA256}; re-pin on purpose")
    d = json.loads(b)
    ver = d["version"]
    rows = [ln.split("\t") for ln in Path(VERSIONS).read_text(encoding="utf-8").splitlines()]
    line = [r for r in rows if r and r[0] == ver]
    if len(line) != 1 or len(line[0]) < 3 or line[0][2] != PIN_SHA256:
        raise ConventionsError(f"{VERSIONS}: no line for version {ver} with sha256 {PIN_SHA256}")
    _state["keys"], _state["version"] = d["keys"], ver
    return d["keys"]


def get(key: str, year: int | None = None):
    """The key's value, or its value for `year` when the key is a series of years. Stops on a missing key or year."""
    if _refused(key):
        raise RefusedKey(f"{key}: refused (forward-spec.md 8.1: no carbon price and no DESNZ power price)")
    keys = _load()
    if key not in keys:
        raise ConventionsError(f"conventions {_state['version']}: no key {key!r}")
    v = keys[key]["value"]
    _state["read"].add(key)
    if year is None:
        return v
    if not isinstance(v, dict):
        raise ConventionsError(f"{key}: not a series of years; asked for {year}")
    if str(year) not in v:
        raise ConventionsError(f"{key}: no year {year} (a model never falls back to a number of its own)")
    return v[str(year)]


def version() -> str:
    """The conventions version the run read, for the run file."""
    _load()
    return _state["version"]


def keys_read() -> set[str]:
    return set(_state["read"])


def assert_none_refused_read() -> None:
    """R5: fails if any refused key is in the record of keys read."""
    bad = sorted(k for k in _state["read"] if k.startswith("prices.desnz.carbon.") or _POWER_PRICE.match(k))
    if bad:
        raise RefusedKey(f"refused keys were read: {bad}")


def key_names(prefix: str) -> list[str]:
    """The names of the keys under `prefix` (no value is read, so nothing is recorded as read)."""
    return sorted(k for k in _load() if k.startswith(prefix))
