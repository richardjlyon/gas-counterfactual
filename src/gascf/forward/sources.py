"""The forward model's saved sources, each checked against its sha256 in `data/FETCH.tsv` when read; a file of
Report No. 1's that the forward model reads (EGC 2025 Annex A) against No. 1's own pin, its source register
`data/raw/SHA256SUMS` (A-S11), since FETCH.tsv holds no row for it.

A file whose bytes are not the ones FETCH.tsv records stops the run: a source changed at the publisher is fetched
again on purpose (`fetch_data.py`), never picked up silently.
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
FETCH = ROOT / "data/FETCH.tsv"
NO1_SUMS = ROOT / "data/raw/SHA256SUMS"


class SourceError(LookupError):
    pass


@lru_cache(maxsize=None)
def _fetch_rows() -> dict[str, str]:
    out = {}
    for ln in FETCH.read_text(encoding="utf-8").splitlines():
        if ln and not ln.startswith("#"):
            parts = ln.split("\t")
            out[parts[0]] = parts[1]
    return out


@lru_cache(maxsize=None)
def _no1_rows() -> dict[str, str]:
    """Report No. 1's source register: `<sha256>  ./<path under data/raw>`, keyed by the path from the root."""
    out = {}
    for ln in NO1_SUMS.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            h, path = ln.split(None, 1)
            out["data/raw/" + path.strip().removeprefix("./")] = h
    return out


def pinned_sha256(rel: str) -> str:
    """`rel`'s sha256: FETCH.tsv's row, or for a file of Report No. 1's with none, No. 1's own register's."""
    want = _fetch_rows().get(rel) or _no1_rows().get(rel)
    if want is None:
        raise SourceError(f"{rel}: no row in data/FETCH.tsv nor in data/raw/SHA256SUMS")
    return want


def checked(rel: str) -> Path:
    """The path of the saved source `rel` (relative to the project root), after checking its sha256 against its pin
    (`pinned_sha256`)."""
    want = pinned_sha256(rel)
    p = ROOT / rel
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    if h != want:
        raise SourceError(f"{rel}: sha256 {h} is not its pin {want}")
    return p
