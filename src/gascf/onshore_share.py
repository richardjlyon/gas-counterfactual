"""Power stations' share of the high-voltage grid charge on the onshore network alone, by charging year: the share
taken off the normal system's grid (GO5) from v4-s47 (aios-harness#311; report-series ADR 0296).

Plain words. Power stations pay part of the high-voltage grid charge and pass it on through the price of power, so
Report No. 1 takes their part off both grids before comparing them. The real system's grid (NZ7) keeps the share of
NESO's whole charge (`grid.tnuos_gen_share_fy`). From 2010/11 that whole charge includes the cables that connect
offshore wind farms to shore, which those farms pay for through their own offshore local tariffs; the normal system
has no offshore wind. So the normal system's grid takes off power stations' share of the onshore network's charge:

    onshore(FY) = (G - O) / (T - Off)

G the generators' part, T the total the whole share is of, O the offshore local tariffs' revenue, Off the offshore
row of the total, each read from that charging year's saved NESO document. Where the whole share is the fixed 27%
(2010/11 to 2013/14) or a printed percentage (2017/18, 2021/22), G is that share times T, so the share taken off the
real grid and the one taken off the normal grid start from one number (the reader stops unless G / T is the model's
own whole share to 1e-12 in every year). To 2009/10 there was nothing offshore and the share is the whole 27%.

Four charging years print no offshore local tariffs (2010/11, 2011/12, 2018/19, 2020/21): O is NESO's own rule, read
from the saved 2016/17 Final TNUoS document ("Typically 75% of offshore revenues are recovered from offshore local
tariffs."), times that year's printed offshore figure; each such year is labelled estimated and recorded as a declared
fallback (`FALLBACK`). Choices stated: 2018/19's offshore figure is the 2022-23 Tables' history of the offshore
owners' pass-through (NESO: "National Grid's forecast of OFTO revenues at the time final tariffs were calculated"),
which every saved later table prints within £0.1m (`weak_points` checks it); 2020/21's is that year's own document's
offshore row (431.5), the two later records (443.8, 386.99) giving the share either side.

Every file is read through `forward.sources.checked` (its sha256 against its pin); every label is found exactly once
(a moved or doubled label stops the run); the workbooks by `forward.stations_share`' own exact-label reader in the
January Final column, and 2024/25 and 2025/26 by `stations_share.cells` itself.
"""
from __future__ import annotations

import re
from functools import lru_cache

from gascf import grid
from gascf.forward import stations_share as S
from gascf.forward.sources import SourceError as _SourceError
from gascf.forward.sources import checked

FIRST_FY, LAST_FY = 2010, 2025
NESO18, NESO20, XLSX = "data/raw/neso_s18b", "data/raw/neso_s20d", "data/raw/neso/tnuos"
DOCS = {
    "50676": f"{NESO18}/neso_doc_50676.txt", "50671": f"{NESO18}/neso_doc_50671.txt",
    "50181": f"{NESO18}/neso_doc_50181.txt", "50211": f"{NESO18}/neso_doc_50211.txt",
    "50276": f"{NESO20}/s20d-neso_doc_50276_Final_TNUoS_2017-18_extract.md",
    "114041": f"{NESO20}/s20d-neso_doc_114041_TNUoS_in_10_minutes_extract.md",
    "137351": f"{NESO20}/s20d-neso_doc_137351_Final_TNUoS_2019-20_extract.md",
    "163311": f"{NESO18}/neso_doc_163311.txt", "186176": f"{NESO18}/neso_doc_186176.txt",
}
TABLES = {2022: f"{XLSX}/Final_TNUoS_Tariffs_2022-23_Tables.xlsx", 2023: f"{XLSX}/Final_TNUoS_Tariffs_2023-24_Tables.xlsx"}
RULE_FILE = DOCS["50211"]
RULE = re.compile(r"Typically (\d+)% of offshore revenues are recovered from offshore local tariffs\.")
OWNERS_2018 = ("Offshore Transmission Pass-Through (B7)", "2018/19")     # in the 2022-23 Tables
FALLBACK = "tnuos-onshore-share-offshore-local-75pct"   # recorded by name (tests/test_fallbacks.py reads literals)
NUM = r"\(?\d[\d,]*(?:\.\d+)?\)?"


class SourceError(_SourceError):
    pass


def _text(rel: str) -> str:
    """The saved document, whitespace flattened, after its fingerprint check."""
    return grid._flat(checked(rel))


def _once(text: str, label: str, n: int, where: str) -> list[float]:
    """The first n numbers after `label`, which must be printed exactly once."""
    k = text.count(label)
    if k != 1:
        raise SourceError(f"{where}: {label!r} printed {k} times, not once")
    return grid._after(text, label, n)


