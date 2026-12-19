"""Money in the forward model: each other basis restated to 2024 prices by CPIH (forward-spec.md §1.2, §9.2, B3).

One function per rule, each following its rule key's own sentence in the conventions file (1.0.2):

- `deflator.rule_other_bases`: "A yearly figure stated in another body's real prices is turned back into cash by that
  body's own deflator path, then restated in 2024 prices by CPIH." DESNZ's paths and EGC 2025 are "real 2024 prices"
  by the GDP deflator (Annex M note 15); the deflator path is Annex M's own growth row,
  `prices.desnz.reference.gdp_deflator_growth` ("the same in every fossil price case", Annex M note 6; the low and
  high rows are equal to it in 1.0.2). The CCC's prices are tied to the same path by its method's footnote
  ("consistent with the reference scenario presented in Annex M").
- CPIH: `deflator.cpih` (outturn) then `deflator.cpih_forecast`; `deflator.rule_after_forecast`: "After 2031 CPIH and
  CPI each rise every year at the growth of the GDP deflator in DESNZ's Annex M, and after 2050 at Annex M's growth
  for 2050." The forecast's last year is read from the key, not typed.
- `exchange.rule`: "A figure in US dollars stated in the prices of one year is restated to 2024 dollars by the
  United States GDP price index (deflator.us_gdp), then turned into pounds at the Bank of England's average rate for
  2024 (exchange.usd_per_gbp)."
- Coal (§9.2): Annex M's $/tonne in 2024 prices by the GDP deflator, into pounds at `exchange.usd_per_gbp[2024]`, then
  the GDP-deflator-to-CPIH step. The tonnes-to-energy step is stage 2's.
- v4-s43's lines (1.2): cash of 2025, restated by No. 1's own CPIH (`gascf.deflator_cpih`), not the conventions file's.

Ruling C23 (for stage 3): BEIS 2020's "2018 prices" are restated by the department's own GDP deflator path, Annex M's
reference growth row, through `other_body_real_to_cpih(value, year, price_year=2018)`, labelled an assumption; stage 3
first reads EGC 2020's own words on its price base.

Every value is read at the moment of use from the pinned copy; nothing here holds a number of its own.
"""
from __future__ import annotations

from gascf import deflator_cpih
from gascf.forward import conventions as C

GROWTH = "prices.desnz.reference.gdp_deflator_growth"
CPIH = "deflator.cpih"
CPIH_FORECAST = "deflator.cpih_forecast"
# The price year DESNZ prints its paths and EGC 2025 in: "(2024 prices)" in each Annex M key's unit; EGC 2025, "All
# cost estimates are in 2024 real values" (pdf p. 10). A property of the source, like a row label.
DESNZ_PRICE_YEAR = 2024


def _base_year() -> int:
    return C.get("price_base.year")


def _growth(t: int) -> float:
    """Annex M's GDP deflator growth in year t on t-1; after its last year, its last year's (rule_after_forecast)."""
    path = C.get(GROWTH)
    last = max(int(y) for y in path)
    return C.get(GROWTH, min(t, last))


def gdp_ratio(year: int, price_year: int) -> float:
    """Annex M's GDP deflator in `year` over its level in `price_year`: a real figure of `price_year` to cash."""
    r = 1.0
    if year >= price_year:
        for t in range(price_year + 1, year + 1):
            r *= 1 + _growth(t)
    else:
        for t in range(year + 1, price_year + 1):
            r /= 1 + _growth(t)
    return r


def cpih(year: int) -> float:
    """CPIH, 2015 = 100: outturn, then the OBR's forecast, then Annex M's GDP deflator growth (rule_after_forecast)."""
    outturn = C.get(CPIH)
    if str(year) in outturn:
        return C.get(CPIH, year)
    last_out = max(int(y) for y in outturn)
    if year < last_out:
        return C.get(CPIH, year)                       # stops: a year before the outturn's first
    forecast = C.get(CPIH_FORECAST)
    last_fc = max(int(y) for y in forecast)
    if year <= last_fc:
        return C.get(CPIH_FORECAST, year)
    v = C.get(CPIH_FORECAST, last_fc)
    for t in range(last_fc + 1, year + 1):
        v *= 1 + _growth(t)
    return v


def other_body_real_to_cpih(value: float, year: int, price_year: int) -> float:
    """A yearly figure for `year` in another body's real prices of `price_year` by the GDP deflator (Annex M's path),
    to 2024 prices by CPIH: back to cash of `year`, then by CPIH (deflator.rule_other_bases)."""
    return value * gdp_ratio(year, price_year) * cpih(_base_year()) / cpih(year)


def desnz_real_to_cpih(value: float, year: int) -> float:
    """A yearly figure for `year` in DESNZ's real 2024 prices (GDP deflator: Annex M, EGC 2025) to 2024 CPIH prices."""
    return other_body_real_to_cpih(value, year, price_year=DESNZ_PRICE_YEAR)


def coal_usd_2024_to_gbp_cpih(value_usd: float, year: int) -> float:
    """Annex M's coal price for `year`, US dollars in 2024 prices by the GDP deflator, to pounds in 2024 CPIH prices:
    at exchange.usd_per_gbp[2024], then desnz_real_to_cpih. Per tonne in, per tonne out."""
    return desnz_real_to_cpih(value_usd / C.get("exchange.usd_per_gbp", _base_year()), year)


def usd_of_year_to_gbp_2024(value_usd: float, price_year: int) -> float:
    """US dollars in the prices of `price_year` to pounds in 2024 prices (exchange.rule):
    × us_gdp[2024] / us_gdp[price_year] / usd_per_gbp[2024]."""
    b = _base_year()
    return value_usd * C.get("deflator.us_gdp", b) / C.get("deflator.us_gdp", price_year) / C.get(
        "exchange.usd_per_gbp", b)


def s43_cash_2025_to_2024(value: float) -> float:
    """A v4-s43 line in cash of 2025 (`national_gbp_m_nominal`) to 2024 prices by No. 1's own CPIH (1.2)."""
    idx = deflator_cpih.cpih()
    return value * idx[2024] / idx[2025]