def _row(text: str, before: str, label: str, after: str, n: int, where: str) -> list[float]:
    """The n numbers of the row `label` printed between the rows `before` and `after` (the table's own order), a
    run that must occur exactly once."""
    nums = rf"((?:{NUM} ){{{n}}})"
    rx = re.compile(rf"{re.escape(before)} (?:{NUM} ){{{n}}}{re.escape(label)} {nums}{re.escape(after)}")
    hits = rx.findall(text)
    if len(hits) != 1:
        raise SourceError(f"{where}: the row {label!r} between {before!r} and {after!r} printed {len(hits)} times, "
                          f"not once")
    return grid._nums(hits[0])


def _match(text: str, rx: str, where: str) -> re.Match:
    hits = list(re.finditer(rx, text))
    if len(hits) != 1:
        raise SourceError(f"{where}: {rx!r} printed {len(hits)} times, not once")
    return hits[0]


@lru_cache(maxsize=None)
def rule() -> dict:
    """NESO's rule for the years that print no offshore local tariffs, read from the saved document."""
    m = _match(_text(RULE_FILE), RULE.pattern, RULE_FILE)
    ratio = int(m.group(1)) / 100
    if ratio != 0.75:
        raise SourceError(f"{RULE_FILE}: the rule reads {m.group(0)!r}, not NESO's 'Typically 75% ...'")
    return {"ratio": ratio, "sentence": m.group(0), "file": RULE_FILE,
            "document": "Final TNUoS tariffs for 2016/17, January 2016"}


def _whole() -> dict[int, float]:
    return {fy: v["share"] for fy, v in grid.tnuos_gen_share_fy().items()}


def _put(out, fy, g, t, o, off, src):
    out[fy] = {"generators": float(g), "total": float(t), "offshore_local": None if o is None else float(o),
               "offshore_row": float(off), "source": src}


@lru_cache(maxsize=None)
def cells() -> dict[int, dict]:
    """{FY: {generators, total, offshore_local, offshore_row, basis, source}}, £m nominal, 2010/11 to 2025/26; the
    offshore local tariffs of the four estimated years are NESO's 75% of the printed offshore figure."""
    w, out = _whole(), {}
    d, k = _text(DOCS["50676"]), "50676"
    t3 = _once(d, "Total TNUoS revenue", 3, k)
    off3 = grid._nums(_match(d, rf"Revenues for Offshore TOs ((?:{NUM} ){{3}})", k).group(1))
    m = _match(d, r"which has fallen to £(\d+)m \(compared to an OFTO revenue of £(\d+)m\)", k)
    if float(m.group(2)) != off3[2]:
        raise SourceError("50676: the OFTO revenue in the text is not the table's")
    for i, fy in enumerate((2010, 2011, 2012)):
        _put(out, fy, w[fy] * t3[i], t3[i], float(m.group(1)) if fy == 2012 else None, off3[i], "neso-doc-50676")
    d, k = _text(DOCS["50671"]), "50671"
    t = _once(d, "TNUoS Charges", 2, k)[1]
    _put(out, 2013, w[2013] * t, t, _once(d, "Revenue from offshore local tariffs E", 2, k)[1],
         _once(d, "Existing Offshore TOs", 2, k)[1] + _once(d, "New Offshore TOs", 2, k)[1], "neso-doc-50671")
    d, k = _text(DOCS["50181"]), "50181"
    _put(out, 2014, _once(d, "G.R (£m) Revenue recovered from generation", 1, k)[0],
         _once(d, "R (£m) Total TNUoS revenue", 1, k)[0],
         _once(d, "O (£m) Revenue recovered from offshore local tariffs", 1, k)[0],
         _row(d, "Income from TNUoS", "Offshore", "Network Innovation Competition", 7, k)[0], "neso-doc-50181")
    d, k = _text(DOCS["50211"]), "50211"
    gr, tot = _once(d, "G.R Revenue recovered from generation (£m)", 2, k), _once(d, "MAR Total Revenue (£m)", 2, k)
    o = _once(d, "O Revenue recovered from offshore local tariffs (£m)", 2, k)
    off = _row(d, "Income from TNUoS", "Offshore", "Network Innovation Competition", 7, k)
    _put(out, 2015, gr[0], tot[0], o[0], off[0], "neso-doc-50211")
    _put(out, 2016, gr[1], tot[1], o[1], off[6], "neso-doc-50211")
    d, k = _text(DOCS["50276"]), "50276"
    t = _once(d, "Total to Collect from TNUoS", 6, k)[5]
    _put(out, 2017, w[2017] * t, t, _once(d, "O Revenue recovered from offshore local tariffs (£m)", 6, k)[5],
         _row(d, "Income from TNUoS", "Offshore", "Network Innovation Competition", 6, k)[5], "neso-doc-50276")
    d, k = _text(DOCS["114041"]), "114041"
    m = _match(d, r"total TO revenue to be recovered will be £([\d,]+)m\. This is recovered through generation "
                  r"tariffs totalling £([\d.,]+)m", k)
    _put(out, 2018, m.group(2).replace(",", ""), m.group(1).replace(",", ""), None,
         S.cell_at(TABLES[2022], *OWNERS_2018), "neso-doc-114041|neso-final-tnuos-2022-23-tables-t29-b7")
    d, k = _text(DOCS["137351"]), "137351"
    _put(out, 2019, _once(d, "G.MAR Revenue recovered from generation (£m)", 2, k)[1],
         _once(d, "MAR Total Revenue (£m)", 2, k)[1],
         _once(d, "O Revenue recovered from offshore local tariffs (£m)", 2, k)[1],
         _row(d, "Income from TNUoS", "Offshore", "Network Innovation Competition", 2, k)[1], "neso-doc-137351")
    d, k = _text(DOCS["163311"]), "163311"
    _put(out, 2020, _once(d, "Revenue recovered from generation (£m)", 2, k)[1], _once(d, "Total Revenue (£m)", 2, k)[1],
         None, _once(d, "Offshore (offset by IFA contribution)", 2, k)[1], "neso-doc-163311")
    d, k = _text(DOCS["186176"]), "186176"
    t = _once(d, "MAR Total Revenue (£m)", 4, k)[3]
    _put(out, 2021, w[2021] * t, t, _once(d, "O Revenue recovered from offshore local tariffs (£m)", 4, k)[3],
         _once(d, "Offshore Transmission Revenue (OFTOt) and", 4, k)[3], "neso-doc-186176")
    for fy, rel in TABLES.items():
        _put(out, fy, *(S.cell_at(rel, S.LABELS[x], S.FINAL)
                        for x in ("generators", "total", "offshore_local", "offshore_row")),
             f"neso-final-tnuos-{fy}-{(fy + 1) % 100:02d}-tables")
    for fy in (2024, 2025):
        c = S.cells(fy)
        _put(out, fy, c["generators"], c["total"], c["offshore_local"], c["offshore_row"],
             f"neso-final-tnuos-{fy}-{(fy + 1) % 100:02d}-tables")
    r = rule()["ratio"]
    for fy, v in out.items():
        v["basis"] = "estimated" if v["offshore_local"] is None else "measured"
        if v["offshore_local"] is None:
            v["offshore_local"] = r * v["offshore_row"]
        if abs(v["generators"] / v["total"] - w[fy]) > 1e-12:
            raise ValueError(f"FY{fy}: G/T {v['generators'] / v['total']!r} is not the model's whole share {w[fy]!r}")
    return dict(sorted(out.items()))


def estimated_fy() -> set[int]:
    """The charging years whose offshore local tariffs are NESO's 75% rule, not printed."""
    return {fy for fy, v in cells().items() if v["basis"] == "estimated"}


@lru_cache(maxsize=None)
def share_fy() -> dict[int, float]:
    """{FY: share} power stations' share of the onshore network's charge, 2001/02 to 2025/26 (to 2009/10 the whole
    27%: nothing offshore)."""
    w = _whole()
    out = {fy: w[fy] for fy in range(2001, FIRST_FY)}
    for fy, v in cells().items():
        out[fy] = (v["generators"] - v["offshore_local"]) / (v["total"] - v["offshore_row"])
    return out


def share_cy(years=grid.YEARS) -> dict[int, float]:
    """The onshore-only share by calendar year (a quarter of the charging year before, three quarters of its own)."""
    return grid.fy_to_cy(share_fy(), years)


RECORDS_2018_WITHIN = 0.1                 # £m: 2018/19's later records agree within this
OWNERS_HISTORY_FY = range(2014, 2022)      # doc 186176's Table 28: the offshore owners' pass-through, 2014/15 on


def owners_history() -> dict[int, float]:
    """{FY: £m} the offshore owners' pass-through (B7) for 2014/15 to 2021/22 as the 2021/22 document's Table 28
    prints it ("Figures for historic years represent National Grid's forecast of OFTO revenues at the time final
    tariffs were calculated"), under its printed header of the eight years."""
    d, k = _text(DOCS["186176"]), "186176"
    _match(d, r"Regulatory Year 2014/15 2015/16 2016/17 2017/18 2018/19 2019/20 2020/21 2021/22 Notes", k)
    vals = _once(d, "Offshore Transmission Pass-Through (B7)", len(OWNERS_HISTORY_FY), k)
    return dict(zip(OWNERS_HISTORY_FY, vals))


def owners_revenue(fy: int) -> float:
    """The offshore owners' pass-through for a charging year: 2014/15 to 2021/22 from the 2021/22 document's
    history, later years from that year's own workbook."""
    if fy in OWNERS_HISTORY_FY:
        return owners_history()[fy]
    if fy in TABLES:
        return S.cell_at(TABLES[fy], OWNERS_2018[0], f"{fy}/{(fy + 1) % 100:02d}")
    return S.cells(fy)["offshore_owners"]


def owners_gap() -> dict[int, float]:
    """{FY: £m} the offshore row less the offshore owners' own revenue, in each charging year that prints offshore
    local tariffs and has a saved record of the owners' revenue (2014/15 on): the interconnectors' term the row
    carries. 2012/13 and 2013/14 print the owners' revenue alone as their offshore row."""
    return {fy: v["offshore_row"] - owners_revenue(fy) for fy, v in cells().items()
            if v["basis"] == "measured" and fy >= OWNERS_HISTORY_FY[0]}


def share_at_ratio(fy: int, ratio: float) -> float:
    """The charging year's onshore-only share with offshore local tariffs taken as `ratio` of its offshore row."""
    v = cells()[fy]
    return (v["generators"] - ratio * v["offshore_row"]) / (v["total"] - v["offshore_row"])


@lru_cache(maxsize=None)
def weak_points() -> dict:
    """The cells' choices with another printed cell, each year's share on that other cell (charging year shares):
    (a) 2021/22 on NESO's printed generators' revenue (G.R, January Final) in place of the printed 23.3% x the total;
    (c) 2020/21 on the two later records of the offshore owners' pass-through (the 2021/22 document's Table 28, the
    2022-23 Tables' history) in place of its own document's offshore row. (b), 2018/19's offshore figure: every saved
    later table that prints the year prints it within £0.1m (the 2021/22 document's 317.9, the two later workbooks'
    317.969...; checked here: the reader stops otherwise)."""
    c, r = cells(), rule()["ratio"]
    g21 = _once(_text(DOCS["186176"]), "Revenue recovered from generation including G.R", 4, "186176")[3]
    v = c[2021]
    a = (g21 - v["offshore_local"]) / (v["total"] - v["offshore_row"])
    off20 = S.cell_at(TABLES[2022], OWNERS_2018[0], "2020/21")
    off20_low = owners_history()[2020]
    v = c[2020]
    b = (v["generators"] - r * off20) / (v["total"] - off20)
    b_low = (v["generators"] - r * off20_low) / (v["total"] - off20_low)
    recs = [owners_history()[2018], S.cell_at(TABLES[2022], *OWNERS_2018), S.cell_at(TABLES[2023], *OWNERS_2018)]
    if max(recs) - min(recs) >= RECORDS_2018_WITHIN:
        raise SourceError(f"2018/19's offshore owners' revenue is printed {recs} in the later tables, not within "
                          f"£{RECORDS_2018_WITHIN}m")
    s = share_fy()
    return {"printed_generators_2021": {"fy": 2021, "share": a, "used": s[2021], "cell_gbp_m": g21},
            "later_offshore_history_2020": {"fy": 2020, "share": b, "used": s[2020], "cell_gbp_m": off20},
            "later_offshore_history_low_2020": {"fy": 2020, "share": b_low, "used": s[2020], "cell_gbp_m": off20_low},
            "offshore_2018_records": recs}


def record_fallbacks() -> None:
    """Each estimated charging year as one use of the declared fallback, sized by the £m of offshore local tariffs
    it supplies."""
    from gascf import fallbacks as fb
    for fy, v in cells().items():
        if v["basis"] == "estimated":
            fb.record("tnuos-onshore-share-offshore-local-75pct", fy, v["offshore_local"], "£m nominal (FY)",
                      f"75% of the printed offshore figure, {v['offshore_row']:.1f}")


def source_files() -> list[str]:
    """Every saved file this reader opens (the two later workbooks through `stations_share`)."""
    return [*DOCS.values(), *TABLES.values()]


def clear() -> None:
    """Tests only: forget the cached reads."""
    for f in (rule, cells, share_fy, weak_points):
        f.cache_clear()
    S.cells.cache_clear()
