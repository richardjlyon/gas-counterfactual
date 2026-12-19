---
date: 2026-12-18
status: v4-s48 authoritative specification (supersedes draft 4 of 2026-10-11; closes M1-14)
supersedes: spec.md draft 4 (2026-10-11)
authority: Pre-Crisis Remediation Rulings D1-D4 (v4-s48) and prior binding decisions through v4-s47
---

# Gas counterfactual engine: authoritative specification (`v4-s48`, "Reliable Britain")

> **Current Engine Summary (`v4-s48`, 18 December 2026):**
> This engine compares **Net-Zero Britain** (actual GB electricity system, 2002–2024 full + 2025 provisional) against **Reliable Britain** (`fleet="like_for_like"`, GB households ONS LFS England + Wales + Scotland, CPIH L522 real 2024 £ in `figures.json` / 2025 £ in run JSON). Key live rules superseding draft 4:
> - **Bill lines:** `NZ1` (with `NZ1c` split into `NZ1c_tax` + `NZ1c_price`, and exact EU ETS / UK ETS / CPS breakdown), `NZ2` (RO scaled to GB via Ofgem's GB/UK ROC obligation share `~98.84%` + GB RO mutualisation, less 2001 FFL to 2019), `NZ3` (FiT levelisation), `NZ4` + `NZ4b` (CfD wind/solar/other + biomass), `NZ5` (Capacity Market extra over Reliable Britain's notional CM, including kept coal whenever GO1 pays £0 fixed cost), `NZ6` (BSUoS ex-generators' share), `NZ7` (TNUoS ex-generators' share), `NZ8` (CCL above 2001 CPIH rate less GB LEC exemption with no double GB scaling), `NZ10` (energy-saving obligations less 2001 EESoP), `NZ11` / `GO7` (5% domestic VAT on households' share); `NZ9` (HMRC EGL, CY2023–24 £2.215bn) is excluded from retail bills and included explicitly in the wider-economy tax-excluded reconciliation (`5bB` / `welfare_net_tax_2002_24_gbp_bn`).
> - **Like-for-like fossil fleet (`GO1` & `GO1k`):** Actual fossil plant + legitimately kept coal/gas with symmetric EU IED 1,500-hr NOx caps including Drax 1–4 and Lynemouth (`coal_lf="dukes_max+ied_route_1500+existing"`), realistic seasonal CCGT maintenance availability (`80%` Apr–Sep, `88%` Oct–Mar), and 3 vintage CCGT heat-rate tranches (H/F/E class preserving DUKES fleet harmonic-mean efficiency).
> - **Merit-order uplift (D1):** Includes removed baseload biomass GW (`BIOMASS` + pre-2017 `OTHER`) alongside wind and solar; Shao et al. (2022) nominal 2009–2020 slopes are CPIH-indexed outside 2009–2020 (`moe_shao_cpih_index=True`); May 2021–Dec 2023 uses M9 direct outturn coefficients (`m9_direct_mayon`).
> - **Half-hourly pricing conservation (M1-04):** Elexon MID half-hourly shaping (`mid_shape`, `both`) from 12 Sep 2016 SP32 applies symmetrically to `NZ1`, `GO1` (actual + extra), `GO1k` (signed `SignedMonthSums`), and `station_load`.
> - **Carbon & EU interconnectors (D3):** Carbon removed at marginal plant intensity from 2009 (`M7 = merit`); EU carbon is retained inside `GO1k` net EU interconnector imports (`go1k_import_carbon="keep_eu"`). A co-equal `uk_unilateral_policy` scenario (retaining EU ETS 2005–2020 in both worlds) is exported alongside central.
> - **Generators' net-zero charge (M1-05) & Grid (v4-s47):** `GO5` removes power stations' onshore-only TNUoS share (`go5_stations_share="onshore_only"`). `gen_nz_charge="bsuos_only"` deducts volumetric pre-April-2023 generator BSUoS only from Reliable Britain's market price (excluding locational Scottish/offshore wind TNUoS).
> - **Whole GB Energy Bill (D2) & Ranges (D4):** Gross non-power gas heating/industrial bills (with 2002–03 net clamp, 2025p `!= 0` fix, and 2022–23 LNG-bottleneck `e=0.169` sensitivity) are paired with electricity in `whole_energy_bill_*` headline keys. `SWITCHES` includes `krichene_lr_1974` (`e=0.27`), `closures="actual"`, and `gen_nz_charge="none"`, alongside a true joint `Combined Scenario Range` (`headline_combined_low_gbp_bn`, `headline_combined_high_gbp_bn`) and households' own-bill renewables net cost (`dup_c_own_bills_per_household_gbp`).

## 0. How to read this (historical draft 4 reference below)

Section 1 states the question. Sections 2–9 define every number the engine makes. Section
10 is the bridge to the Subsidy Clock. Sections 11–13 are ranges, tests and outputs.
Section 14 says which code is kept, extended, new or retired. Section 15 lists the
decisions Richard must take; until he takes them, the engine is built with the
recommended option and the other options as switches. Section 16 lists what is still
to source. Every figure quoted below carries its file (paths relative to this repo unless
stated); none is a result of the engine, and **no headline is computed here** (that is
step 3).

Basis tags, used on every line and every year: **measured** (read from a primary
publication for that year), **modelled** (computed by the engine from measured inputs by a
stated rule), **estimated** (a stated assumption or a figure carried from another year or
place). A line's tag is the weakest tag of its inputs in that year.

## 1. The question and the headline

**Question (brief §1–2).** What would electricity have cost Britain each year since 2002
if it had one power system, built on gas, with no net-zero costs of any kind, set against
what the real net-zero Britain paid?

**The two bills.** For each calendar year *y* from 2002 to the latest full year:

- **Net-zero Britain (actual):** Britain's whole electricity cost as it was.
- **Gas-only Britain (simulated):** the same Britain, the same demand, the same nuclear
  stations, interconnectors and pumped storage, with every other generator replaced by a
  gas fleet priced from scratch, and no net-zero cost of any kind.

Both are **national £ (whole-Britain cost), divided by households**, worded "the cost to
Britain per household" (brief §3, §3a). One extra field on the net-zero side, "of which
on your own household bill" (§9.3).

**Headline (brief §4.1):** for the headline year, `gap_per_household = (NZ_total −
GO_total) / households` and `gap_national_bn = NZ_total − GO_total`, in the headline
year's money (CPIH, §8.2). Never a ratio of the two bills. The history chart plots both
bills per household for every year 2002 to the latest full year.

"Net zero" is defined once, on the page (brief §1; review A10): the climate-policy
programme since 2002 — renewables subsidies (RO from April 2002, FiT, CfD), carbon pricing
(CCL, EU ETS, CPS, UK ETS), the grid and balancing built for wind and solar, and the
backup they need. The gas-only world keeps what Britain had anyway: its nuclear stations,
interconnectors and pumped storage.

## 2. Geography, years, money, households

| Rule | Engine choice | Why |
|---|---|---|
| Year | **Calendar year** (Jan–Dec) for every line and the chart. | Matches the Subsidy Clock's chart and the brief's "2002 to now"; prices, carbon, CfD, CCL, demand and households are published by calendar year or month. |
| Financial-year series (RO, FiT, TNUoS, BSUoS, EGL, Ofgem allowances; April–March) | Converted to calendar years by **time weighting**: `CY(y) = 0.25 × FY(y−1/y) + 0.75 × FY(y/y+1)`. Monthly series are summed by month instead wherever monthly data exist (CfD, CM, BSUoS half-hourly, constraints daily). | Weighting by months is the only rule that does not move money between years. The Clock keys a financial year to its start year (`indirect_annual.yaml` header: "attributed to the calendar year in which the period starts"); the difference is a named bridge row (§10). |
| Capacity Market delivery years (Oct–Sep) | Summed from LCCC monthly rows to calendar years. | Monthly data exist (`lccc/s18c-capacity_obligation_by_auction.csv`). |
| Latest full year | The latest calendar year in which **every** line is measured or modelled from that year's own data. On today's data that is **2024**; 2025 is published as **provisional** (§15, decision 7e). | RO SY24 (2025-26) and FiT SY16 are not yet published (`s18c` GAPS 1); a CY2025 row would carry 0.75 of an unpublished year. |
| Geography | Costs are **GB** where the source is GB (wholesale, NESO, LCCC, Ofgem networks), **UK** where the source is only UK (RO, CCL, EGL, DUKES capacity, QEP gas price). Each line carries a `geo` tag. | HMRC: "It is not possible to provide any regional breakdown" (`s18a` L2). |
| Households | **UK households, ONS Labour Force Survey**, *Families and households in the UK: 2025*, Table 5, "All households", year-matched (2002 24,792k … 2024 28,609k; 2025 29,003k). File `data/raw/ons_households/s18c-familiesandhouseholdsuk2025.xlsx`. | The only single consistent series 2002–2025 (`s18c`); the Clock's denominator is UK too (`subsidy-clock/reference/context.yaml`: 29.0m, ONS 2025). GB costs over UK households understate per-household cost by about 2.7% (NI ≈ 0.73–0.79m households, `s18c` row "GB households"); the page says so (review A11). |
| Money | **ONS CPIH, annual average (series L522), rebased to the headline year** (2024 = 100 while 2024 is the headline year). Both nominal and real are exported. | One inflation measure for both sites (brief §3 rules); the Clock uses CPIH (`subsidy-clock/reference/deflators.yaml`, 2002 75.7 … 2024 132.9). Retires the HMT GDP deflator in `deflator.py` (decision 7g). |
| Regulatory price bases | Ofgem price-control figures stated "in 1999/2000 prices", "2002/03 prices", "2004/05 prices" are restated to nominal with **RPI** (the index the price controls used), then carried with CPIH. | Restating an RPI-based allowance with CPIH would misstate the nominal figure. RPI (ONS CHAW) is to source (§16). |

## 3. The two bills, line by line

Notation: *V(y)* = GB electricity volume (TWh) the wholesale and fleet lines are applied
to (§5.1); *H(y)* = households; `cpih(y)` = index. All £ are national, nominal, calendar
year, unless stated. "File" paths are under `data/raw/`.

### 3.1 Net-zero Britain (actual)

| ID | Line | Formula | Input series and file | Basis | Years | Gaps and fill |
|---|---|---|---|---|---|---|
| NZ1 | **Power: wholesale energy** | Σ months `P_elec(m) × V(m)` | Ofgem Wholesale Market Indicators, day-ahead baseload monthly, `ofgem/s18a-WMI_elec_dayahead_monthly_n9WSDfgxc.js` (Jun 2010 →); Elexon MID APX half-hourly `elexon/MID_APX_*.csv` (2018 →, cross-check only); *V*: §5.1 | measured from Jun 2010; **modelled** before | 2002–latest | **No primary series Jan 2002 – May 2010** (`s18a` E3). Fill per decision 1 (§15). |
| NZ1c | of which **carbon in the wholesale price** (waterfall step, not an extra line) | Σ months `C_marg(m) × V(m)`, `C_marg = (allowance £/t + CPS £/t) × 0.18194 t/MWh_gas ÷ η_marg(y)` | `carbon.py` (EUA/UKA, CPS), EEA EUA 2005–2020 `eea/s18a-…data-package.zip`, BoE €/£ `boe/s18a-XUDLERS_XUAAERS_2004-2026.csv`; η_marg = DUKES 5.10.C CCGT fleet efficiency for *y* | modelled | 2005–latest (zero 2002–04: no carbon market) | Jan–Apr 2021: decision 3. 2005–11 EUA rests on an EEA figure of unstated origin (`s18a` C1): tag estimated, cross-check DEHSt 2008–11 (§16). |
| NZ2 | **Renewables Obligation** | Σ obligation years `ROCs presented × worth of a ROC to a supplier`, time-weighted to CY | Ofgem RO annual reports: 2005-06 (`ofgem_ro_fit/s18c-RO_annual_report_2005-06.pdf`, SY1–4), 2009-10 (`s18c-RO_annual_report_2009-10.pdf`, SY5–8), SY23 (`RO_annual_report_SY23.pdf`, Fig A4.1, SY9–23) | measured | Apr 2002 – Mar 2025 | SY24 (2025-26) not published: provisional 2025 row uses Ofgem's 2025-26 obligation level × buy-out price (ex ante), tagged estimated. |
| NZ3 | **Feed-in tariffs** | Ofgem FIT scheme value by scheme year, time-weighted | `ofgem_ro_fit/FIT_annual_report_SY15.pdf`, Fig 3.3 | measured | Apr 2010 – Mar 2025; 0 before (scheme began 1 Apr 2010) | SY16 as NZ2. Fig 3.3 labels read from a chart text layer: test against levelisation notices 2015-16 to 2022-23 (held). |
| NZ4 | **Contracts for Difference** | Σ `CFD_Payments_GBP` by settlement month | LCCC "Actual CfD Generation and avoided GHG emissions", `lccc/actual_cfd_generation.csv` | measured | 2016 → (0 before) | None. Negative in 2022 (generators paid back): kept as published. Nuclear CfD (Hinkley, none paid yet) kept in, flagged. |
| NZ5 | **Backup: Capacity Market extra over the gas fleet's own backup** | `max(0, CM_paid(y) − price(y) × GW_notCM(y))`; see §5.4 (s32) | LCCC "Capacity Obligation by Auction", `lccc/s18c-capacity_obligation_by_auction.csv`; `capacity_cm.py` (ECR 2026, Ofgem CM annual report 2025/26) | modelled | Oct 2016 → (0 before) | Rule per decision 7c. |
| NZ6 | **Running the grid (balancing)** | Actual BSUoS total, one basis for every year (decision 5) | `neso_s18b/bsuos_charges/*.csv` (FY2016/17 →), NESO 2025 Annual Balancing Costs workbook `neso/NESO_2025_Annual_Balancing_Costs_Data_Workbook.xlsx` (FY2018/19 →), NAO 2014 (`nao_s18b/Electricity-Balancing-Services.pdf`: 2005-06 £642m, 2013-14 £1,002m), Ofgem Transmission Annual Reports 2008-09/2009-10 (`ofgem_s18b/`), MBSS March issues (`neso_s18b/neso_doc_*.pdf`) | measured where held | 2002–latest | FY2006/07, 2010/11–2012/13, 2014/15–2015/16 to source (MBSS March issues, `s18b` GAP 6). 2002–05: §7.2. Constraint payments are **inside** BSUoS; never added again. |
| NZ7 | **High-voltage grid** | GB transmission revenue (TNUoS, incl. offshore OFTO pass-through) | `neso_s18b/neso_doc_*.pdf` (TNUoS revenue to collect, 2010/11–2016/17, 2020/21–21/22), `neso/tnuos/*` (2022/23 →), Ofgem Transmission Annual Reports (TO outturn 2007/08–2009/10), TPCR4 FP Table 2.1 (2006/07), §7.1 for 2002–05 | measured / modelled | 2002–latest | 2005/06, 2017/18–2019/20 to source (`s18b` GAPS 3–4); until found, interpolate between the neighbouring measured years in real terms, tagged estimated. **OFTO is not added separately** (review A11: TNUoS already carries OFTO). |
| NZ8 | **Climate Change Levy, electricity share** | HMRC electricity main-rate declarations, CY | HMRC Environmental Taxes Bulletin, Mar 2026, Table 1b, `hmrc/s18a-envtax_bulletin_tables_2026-03-31.ods` | measured | 2002–2024 (2025 provisional) | 2025 HMRC row is provisional and out of line (`s18a` GAP 5): flag. **CPS receipts are not here**: CPS is inside NZ1c (§6). |
| NZ9 | **Costs moved onto taxes, net of the Electricity Generator Levy** | `Σ transfers(y) − EGL(y)` | Government Electricity Rebate (`govuk/s18c-DECC_Annual_Report_2014-15.pdf`: 2014-15 £306.6m; 2015-16 provision £313m); EPG green-levy transfer Oct 2022–Mar 2024 (mechanism `govuk/s18c-BEIS_in_the_Growth_Plan_2022.html`); RO to Exchequer from Apr 2026 (`govuk/RO_to_Exchequer_EM_uksi_2026_452.pdf`); EGL `hmrc/s18c-HMRC_NS_Table_Sep2026.ods` (2023-24 £1,473m, 2024-25 £749m, 2025-26 £41m) | mixed | 2014–16, 2022–24, 2026 →; EGL 2023 → | **Double-count rule (decision 7d):** a transfer is added here only if the cost it moved is not already in NZ2–NZ7 at full value. RO, FiT and CfD are counted at full scheme value whoever pays, so the EPG and RO-to-Exchequer transfers add **zero** here (they change only "of which on your bill", §9.3). The Government Electricity Rebate paid suppliers to cut bills that already carried full RO/FiT, so it is **zero** here too. What remains is the EGL, **subtracted**. EGL is cash receipts by FY: re-time to the liability period (from 1 Jan 2023) using `Receipts_Monthly` in the same file. |
| S1 | **Same in both:** local wires (DUoS), supplier operating costs, Warm Home Discount, AAHEDC, metering, VAT on the same-in-both block | `S(y) = S_same(y)` in both bills | to source: DESNZ/Ofgem; see note | measured or estimated | 2002–latest | It cancels in the gap, so it never moves the headline. It sets the **height** of both bills on the chart. Decision 7i: either show it (needs a sourced national series 2002–) or show both bills as "the part net zero touches" with a footnote. |

### 3.2 Gas-only Britain (simulated)

| ID | Line | Formula | Input series and file | Basis | Years | Gaps and fill |
|---|---|---|---|---|---|---|
| GO1 | **Power: the gas fleet** | `Fixed(y) + Fuel(y) + VOM(y) + Transport(y)`, §4 | Residual demand (§4.1), cost editions (§4.3), gas price (§4.4), `fleetb.py`, `plant.py`, `capacity.py`, `gastransport.py` | modelled | 2002–latest | None structural; ranges in §11. |
| GO1k | **Kept generation, priced as in the actual world** | Σ months `P_kept(m) × (nuclear + net imports + pumped-storage output)(m)` | as NZ1 for price; volumes §4.1 | modelled | 2002–latest | Decision 7a. |
| GO2 | Backup payments | 0 (inside GO1: spare plant at NESO's de-rated margin, `capacity.py`) | — | modelled | — | — |
| GO3 | Carbon | 0 | — | — | — | Brief §3: "No carbon price." |
| GO4 | **Running the grid (balancing)** | `B_energy0 × gasidx(y) + B_services0 × cpih(y)/cpih(base)` | §7.2 | modelled | 2002–latest | Split share per decision 5. |
| GO5 | **High-voltage grid** | `G0 × cpih(y)/cpih(base) + R(y)` (renewal allowance, a range) | §7.1, §7.3 | modelled | 2002–latest | — |
| GO6 | CCL, subsidies, taxes, EGL | 0 | — | — | — | Brief §3 rules. |
| S1 | Same in both | identical to net-zero S1 | — | — | — | — |

`NZ_total(y) = NZ1 + NZ2 + NZ3 + NZ4 + NZ5 + NZ6 + NZ7 + NZ8 + NZ9 + S1` and
`GO_total(y) = GO1 + GO1k + GO4 + GO5 + S1`.

**The wholesale and the kept generation.** NZ1 prices *all* GB volume *V* at the
wholesale price. GO1 + GO1k must cover the same volume: the fleet makes the residual
(§4.1), and the kept nuclear, imports and pumped storage make the rest. Volume identity,
tested: `fleet output + kept output = V(y)` within 0.5% every year.

## 4. The gas fleet (brief §3.1)

### 4.1 Residual demand: what the fleet must make

`residual(t) = demand(t) − nuclear(t) − net imports(t) − pumped-storage output(t)`, per
half-hour *t*, MW, GB. Everything else (coal, oil, wind, solar, biomass, hydro, gas) is
replaced by the fleet.

- **2016 → (FUELHH era):** as built in `residual.py` (Elexon FUELHH transmission output of
  every replaced fuel + NESO embedded wind and solar). Kept as built: nuclear, pumped
  storage, interconnectors; Elexon `OTHER` handling per decision 7h.
- **2002–2015 (no FUELHH):** the Elexon API returns nothing before late 2016 (tested 11 Oct
  for 1 Mar 2009, 2012, 2015: `[]`). Build from **NESO Historic Demand Data** (`neso/s18c-
  demanddata_2002.csv` … `2014.csv`, `neso_demand/s18d-demanddata_*.csv`), which has ND,
  embedded wind and solar (blank before about 2010: treat as 0, tagged estimated; DUKES
  embedded wind was small), pumping, and signed interconnector flows from 2002:
  `residual(t) = ND(t) + pumping(t) + exports(t) + embedded(t) − imports(t) − nuclear(t) − PS_gen(t)`.
  Nuclear and pumped-storage output are not half-hourly before 2016: nuclear = DUKES 5.6
  annual nuclear generation (GB share) spread flat across the year's half-hours, shaped
  monthly by Energy Trends 5.1 quarterly nuclear output; pumped-storage output = DUKES 5.6
  annual PS generation placed in the highest-residual half-hours up to its DUKES 5.7
  capacity. All tagged **modelled**. Files to source: DUKES 5.6, Energy Trends 5.1 (§16).
- **Calibration of the pre-2016 method (test):** run it on 2016–2025, where FUELHH exists,
  and compare with `residual.py`: annual residual energy within 2%, residual peak within
  3%, load-duration curve within 5% at every percentile. If not, the pre-2016 years are not
  published.

`V(y)` (§3) is built from the same files: `V = ND + embedded wind + embedded solar` summed
over the year, GB, transmission-level (station load and losses as in ND). The same *V*
prices NZ1 and is met by GO1 + GO1k, so the like-for-like rule holds whatever losses
convention ND carries.

### 4.2 Sizing by load-duration slices

As built in `fleetb.py`, unchanged in method: cut the year's residual load-duration curve
into 50 MW strips; each strip is built as whichever of OCGT or CCGT is cheaper at that
strip's running share of the year and costed at that share (fixed £/kW/yr × kW + variable
£/MWh × MWh). Peakers that run only at the winter peak are costed as peakers (brief §3.1,
"How hard the fleet works").

**Spare plant (backup):** de-rated capacity (installed × de-rating factor) must reach
`peak × (1 + margin)`; any shortfall is bought as OCGT at fixed cost only (`capacity.py`).
De-rating: CCGT 0.9048, OCGT 0.9297 (NESO ECR 2026 Data Workbook, Figure A10,
`desnz_cm/NESO_ECR_2026_Data_Workbook.xlsx`). Margin (decision 0133, Richard Lyon, 20 Oct 2026: "a"): NESO's T-1 recommendation for 2027/28
(ECR 2026 p.5, "de-rated margin in the range 4 to 5 GW") over the matching year's peak, the 2027/28
Base Case 2026 ACS peak of 61 GW (Data Workbook, Figure B1) = 6.6/7.4/8.2% (low/central/high).
NESO does not publish the percentage; it is this division. (Before 0133: over the 2030/31 peak of
64.2 GW, 6.2/7.0/7.8%, with the quote mislabelled T-4.) The same ratio is applied to every year: a borrowed, labelled
assumption (there was no Capacity Market or ECR before 2014).

**Fuel by month, not by year.** Change to `fleetb.py`: after sizing, dispatch each
half-hour in merit order (CCGT strips first, then OCGT) and charge fuel at that month's gas
price: `Fuel(y) = Σ_t [gen_CCGT(t)/η_CCGT + gen_OCGT(t)/η_OCGT] × (gas(m(t)) + transport_commodity)`.
Sizing (which plant each strip is) uses the year's demand-weighted mean gas price. This
matters in years like 2005–06, 2008 and 2021–22 when gas swung within the year.

### 4.3 Build, running and return: which edition for which year

Rule: **each year is costed with the latest official DECC/BEIS/DESNZ gas-plant cost set
published by the end of that year, or the earliest set for years before the first one**,
each restated from its own price base to year *y* with CPIH. The return is that edition's
own hurdle rate (pre-tax real), the life its own life, the efficiency its own efficiency.
Why: it is what an investor deciding in year *y* would have been told by the Government;
it uses only official figures; it lets build costs move with the turbine market rather than
projecting 2025's prices back to 2002.

| Years costed | Edition (price base) | CCGT capital £/kW (M) | CCGT fixed £/MW/yr | CCGT VOM £/MWh | CCGT η | OCGT capital £/kW (M) | Hurdle CCGT/OCGT | File (`desnz_egc/`) |
|---|---|---|---|---|---|---|---|---|
| 2002–2010 | Mott MacDonald for DECC, June 2010 (2009 prices) | 718 total ex IDC (656 EPC) | 15,000 | 2.2 | 59% gross output basis (convert, §4.3 note) | **not extracted** (§16) | DECC 2012 used 10% (Case 1); use NERA/DECC 7.5% as for 2012–13 to avoid a step | `s18d-MottMacDonald_2010_UK_generation_costs.pdf` |
| 2011 | Parsons Brinckerhoff for DECC, *Electricity Generation Cost Model – 2011 Update*, August 2011 (no price base printed; 2011 taken, 2010 measures the same, open: decision 0195) | 669 total (640 EPC), Nth of a kind | 23,182 (+ insurance 2,727, connection and UoS 1,484) | 0.1 | 58% LHV | 599 total (525 EPC) | 7.5 / 7.5 | `s18d-PB_2011_update.pdf` (Appendix B, printed pp. 18 and 26; values in `reference/cost_editions.yaml`) |
| 2012 | PB 2012 / DECC EGC 2012 (2011 prices) | **not tabulated** (§16); until then use the 2013 set | | | | | | `s18d-PB_2012_nonrenewable.pdf`, `s18d-DECC_EGC2012.pdf` |
| 2013–2015 | PB 2013 / DECC EGC Dec 2013 (2012 prices) | 569 EPC | 21,954 | 0.08 | 58.8% LHV | 274 | 7.5 / 7.5 | `s18d-PB_2013_nonrenewable.pdf`, `s18d-DECC_EGC2013_Dec.pdf` |
| 2016–2019 | BEIS EGC 2016 (2014 prices): Annexes Table 19, "CCGT H Class" and "OCGT 600MW 500 hr", 2018 commissioning, medium (Leigh Fisher & Jacobs 2016 for coal NOx only) | 500 construction + 10 pre-development (+ infrastructure £15.1m) | 12,200 (+ insurance 2,100, connection and UoS 3,300) | 3.0 | 53.7% HHV | 300 construction + 20 pre-development | 7.8 / 7.8 (report Table 17) | `s18d-BEIS_EGC2016_Annexes.xlsx` (Table 19), `s18d-BEIS_EGC2016_report.pdf` |
| 2020–2022 | BEIS EGC 2020 (2018 prices) | 600 (construction) | 13,100 | 4 | 53% HHV | 400 | 7.5 / 7.1 | `s18d-BEIS_EGC2020_KeyData.xlsx` |
| 2023–2025 | DESNZ EGC 2023 (2021 prices) | 600 (construction) | 14,000 | 2 | 53% HHV | 500 | 7.5 / 7.1 | `s18d-EGC2023_AnnexA.xlsx` |
| 2026 → (not yet costed) | DESNZ EGC 2025 (2024 prices; first published 14 Jan 2026) | **1,000** (construction; decision 4) | 16,000 | 5 | 54% (basis to confirm, §16) | 600 | 8.9 / 8.9 | `s18d-EGC2025_AnnexA_current.xlsx`, `DESNZ_EGC2025_AnnexA.xlsx` |

Table corrected in v4-s42 (decision 0195, Richard Lyon, 24 Oct 2026, "yes to all three"): the rule above governs, so
2011 is costed on PB 2011 (published August 2011) and 2025 on EGC 2023 (EGC 2025 was first published on 14 January
2026, after the end of 2025); EGC 2025 applies from 2026. Before v4-s42 the table gave 2002–2011 to Mott MacDonald 2010
and 2025 to EGC 2025, against the rule. Coal is outside this gas-plant table: coal for 2011 stays on Mott MacDonald 2010
(PB 2011's coal plant has no NOx abatement); unchanged, not ruled.

Notes. (1) All figures as read by `s18d` (sources.md, table A and cross-check summary).
(2) **Efficiency basis**: every η carries a gross/net tag; LHV figures are converted to
gross CV (the basis of the gas price) by the DESNZ ratio already used in draft 3 (60.2% net
× 0.9026 = 54% gross); a mixed basis fails the build (test kept from draft 3). (3) Each
edition supplies pre-development, construction phasing and life; where an edition gives
only a total, `plant.py` uses the EGC 2025 phasing, labelled. (4) Insurance and
connection/use-of-system as each edition gives; where absent, EGC 2025's, restated.
(5) The pre-2010 years have no official cost set of their own (`s18d` GAP 1): the earliest
set (2009 prices), restated back with CPIH, is used and labelled; the DTI 2006 Energy Review
set is to be sought at The National Archives (§16).

**Gas transport** as built in `gastransport.py` (NTS exit capacity and General
Non-Transmission Services, 2026/27 charges), restated back with CPIH, tagged estimated
before 2026. Electricity-side connection is inside each edition's fixed costs; not added
again.

### 4.4 Fuel: the actual gas price in each period

The same gas price series drives GO1 and, before mid-2010 if decision 1 takes the
modelled route, NZ1. Per decision 2 (recommended): **NBP day-ahead monthly** (Ofgem WMI,
`ofgem/s18a-WMI_gas_dayahead_monthly_YFsS4g98P.js`, Oct 2009 →, p/therm ÷ 2.9307 =
£/MWh gross CV) from Oct 2009; **DESNZ QEP Table 3.2.1 gas price paid by major power
producers** (`desnz_qep/s18a-QEP_table_321.xlsx`, quarterly, p/kWh) before. The join is
shown on the methods page with the 2010–2025 overlap (QEP ÷ NBP by year). 2022 included
(brief §3.1). No carbon (brief §3.1).

### 4.5 Firm capacity, both worlds (brief §2 note, §7)

Exported for the page, not a cost: de-rated MW at the winter peak in each world.
Gas-only: fleet CCGT × 0.9048 + OCGT (incl. spare) × 0.9297 + nuclear × 0.7566 + pumped
storage (ECR storage factor by duration) + interconnectors × EFC 0.831 (ECR 2026 Fig 24).
Net-zero: DUKES 5.7 capacity by type (`DUKES_5.7.xlsx`, NI stations removed using DUKES
5.11) × the same factors + wind × EFC (NESO Winter Outlook 2025/26: 0.1333,
`neso_winter/s18d-WO_2025-26_workbook.xlsx`) + batteries (`desnz_repd/s18d-REPD_Publication_Q2_2026.csv`)
× ECR duration factor + interconnectors. Current factors applied to past years: tagged
**estimated** (no annual de-rated series before 2023/24, `s18d` GAP 6).

## 5. The net-zero side in detail

### 5.1 Wholesale volume and price

`V(m)` from NESO ND + embedded wind + embedded solar by month (§4.1). Price: Ofgem WMI
monthly day-ahead baseload. Baseload × volume understates the demand-weighted cost
(volume-weighted APX runs £1.1–2.0/MWh above the simple mean in 2018–2025, `s18a` E2);
the engine **does not** add a shape premium (the gas side's peakers are costed in full, so
this errs towards a smaller gap) and reports the MID-based shape premium for 2018 → as a
sensitivity.

### 5.2 Subsidies

As NZ2–NZ4. The engine reproduces Ofgem's printed scheme value (SY23 £7.70bn) from ROCs ×
worth within £10m, and the Clock's RO, CfD and CM series line by line (`s18c` found exact
matches for CfD and CM, and RO rounded to £10m).

### 5.3 Carbon (see §6)

### 5.4 Capacity Market: the actual CM less what Reliable Britain would have paid anyway (brief §3, §3a; s32)

**One rule (code: `bills.build`, `bills.cm_split`, `bills.cm_early_price`).**

`NZ5(y) = CM_paid(y) − price(y) × GW_notCM(y)`, floored at zero on the central case.

- `CM_paid(y)`: Capacity Market payments, LCCC "Capacity Obligation by Auction", summed by
  calendar month (`lccc/s18c-capacity_obligation_by_auction.csv`). It appears in no other
  net-zero line: NZ1 is the wholesale price, and the CM is a supplier charge outside it.
- `price(y)`, £/kW-yr: `CM_paid(y)` ÷ the mean monthly obligation in force (same file), for
  2018 on. In 2016 and 2017 only the transitional (TR) auctions, a demand-side pilot, and from
  1 Oct 2017 the T-1 Early Auction delivered (mean obligation 0.2 and 14.2 GW), so the average
  is an artefact. For those two years the price is the clearing price of the main auction
  delivering in the year, times the months it delivered ÷ 12: T-1 Early Auction, DY 2017/18,
  £6.95/kW/yr (Ofgem CM annual report 2025/26, Table 4: "2017/18 03-Feb-17 £6.95/kW/year"),
  three months in 2017 → £1.74/kW; none in 2016 → £0 (the TR pilot payments stay in NZ5).
- `GW_notCM(y)`, de-rated GW: Reliable Britain's firm capacity whose fixed cost GO1 does
  **not** already carry, i.e. the capacity that would need CM agreements to stay open:
  existing listed fossil plant the actual system had (DUKES 5.7, de-rated by ECR Figure A10:
  coal and CCGT × 0.9048, other gas and oil × 0.9297), **less** kept-open plant; plus the
  unlisted firm plant the actual system met its own fossil peak with; plus nuclear, pumped
  storage and imports running in the half-hour of Reliable Britain's residual peak.
- **Excluded** from `GW_notCM`, because GO1 already pays their full fixed cost: new CCGT,
  OCGT and coal (capital + fixed O&M), the extra firm spare (OCGT fixed cost), and kept-open
  coal (keep-open cost + abatement, §15.3 item 2). Kept coal is de-rated with the engine's
  own rule (`fossil_like_for_like.Existing.derated`: the ECR CCGT factor 0.9048; the ECR
  publishes no coal factor). Charging a CM on these too would count Reliable Britain's
  backup twice (s32 roast, Finding 1).
- The unfloored value is exported (`cm.nz5_unfloored_gbp_m`, `capacity_market` block). It is
  positive in every year 2016–2025, so the floor does not bind on the central case.

Range (§11): **low** = kept coal counted as needing a CM agreement too (`cm_rule
'extra_kept_coal'`; 2025 ≈ £0.14bn); **high** = the full CM (`cm_rule 'full'`, decision 7c(ii)).

**Why this is a floor (price caveat).** The rule applies today's £/kW to Reliable Britain. But
a net-zero measure raised that price: the CM's fossil-fuel emissions limit, "550g of carbon
dioxide of Fossil Fuel origin per kWh of electricity generated" (Capacity Market (Amendment)
(No. 5) Rules 2019; from 1 Oct 2024 for capacity built before 4 July 2019), shut coal out:
"Coal cannot take part in the T-4 auctions anymore due to CM emissions limits … Therefore the
11 GW of Coal that previously took part in the T-4 auctions from 2017/18 are no longer able to
gain CM agreements" (Ofgem, Annual Report on the CM 2020/21–2021/22, para 3.49, stored at
`ofgem_cm/Ofgem_CM_annual_report_2020-21_2021-22.pdf`). Reliable Britain keeps that coal, so
its clearing price would be lower and its notional CM smaller; NZ5 is therefore a floor. No
primary source quantifies the price effect: **UNSOURCED**. This 550 g/kWh CM limit is not the
Emissions Performance Standard: the EPS is 450 g/kWh, new fossil plant only ("Until (and
including) 2044, the statutory rate of emissions is 450 g/kWh", Energy Act 2013 s.57(2)).

**The two sides of the argument.** For a larger net-zero share: DECC's final CM impact
assessment (IA DECC0151, 24 Oct 2013) ties the CM's value to decarbonisation; its Figure 10
gives the CM's NPV as +£1.9bn at 50 g/kWh in 2030 and −£0.7bn at 200 g/kWh. For a smaller one:
Newbery (2016, EPRG WP 1601) finds that "in long-run equilibrium, renewables have no impact
on the number of hours peaking capacity runs". Neither splits the clearing price: UNSOURCED.

Decision 7c(ii) (count the full CM) is the high side of the range, not the central case.

### 5.5 Balancing (NZ6) and grid (NZ7)

One basis for every year (decision 5). Constraint payments and constraint turn-up are
inside BSUoS and are **not** added again (the Clock carries them as separate lines; a
named bridge row, §10). The grid series is GB transmission revenue including OFTO;
grid build for wind (offshore links, ASTI) is inside it once.

## 6. Carbon, counted once (brief §3, §3a; review A1)

- The carbon cost is already in the wholesale price NZ1: gas plant set the price and passed
  on their allowance and CPS cost. The engine **does not add carbon on top**. It
  computes the carbon part, NZ1c = Σ months `C_marg(m) × V(m)`, and shows it as **its own
  waterfall step** (brief §4.4), carved out of the power step.
- CCL (NZ8) is a separate tax on users, not in the wholesale price, and is a line of its
  own. CPS is in NZ1c (paid by generators, passed through), never in NZ8.
- **Cross-check (methods page, the Clock's measure):** carbon taxes collected on power =
  HMRC estimated CPF receipts (Table 1b) + power-sector share of ETS auction revenue (as
  the Clock's `indirect_annual.yaml` `ets` block). Expected: NZ1c ≥ collected, because the
  marginal carbon cost is paid on every MWh, including nuclear's and wind's, while tax is
  collected only on fossil output (review A1: "the wholesale carbon effect is larger than the
  tax collected"). The engine reports both and the ratio by year; a year in which NZ1c <
  collected fails a test (it would mean the marginal-cost model is wrong).
- Gas-only Britain: zero (brief §3.1).
- **Treaty and dates:** none of this changes the sum. The page defines net zero as the
  programme since 2002 (§1).

## 7. The 2002–05 baseline and how it is carried forward (brief §3, §3a; review A5, A6)

Baseline window: **calendar years 2002–2005, mean**, as the Clock (`baselines.yaml`:
"calendar years 2002-2005 inclusive (the engine's 4-year CPIH baseline window)"), built
from financial-year pieces FY2001/02–2005/06 by the §2 weighting. Money: each year's
nominal value restated to the headline-year base with CPIH, then averaged.

### 7.1 Grid (G0)

Assembled from the three transmission owners' **allowed revenues** (decision 6):

| Piece | Years | Figure | File |
|---|---|---|---|
| NGC (England & Wales) TO price-control revenue, excluding excluded (connection) revenue and all SO costs | FY2001/02–05/06 | 758, 747, 736, 724, 714 £m, 1999/2000 prices (Table A6.2, "Price control revenues") | `ofgem_s18b/transmission-price-control-review-of-ngc-from-2001---transmission-owner-final-proposals-2709_0.pdf` |
| SP Transmission allowed revenue | FY2001/02–05/06 | 116.7 each year to 04/05 (existing control, `ofgem_s18b/7851-18204.pdf` Table 1); **127.5** (05/06, roll-forward, final proposals) £m, 2002/03 prices | `ofgem_s35/s35-9122-27904_BETTA_final_proposals_Dec2004.pdf`, Table 2.3 "Final proposals - Total allowed revenues" (v4-s35, T12; the Jul 2004 draft's 114.5 until v4-s34) |
| SHETL allowed revenue | FY2001/02–05/06 | 50.6 to 04/05 (draft Table 2); **52.56** (05/06, final, incl. rolling incentives 0.36) £m, 2002/03 prices | same, Table 2.3 (draft 47.3 until v4-s34) |

Each restated to nominal with RPI, summed, time-weighted to CY, then CPIH. Tag
**modelled** (assembled by us; the page says so, per SOURCE-LIST "we have to add the pieces
up ourselves, and say so"). Cross-checks (tests, report-only tolerance ±15%):
SHETL allowed vs turnover (61.8/62.0 £m, `ssen_s18b/`); NGC allowed vs transmission
turnover less BSIS costs and connections (`nationalgrid_s18b/ng2004-ngcannrep0304.pdf`);
continuity into the TPCR4 opening revenues for 2006/07 (NGET 1,005 + SPT 160 + SHETL 51 =
1,216 £m, 2004/05 prices, `ofgem_s18b/16342-…tpcr-final-proposals….pdf` Table 2.1); the
REF figure the Clock still uses (£0.9bn nominal), reported, not used.

Carried forward: `G0 × index(y)/index(base)`, index = the price controls' own (RPI to
FY2020/21, then CPIH; s27b; §15.1 item 8), absolute £, not per MWh (review A11). The
pre-s27 CPIH carry is the `go5_index='cpih'` switch.

### 7.2 Balancing (B0) and its two parts

Baseline per decision 5 and decision 6: **NGC incentivised balancing cost** (IBC), England
& Wales, FY2001/02–2004/05 **all four years from one document** (v4-s34; Richard, 14 Oct 2026,
decision D1): NGET, *System Operator Incentive Performance*, Dec 2005
(`ofgem_s18b/12409-ngetincentive-_0.pdf`, table "Historical performance", row "Outturn IBC"):
365.6, 379.0, 351.5, 384.1 (Ofgem's Mar 2003 "approximately £366 million" agrees for 2001/02).
Until v4-s33 FY2004/05 was NG's Nov 2010 Table 1 outturn 289.2, a different IBC definition (its
2001/02–03/04 actuals run £71–100m below the 2005 note's); never mix the two inside B0.
FY2005/06 GB £642m (NAO). The E&W years are **grossed up to GB** by Scotland's share of demand from NESO
(ND − ENGLAND_WALES_DEMAND, `neso/s18c-demanddata_2002…2005.csv`) and up to the BSUoS
basis by adding SO internal costs at the earliest measured ratio (Ofgem Transmission
Annual Report 2008-09, Table 22: internal £112.9m vs external £569.9m, 2007/08). Tag
**modelled**.

Split (brief §3, review A6): `B0 = B_energy0 + B_services0`.
- **Energy part** (buying and selling energy to balance and to resolve constraints, priced
  off gas plant): carried forward with the gas price, `gasidx(y) = gas(y)/gas(base)`
  using the §4.4 series.
- **Services part** (reserve, response, reactive, black start, SO internal costs):
  carried forward with CPIH.
- Share: decision 5. No primary source gives a "gas-price-sensitive" share (`s18b` E1); the
  engine sets it from NESO's own categories in the earliest year they exist (FY2018/19,
  0.548) and labels it modelled. Corroboration for the base period: Ofgem Mar 2003 (16/03)
  Table A4.5, energy-priced IBC components (CSOBM + TLA + NIA) 0.545 Go-Live to Dec 2002,
  0.491 Apr-Dec 2002. **v4-s35 (T6b): the share is of EXTERNAL cost, so it is applied to B0's
  external part only**: B_energy0 = s × B0/(1 + internal ratio) = 0.548/1.198 = 0.457 of B0;
  SO internal costs are in the services part, carried by CPIH. **Central (§15.1 item 8, v4-s33): B0 'ibc' with the FY2018/19
  share**; range: the stacked 'nao_2005|max' (low end) and the other workbook shares / NAO
  baseline.

### 7.3 Grid renewal allowance (R, a range; brief §3 table, §5.3)

The gas-only grid also has to renew the 1960s supergrid. `R(y)` = the revenue Ofgem's own
mechanics would allow on the non-load-related (asset replacement) capex above the 2002–05
level, from: TPCR4 (2007–13, Dec 2006 FP, held), RIIO-T1 (2013–21, Final Proposals Dec 2012),
RIIO-T2 (2021–26), RIIO-3 (2026 →, held in `ofgem_networks/`).

**Mechanics (v4-s35, T3): a RAV roll-forward.** Each FY's excess capex enters a regulatory
asset value indexed by the control index (RPI to FY2020/21, then CPIH), is depreciated straight
line over 45 years, and earns the **current** control's real allowed return on the remaining
balance each year (TPCR4 5.05%, RIIO-T1 4.55%, RIIO-2 the NLR-weighted TO returns). R(FY t) =
Σ_v [e_v/45 + r(t) × e_v × (1 − (t − v)/45)] × I(t)/I(v). Primary: RIIO-ET2 Price Control
Financial Handbook (licence Special Condition 8.1), para 4.1 (return "calculated as a percentage
return on the licensee’s RAV … on a real basis") and para 2.17 (indexation by PIt: RPI before
April 2021, CPIH after); RIIO-T1 FP overview para 3.44 (45-year straight-line life) and the
earlier RPI-X controls. Until v4-s34: a nominal annuity per vintage at that vintage's return,
neither re-priced nor indexed.

**Share counted (v4-s35, T4; Richard, 14 Oct 2026): central = the whole allowance above the
2002–05 level** (was half: the midpoint had no evidence behind it, and Ofgem defines
non-load-related capex by asset condition, not by who connects). Range, by net zero's cost:
low end = central (R whole: the largest no-net-zero grid); high end = R not counted (R = 0).
Tag **estimated**. This replaces draft 3's "£0 default" (review A11).

## 8. Same-in-both, denominator, inflation

- **Same-in-both block (S1):** decision 7i. Whatever is chosen, S1 is identical on both
  sides by construction (a test).
- **Denominator:** §2. One count per year, UK. Wording on every line: "the cost to
  Britain per household".
- **Inflation:** §2. CPIH, headline-year base. Nominal exported alongside.

## 9. Waterfall, identity and "of which on your bill"

### 9.1 Waterfall steps (brief §4.4), in this order

| Step | Name on the page | Value |
|---|---|---|
| 0 | Gas-only Britain | `GO_total` |
| 1 | Power, before carbon | `(NZ1 − NZ1c) − (GO1 + GO1k)` (can be negative: at today's gas price a gas fleet costs about what wholesale power does, brief §5.1) |
| 2 | Carbon in the power price | `NZ1c` |
| 3 | Renewables subsidies | `NZ2 + NZ3 + NZ4` |
| 4 | Backup (Capacity Market extra) | `NZ5` |
| 5 | Running the grid | `NZ6 − GO4` |
| 6 | High-voltage grid | `NZ7 − GO5` |
| 7 | Climate Change Levy | `NZ8` |
| 8 | Costs moved to taxes, net of the Generator Levy | `NZ9` |
| = | Net-zero Britain | `NZ_total` |

### 9.2 Identity (tested every run, every year)

`GO_total + Σ steps 1–8 = NZ_total` to £0.01m; every line in exactly one step; S1 cancels
exactly; step 1 + step 2 = NZ1 − GO1 − GO1k.

### 9.3 "Of which on your own household bill"

The part of the net-zero cost that reaches household bills directly, per household:
`Σ_lines share_dom(line, y) × step(line, y) / H(y)`, where `share_dom` is the domestic
share of the GB volume on which that line is charged (DUKES 5.2 domestic ÷ final
consumption, `dukes/DUKES_5.2.xlsx`, UK, 2002–2025), **less** any part paid through taxes
in that year (EPG green-levy transfer Oct 2022–Mar 2024; RO to Exchequer 75% of domestic RO
from Apr 2026), and **zero** for CCL (not charged on domestic supply, HMRC, `s18a` L1).
Tagged **modelled**. The page states the incidence argument: every pound is paid by people
in the end, as prices, wages or taxes, though not all by UK households (review A3).

## 10. Subsidy Clock bridge and the Capacity Market correction (brief §3a; review A4)

### 10.1 Bridge table (methods page; also a test)

For each year, from the Clock's figure to this site's gap, every difference named:

| Row | From the Clock (`subsidy-clock/site/data/*.csv`, `cost_real`) | To this site |
|---|---|---|
| A | Clock total: CfD + RO + FiT + constraints + constraint turn-up + TNUoS uplift + BSUoS uplift + CM + CCL & CPS + ETS | — |
| B | − Clock CM line | + NZ5 (§5.4; £396m in 2025): **the CM correction** |
| C | − Clock ETS line − CPS part of the Clock's CCL line | + NZ1c (carbon in the wholesale price) |
| D | − Clock constraints and constraint turn-up | (inside NZ6) 0 |
| E | − Clock BSUoS uplift | + (NZ6 − GO4) |
| F | − Clock TNUoS uplift | + (NZ7 − GO5) |
| G | RO, FiT, CfD: Clock keys FY to start year; RO rounded to £10m | time-weighted CY, unrounded |
| H | Clock divides by 29.0m (2025 count) for every year | year-matched households |
| I | — | + step 1 (power before carbon; the avoided gas fleet, usually negative) |
| J | — | − EGL |
| = | | this site's gap |

**Test:** row A + Σ rows B–J = gap, every year, to £0.01m; no row unnamed.

### 10.2 The Capacity Market correction to the Clock

Size: the Clock's CM line, £1.26bn in 2024, £43 per household, about 6% of the Clock's
2024 total (review A4; `subsidy-clock/site/data/capacity-market.csv`). Under the brief the
Clock moves to this site's rule; the correction is drafted, not published, until Richard
approves it (brief §3a). The engine exports the per-year correction for the Clock.
s32: the correction is NZ5 − Clock CM for the years the engine models (2016–2025) only. The
Clock's 2026 CM row is reported as "not covered" (the engine has no NZ5 for 2026), so the
Clock's own line stands there. Exported with NZ5 unfloored, low and high.

## 11. Ranges and switches (brief §3 rules: "No zero standing in for a cost"; every line a figure or a stated range)

Exported as low/central/high per year, one at a time from central:
- Build cost (each edition's L/M/H); hurdle rate (L/M/H); CCGT efficiency (edition range).
- Spare margin 6.6/7.4/8.2% (decision 0133; 6.2/7.0/7.8% before it).
- Renewal allowance R: low/central/high.
- Balancing energy share (decision 5 range); balancing baseline option (decision 5/6).
- Pre-2010 wholesale route (decision 1).
- Gas price before Oct 2009 (decision 2).
- Kept-generation pricing (decision 7a).
- Shape premium on NZ1 (2018 →).
- Batteries in the residual (decision 7h).
- Capacity Market (§5.4, s32): low = kept coal needs CM too; high = the full CM (7c(ii)).

**Brief §5 answers, exported:**
- **Gas-price feedback threshold (§5.4):** the rise Δp in the gas price, for every gas
  user, at which the gap vanishes: `Δp* = gap / (fleet gas burn + non-power gas demand)`,
  £/MWh and % of that year's price. Non-power gas demand: DUKES 4.1 / Energy Trends 4.1
  (UK natural gas commodity balance, to source, §16; review A9 flagged it unsourced).
- **"Gas sets the price most hours" (§2):** share of half-hours in which gas is marginal,
  2018 →, from `validate.py` (CCGT ≥ 10 GW and coal < 1 GW; 5/2 and 15/0.5 GW brackets).
- **DESNZ's own figure (§3.1):** £70/MWh at DESNZ's 2030 gas price, as a labelled
  context field only, never a chart or waterfall line.

## 12. Tests (written before the code)

### 12.1 Identities
- Waterfall identity (§9.2), every year, every switch setting.
- Bridge identity (§10.1).
- Volume identity: fleet output + kept output = *V* within 0.5% (§3.2).
- Every line in exactly one step; S1 identical on both sides; GO3, GO6 = 0 in every year;
  no net-zero line (NZ2–NZ9, NZ1c) is non-zero on the gas-only side.
- Carbon once: NZ1c is inside NZ1; no CPS or ETS receipts appear in any line (CPS only via
  NZ1c, CCL electricity main rate only in NZ8).
- OFTO once: no OFTO line outside NZ7.

### 12.2 Calibration against published outturns
1. RO: ROCs × worth reproduces Ofgem's printed scheme value (SY23 £7.70bn; SY1–8 report
   totals) within £10m.
2. CfD and CM monthly sums equal the Clock's series to the pound (`s18c` says they match).
3. FiT: scheme value vs levelisation notices 2015-16 to 2022-23 within the stated
   admin/deemed-export difference.
4. Wholesale: Ofgem WMI monthly × *V* against MID volume-weighted × MID volume, 2018 →,
   report the difference (expected within the shape premium).
5. Fleet running cost: `validate.py` gate kept (median spread of day-ahead minus gas
   running cost + carbon in gas-marginal half-hours within ±£5/MWh outside 2022), now
   2018–2025, plus a monthly check 2010–2017 against Ofgem WMI with NBP.
6. Pre-2016 residual method vs FUELHH method on 2016–2025 (§4.1 tolerances).
7. Each cost edition: `plant.py` reproduces the edition's own printed levelised capital
   £/MWh within rounding (as draft 3 did for EGC 2025).
8. Carbon: NZ1c ≥ collected carbon on power (§6), every year from 2013 (CPS start).
9. Grid baseline: cross-checks in §7.1 within ±15% (report); continuity into 2006/07.
10. Balancing: B7 charge sums vs NESO workbook outturn on the overlap; the chosen basis
    reproduces its own source exactly.
11. Households: UK LFS 2025 = 29,003k (Clock 29.0m).
12. Gas price join: QEP ÷ NBP on the overlap 2010–2025 reported; 2022 must show QEP below
    NBP (hedging lag), or the reader is wrong.

### 12.3 Mutation check, one per module (each mutation must make at least one test fail)

| Module | Mutation |
|---|---|
| prices (new) | convert p/therm to £/MWh with ÷ 29.3071 instead of ÷ 2.93071 |
| carbon.py | add CPS again in NZ8; zero the Jan–Apr 2021 rule |
| residual.py / residual_neso (new) | drop the interconnector exports term |
| fleetb.py | fuel at the annual mean instead of monthly |
| plant.py | use edition *k+1* for year *y* |
| capacity.py | margin × 0 |
| subsidies (new) | key FY to start year instead of time weighting |
| balancing (new) | index the services part to gas |
| grid (new) | restate an RPI-based allowance with CPIH |
| taxes_v4 (new) | add EPG transfer on top of full RO |
| households (new) | use the 2025 count for every year |
| bills / waterfall (new) | move NZ1c out of NZ1 and add it again |
| bridge (new) | drop row D |
| deflator (CPIH) | base year off by one |

## 13. Outputs the site and paper read (fields; `out/v4/YYYY-MM-DD.json`)

- `meta`: engine version, run date, headline_year, latest_full_year, provisional_years,
  price_base, deflator ("ONS CPIH L522"), households_source, input checksums.
- `years[]`, per calendar year: `households`, `volume_twh`, `gas_price_gbp_mwh` (+
  `gas_price_source`), `wholesale_gbp_mwh` (+ basis), `carbon_marginal_gbp_mwh`.
- `bills[year].netzero[]` and `bills[year].gasonly[]`: per line `id`, `label`,
  `national_gbp_m_nominal`, `national_gbp_m_real`, `per_household_real`, `basis`, `geo`,
  `source_ids[]`, `years_note`.
- `bills[year].netzero_on_household_bill_per_household` (§9.3).
- `gap[year]`: `national_gbp_bn_real`, `per_household_real`, low/high.
- `waterfall[year][]`: step, label, value, basis.
- `fleet[year]`: `ccgt_gw`, `ocgt_gw`, `spare_gw`, `energy_twh`, `fixed_gbp_m`,
  `fuel_gbp_m`, `vom_gbp_m`, `transport_gbp_m`, `gbp_per_mwh`, `cost_edition`,
  `gas_burn_twh`.
- `firm_capacity[year]`: `gasonly_gw`, `netzero_gw`, by type, basis.
- `carbon_crosscheck[year]`: `in_wholesale_gbp_m`, `collected_gbp_m`, ratio.
- `bridge[year][]`: rows A–M with values (row M from v4-s34: the Clock's electricity CCL from
  1 Aug 2015, which the Clock stops counting at its 31 Oct release, decision D2).
- `clock_cm_correction[year]`.
- `sensitivities[year][]`: switch, low, high.
- `answers`: `gas_feedback_threshold[year]`, `gas_marginal_share[year]`,
  `desnz_2030_context` (labelled).
- `provenance`: every source id → file, URL, sha256, edition, quote, retrieval date.
- `tests`: identity, bridge, calibration results.

## 14. Code: kept, extended, new, retired

- **Kept as is:** `plant.py`, `capacity.py`, `gastransport.py`, `sap.py`, `mid.py`,
  `fetch_fuelhh.py`, `validate.py`, `official.py` (DUKES 5.10, Annex A readers).
- **Extended:** `fleetb.py` (monthly fuel by chronological dispatch); `official.py`
  (readers for each cost edition: Annex workbooks where they exist, a hand-entered
  `reference/cost_editions.yaml` with page and quote for PDF-only editions, each entry
  tested against the stored text); `carbon.py` (EEA 2005–2011 reader, Jan–Apr 2021 rule);
  `residual.py` (OTHER rule, decision 7h); `capacity_cm.py` (per-year CM extra); `deflator.py`
  (CPIH reader replaces HMT GDP deflator); `export.py` (v4 schema).
- **New:** `prices.py` (QEP 3.2.1, WMI gas and electricity), `residual_neso.py` (pre-2016),
  `subsidies.py` (RO/FiT/CfD/CM/EGL), `grid.py` (TNUoS series and 2002–05 assembly, renewal
  allowance), `balancing.py`, `households.py`, `bills.py`, `waterfall.py`, `bridge.py`.
- **Retired (brief §6):** `receipt_actual.py`, `ofgem.py` (cap model as the actual side),
  `goods.py`, `staircase.py`, `taxes.py` household parts (2,500 kWh receipt), `fleeta.py`
  (fleet A: the brief prices the fleet from scratch), `today.py` (the "today" panel is not
  in the brief's page list), `breakeven.py` and `sensitivity.py` in their cap-period form,
  `network_netzero.py` (its "£0 default" is replaced by §7.3). Retired code stays in git
  history; tests for retired modules are removed with them.

## 15. Decisions Richard must take

Each: options, recommendation, why. Sizes are rough, for judging the decision only.

**1. Wholesale electricity price, Jan 2002 – May 2010 (no primary series).**
- (a) Ask Ofgem for its pre-2010 day-ahead series (the Wholesale Energy Markets 2015
  report, Fig 8, charts 2003 on but prints no table, `s18a` GAP 1); (b) Ofgem's GB national
  reports to the European Commission 2007–2012, which may state annual averages;
  (c) model it: monthly gas price ÷ the year's measured fleet efficiency (DUKES 5.10) +
  carbon + the measured gas-market margin from 2010–2017 (Ofgem WMI against NBP), tagged
  modelled; (d) start the chart in mid-2010.
- **Recommend (c) now, with (a) and (b) pursued in parallel and swapped in if they arrive;**
  check (c) against 2010–2017, where both exist, and print the error. Why: (d) breaks the
  approved 2002 start and the Clock match; (c) uses only primary inputs, and before 2010 gas
  and coal set the price, so a gas-plus-carbon formula is the honest model. Note that
  coal set the price in many hours before 2012, so (c) may overstate the price in
  coal-marginal hours; the 2010–2012 check will show by how much.

**2. Gas price before Oct 2009.**
- (a) DESNZ QEP 3.2.1 power-station price for every year (one series, primary, but a
  contract price that lags the market: 2022 6.300 p/kWh = £63/MWh against SAP £71.2/MWh);
  (b) NBP day-ahead from Oct 2009, QEP before, join shown.
- **Recommend (b).** Why: the net-zero side pays the day-ahead power price; the gas-only
  side must buy its gas on the same day-ahead basis, or a critic says "you gave the gas
  world hedged gas in 2022". Before 2009 there is no NBP primary series, so QEP is the only
  primary option; the join and the 2010–25 overlap are on the methods page.

**3. January–April 2021, no carbon market.**
- (a) zero (no allowance price existed; CPS still applied); (b) carry the first UKA month
  (May 2021, ~£50/t) back; (c) carry the December 2020 EUA price forward.
- **Recommend (a): CPS only.** Why: it is what generators actually paid; UK plant held no
  EU allowances after 31 Dec 2020 and bought no UK ones until May. It also gives the smaller
  carbon step. Size: about four months × carbon of ~£20/MWh on ~100 TWh, under £10 per
  household — label it on the page.

**4. Gas plant build cost: DESNZ 2025 £1,000/kW against CEPA/GHD £601/kW.**
- What the 2025 report says: CEPA/GHD's bottom-up model gave £601/kW (2024 prices; Table
  3.2 of the GHD study). DESNZ then surveyed developers: "total construction costs were in
  the range of £800/kW to £1,200/kW, excluding contingency" (GHD study §5.1.1, two
  respondents), and the EGC 2025 report says "An adjustment was applied by DESNZ to the
  unabated gas capex costs to account for the difference between modelled (lower) and
  survey (higher) results, and higher expected turbine prices" (`desnz_ffpa/electricity-generation-costs-report-2025.pdf`,
  p. 24). So £1,000 is DESNZ's own adjusted figure; £601 is the pre-adjustment model.
- Options: (a) £1,000 (DESNZ, official, survey-adjusted, current market); (b) £601 (GHD,
  model only); (c) £601 for history, £1,000 for 2025 on.
- **Recommend (a) for 2025 onward, with £601 as the low sensitivity.** Under the edition
  rule (§4.3) this choice touches 2025 and later only; earlier years use their own editions
  (£516–600/kW in their own money); the recommended 2024 headline year uses EGC 2023
  (£600/kW in 2021 prices). If Richard prefers one current cost for every year
  instead of the edition rule, the choice moves every year and the size below applies to
  the headline. Why: it is the Government's own published figure, it
  makes the gas fleet dearer (so the gap smaller), and GHD itself says Phase 2 evidence
  "suggests that the current cost of developing a new CCGT plant is likely higher than even
  the high estimate developed by GHD in Phase 1". Size: roughly £55–70 per household a year
  (CCGT +£399/kW and OCGT +£239/kW at ~10% capital recovery on a ~29 GW CCGT + ~23 GW OCGT
  fleet, `memory.md` fleet B 2025; rough).

**5. Balancing: costs incurred or charges collected, one basis.**
- (a) **Charges collected** (BSUoS as billed: half-hourly charge to Mar 2023, "BSUoS Total
  Recovery" after; 2023/24 £3,769.6m, 2024/25 £2,803.6m); (b) **costs incurred** (NESO
  Annual Balancing Costs outturn; "Actual BSUoS Cost" 2023/24 £2,872.9m, 2024/25 £3,300.4m).
- **Recommend (b) costs incurred**, for every year, with NAO/Ofgem cost figures before
  2016. Why: the 2002–05 baseline (IBC) is a cost measure, NAO's 2005/06 £642m is a cost;
  charges include timing effects from the April 2023 fixed-tariff reform that move money
  between years (£0.9bn in 2023/24). Mixing would repeat the fault the Clock corrected on 30
  Sep 2026. The Clock adopts the same basis (a bridge row until it does).
- **And the energy/services split:** recommend energy share = NESO's "Constraints" +
  "Energy Imbalance" categories as a share of total in FY2018/19 (the first year of the
  workbook), applied to the baseline, with 30–70% as the range. Why: these are the actions
  that buy gas plant up and down; reserve, response and the rest are mostly availability
  fees. No primary "gas-price share" exists, so this is modelled and labelled.

**6. How the 2002–05 grid total is assembled from England & Wales and Scotland.**
- (a) Allowed revenues: NGC Table A6.2 + SPT + SHETL (all three TOs, all four years,
  Ofgem documents); (b) outturn turnover: NGC accounts + SHETL accounts + SPT accounts (SPT
  2002–05 accounts not found, `s18b` GAP 2; NGC turnover bundles BSUoS and connections);
  (c) start the baseline in 2005/06 (first GB year; no single GB TNUoS figure exists for it
  either, `s18b` GAP 3).
- **Recommend (a)**, restated with RPI to nominal, with the SHETL and NGC turnover checks
  and the 2006/07 continuity check printed. Why: complete for all three companies and all
  years, same measure for each, set by the regulator; (b) is incomplete; (c) does not avoid
  assembly. Balancing baseline: IBC grossed up to GB (§7.2), with "2005/06 NAO £642m" as the
  alternative shown. Size of the alternative: (£642m − ~£400m)/~25m households ≈ £10 a
  year in 2005 money (rough).

**7. Other choices that move the answer by about £10 per household or more.**
- **7a. Kept generation (nuclear, imports, pumped storage) in the gas-only world:** priced
  at (i) the actual wholesale price less carbon, or (ii) the actual wholesale price. Nuclear
  and imports would earn a lower price in a gas-only market without carbon. **Recommend
  (i)**, because the brief removes carbon from the gas-only world and the kept plant would
  then earn the carbon-free price. Size: carbon ~£20/MWh × ~60–100 TWh kept ≈ £40–70 per
  household in recent years (rough). (ii) shown as a sensitivity. A third option, (iii)
  the gas fleet's own average cost per MWh that year, is also exported. (i) makes the gap
  larger than (ii), so a critic will test it: the methods page shows all three.
- **7b. Coal before 2016:** the gas-only world replaces coal with gas in the years coal was
  a third of supply; that is what "gas-only" means. No choice needed, but the page should
  say "Britain then ran on coal and gas; this world replaces the coal too".
- **7c. Capacity Market rule:** (i) NZ5 = extra over the gas fleet's need, zero on the
  central case (§5.4); (ii) count the full CM. **Recommend (i)** (brief §3, §3a). Size: £43
  per household in 2024. Also: approve drafting the Clock correction (§10.2).
  *s32 (Richard, 13 Oct 2026):* (i) is now the §5.4 rule: the actual CM less Reliable
  Britain's notional CM on the firm capacity GO1 does not already pay for. It is no longer
  zero (£396m in 2025). (ii) is the high side; kept coal needing CM is the low side.
- **7d. Costs moved to taxes:** count only the Electricity Generator Levy (subtracted);
  transfers that only change who pays RO/FiT/policy costs add nothing, because those costs
  are already counted at full value. **Recommend this**; otherwise the EPG green-levy
  transfer (~£150 per household for 18 months) would be counted twice. EGL size: £1,473m in
  2023-24 ≈ £51 per household (rough).
- **7e. Headline year:** **recommend 2024** (latest year with every line measured); 2025
  shown as provisional until RO SY24 and FiT SY16 are published (Mar 2027 / Dec 2026).
- **7f. Households:** UK LFS year-matched (recommended) against GB (needs back-cast
  projections before 2015). And the Clock's 29.0m for 2024 against 28.61m: about 1.4%, ~£7.
- **7g. Inflation measure:** CPIH for both sites (recommended); retires the GDP deflator.
- **7h. Batteries in the residual:** the engine keeps Elexon OTHER (which includes battery
  discharge) as supply. Batteries are part of the second system, not something a gas-only
  Britain had. **Recommend** sizing the fleet to the residual **without** battery discharge
  (and without battery charging in demand where identifiable), so the gas-only fleet must
  cover the evening peak batteries now cover. Size: ~4 GW × ~£80/kW/yr OCGT ≈ £11 per
  household in 2025 (rough, makes the gap smaller).
- **7i. Same-in-both block on the chart:** (i) show it (needs a sourced national series of
  DUoS, supplier costs and VAT, 2002–; DESNZ/Ofgem, not yet sourced); (ii) show both bills as
  "the part of the cost net zero touches", with the same-in-both block stated in a footnote
  for one year. It never moves the gap. **Recommend (ii) for the first build**, (i) later.
  Why: brief rule "charges that are not net zero sit in both bills at the same value" is
  met either way; (ii) avoids an unsourced block; but the bills will look further apart in
  (ii) and a critic may call that a tilt, so the footnote must give the full-bill figure.

## 15.1 Richard's decisions, 11 Oct 2026 (binding; override §15 where they differ)

Spec v4 approved ("Go"), with these decisions:

1. **Fossil Britain, not gas-only Britain.** The counterfactual is a fossil-fuelled
   Britain (coal and gas), consistent with Richard's thesis that fossil fuels should be
   maximised. It keeps nuclear, interconnectors and pumped storage (§4.1) and replaces
   everything else with a fossil fleet. Conservative defaults until Richard sees the
   step-3 numbers:
   - **No invented coal.** Coal capacity in each year is at most the coal capacity that
     actually existed that year (DUKES 5.7); no new coal is built; closures stay on their
     actual dates. Gas fills the rest, sized as in §4.2.
   - **Every fossil plant priced as if built new** at the standard published cost for its
     type (the same rule as the gas fleet), including the cost of meeting air-pollution law
     (flue-gas desulphurisation, NOx), which is not a net-zero cost.
   - **Coal fuel** at the actual price paid by power stations (DESNZ QEP 3.2.1).
   - Dispatch with no carbon price. Any choice that moves the answer by about £10 per
     household or more is flagged for Richard with the step-3 numbers.
   §15 7b ("replaces the coal too") is withdrawn.
2. **2022 spike accepted** in both lines. The page's point: even with the spikes, the
   fossil bill is lower. (To be shown by the engine, not assumed.)
3. **Pre-mid-2010 wholesale price modelled (§15 1(c)),** defensibly and conservatively:
   the model must allow for coal setting the price, calibrated on 2010–2017, and where
   evidence is thin it takes the **lower** actual price (which makes the net-zero cost
   smaller). Ofgem routes (a) and (b) pursued in parallel.
4. **Subsidy Clock Capacity Market correction accepted (§10.2),** through the Clock's
   published corrections process. Drafted for Richard's approval before it ships.
5. **Headline year 2025, labelled provisional** until the RO and FiT annual reports
   publish; 2024 shown as the latest fully measured year.
6. **Full bills on the chart (§15 7i(i)),** overruling the (ii) recommendation: the
   same-in-both block (local wires, supplier costs, VAT) is sourced and shown.
7. All other §15 recommendations stand.
8. **(Added 14 Oct 2026, Richard: "approved"; engine v4-s33.) Grid and balancing carried forward
   by one method in both models, and the central balancing choice changed.** Recorded in
   `reports-programme/no1-price-of-support/decisions.md` (14 Oct 2026) on the analysis in
   `technical-paper/method-compare/clock-vs-engine-methods.md`.
   - Grid (§7.1, §7.3): GO5 = G0 carried by the regulator's control index (RPI to FY2020/21,
     then CPIH) plus the renewal allowance R (central; low/high range reported). Unchanged in
     the engine (already the s27b central); the Clock now takes it from the engine.
   - Balancing (§7.2): **central GO4 = B0 option 'ibc' with the NESO workbook's FY2018/19
     energy share (0.548)**, energy part carried by the gas price, services part by CPIH. The
     stacked cautious choice used from s27 to s32 (`go4_central_choice` = the option giving the
     largest GO4: NAO £642m baseline + the top workbook energy share 0.703 applied to every
     year, 'nao_2005|max') becomes the **low end** of the reported range; the other options
     stay in the range and sensitivities.
   - **Stated exception to standing decision 7 (conservative rule) and to §15.2 item 5.**
     Reason: the stacked choice gives net zero a negative balancing cost in 16 of the 23
     years 2002-24, including 2002-05 themselves, where by construction the answer should be
     about nil. That fails a common-sense test; it is not "the well-sourced choice" but three
     cautious choices stacked. The conservative rule still governs every other line.
   - Generators' share: the engine keeps removing it in its own bills (gen_share='removed');
     the series exported for the Subsidy Clock (`out/clock/<version>.json`, schema
     clock-export/2) are GO5 and GO4 with gen_share='included', because the Clock has no
     power-price line.
   - The Clock computes no counterfactual itself: it subtracts the engine's per-year
     no-net-zero grid and balancing cost from its own measured TNUoS and BSUoS. For Clock
     years after the engine's last year it carries the engine's last-year figure by CPIH.

### 15.2 Richard's decisions after wave A, 11 Oct 2026 (binding)

1. **Coal is forced up to the coal capacity that actually existed each year** (DUKES 5.7,
   GB), not merely allowed. Fossil Britain runs the coal stations Britain had; gas fills
   the rest. This makes the fossil bill higher and the gap smaller (conservative).
2. **Residual-demand calibration (§4.1) loosened, and stated openly on the methods page:**
   annual energy within 2%; residual peak within **4%**; load-duration curve within 5% at
   every percentile **from the 1st to the 99th** (the single highest and lowest half-hours
   are excluded, because pre-2016 nuclear and pumped storage cannot be shaped to the
   half-hour). Station load included (as the 2016+ method does).
3. **Wholesale price before mid-2010:** Ofgem's own published figures, read from the
   vector chart in *Wholesale Energy Markets in 2015* (Fig 8 power, Fig 5 NBP gas), are
   central and tagged measured; the cost model is used only for 2002 and as a check. NBP gas
   is used throughout (§15 decision 2's premise, no NBP before 2009, no longer holds).
4. **Supplier costs before 2017 are sourced** (Ofgem Supply Market Indicator, CMA 2016
   energy market investigation indirect-cost appendix; 2002–06 as a range if needed).
5. Remaining choices flagged by wave A (balancing baseline basis, energy share of
   balancing, EGL timing) follow the conservative rule: the well-sourced option that makes
   the cost of net zero smaller is central, the others shown as the range.
   *Superseded for the balancing baseline and energy share by §15.1 item 8 (14 Oct 2026).*

### 15.3 Richard's decisions on the like-for-like fossil Britain, 11 Oct 2026 (binding; override §15.1 item 1 and §15.2 item 1 where they differ)

The governing rule: **fossil Britain contains no net-zero policy of any kind.**

1. **No merit-order uplift.** Fossil Britain pays what its power costs to make (actual price
   less carbon for plant it had; fuel, running and build costs for extra and new plant). The
   "higher price without renewables" adjustment is removed from the central case and from
   the kept nuclear/imports line. It appears on the methods page only, as the critic's
   argument with our answer. (2025 central moves from about £609 to about £735.)
2. **Closures for legitimate reasons only.** A station in fossil Britain closes at the end of
   its economic life (age) or where air-pollution law (LCPD, IED, their UK successors) closed
   it. Closures caused by net-zero policy (carbon price floor and EU/UK ETS economics, the
   coal phase-out decision, subsidised conversion to biomass, e.g. Drax) do not happen: those
   stations keep running, paying for pollution filters where the law required them. When a
   station closes for a legitimate reason it is replaced at standard published cost. Each
   closure's reason is sourced (station, date, reason, primary source, verbatim quote).
3. **Net-zero bill shown as reader-facing groups:** wind and solar subsidies; backup,
   storage and standby; long power lines (transmission); carbon tax. Layout only; totals
   unchanged.
4. **No ban on new coal.** When fossil Britain needs a new station it builds the cheapest of
   gas, coal (with the pollution abatement the law required) and nuclear, at the cost edition
   in force. The 2009 carbon-capture condition on new coal was climate policy and does not
   apply.
5. **Drax and other coal-to-biomass conversions stay on coal** (follows from item 2).
6. **Interconnectors kept as actual:** they are prudent redundancy and trade, not net-zero
   machinery.
7. Nuclear closes on actual dates (age); fossil Britain pays no carbon; Capacity Market only
   above fossil Britain's own backup; grid at pre-net-zero size plus renewal. Unchanged.

### 15.4 Richard's decisions after s23, 11 Oct 2026 (binding)

1. **Energy-saving obligations on bills are net-zero policy.** EEC, CERT, CESP, ECO and the
   Great British Insulation Scheme (the electricity share) go on the net-zero bill as their
   own line, group `schemes`; fossil Britain pays nothing for them. The Warm Home Discount is
   social policy, not net zero, and stays in both bills.
2. **Stations closed for more than one reason are tested, not assumed.** Richard's rule: a
   station that was losing money for commercial reasons closes on its real date; one that
   was losing money because of any environmental payment keeps running in fossil Britain.
   The test: over the three years before its actual closure, the station's margin in fossil
   Britain = actual wholesale price less the carbon in it, minus fuel, variable and fixed
   running costs, transmission charges and any pollution filters the law required.
   Positive: closure caused by carbon costs, the station keeps running (to any pollution-law
   or age limit). Negative: real date. Applies to the "mixed" coal rows and to coal rows
   marked "other" where a carbon cause is cited.

3. **Close calls (Richard, 11 Oct):** the margin test's sign decides; a station whose margin
   without carbon is negative, however narrowly, closes on its real date. Longannet
   (−£1m on £315m revenue) closes on its real date (2016). A station kept running whose
   margin turns negative once it must pay for the pollution filters the law required
   closes at the pollution-law deadline instead of fitting them (Rugeley: 30 June 2020).

4. **Fiddler's Ferry is `mixed`, not `net_zero_policy` (Richard, 12 Oct).** SSE's own
   announcement gives climate policy and failed Capacity Market auctions (losses of about
   £40m in FY18/19) together, and BEIS's 2016 table confirms the auction record. Both
   entries (unit 1, 485 MW, Mar 2019; units 2–4, 1,510 MW, Mar 2020) take the §15.4 item 2
   margin test like every other mixed closure.

### 15.5 Richard's decisions on the hostile review (s25), 12 Oct 2026 (binding; override §15.3 item 1)

1. **Merit-order correction back in the central case.** Fossil Britain buys the output of
   the plant real Britain had, plus kept nuclear, imports and pumped storage, at the actual
   wholesale price, which wind and solar pushed down. The central case adds the published
   uplift (Shao et al. 2022 cross-check, the smaller of the two estimates, about
   £18.9/MWh in 2025) to that market-priced power. The engine's own supply-stack estimate
   is the high-side sensitivity. Richard: "we can afford to concede the point".
2. **Gas-price feedback in the central case.** Fossil Britain burns more gas than real
   Britain, so its gas price is higher, by a published short-run price elasticity
   (central 0.16, range shown), applied to every MWh whose cost depends on the gas price.
   The elasticity sources are stored in `data/raw/` before use.
3. Fixes from the review adopted without further decision: kept coal capped at the best
   recorded GB coal-fleet load factor (65%, DUKES 5.10.B); no silent fallbacks (coal
   efficiency 2025 from the 2015–2023 fleet mean, every fallback disclosed and tested);
   generators' share of TNUoS (all years) and of BSUoS (before April 2023) removed from the
   net-zero lines; the fossil grid indexed by RPI as the price controls were; biomass CfD
   labelled as biomass; FiT at the levelisation cost; the "carbon" group split into carbon
   tax collected and carbon cost in the power price; every data file registered.

(Item 1's "plant real Britain had" now includes that plant's extra running, and item 2's central
0.16 is superseded: see §15.6 items 1 and 2. Item 2's word "short-run" is right for the v4-s37
central, Albrizio's 12-month pair; it was wrong only against v4-s36's citation of 0.16 to Krichene's
long-run table.)

### 15.6 Richard's decisions on the critic's review of v4-s36, 20 Oct 2026 (binding; decision 0144; v4-s37)

Richard Lyon, 20 Oct 2026: "Yes, take all the recommendations (headline about £141bn)", on the
modeller's decision sheet (card t_1a09bedf, first version). Every option not chosen is a named
sensitivity row in `figures.json` (`tools/figures_keys/sens_0144.py`).

1. **Extra running at the market price (1A; overrides §15.3 item 1 and §15.5 item 1 for the extra
   running).** The extra output of the plant real Britain had is charged what its actual output is
   charged, each month: actual price less carbon, plus the merit-order uplift, plus the gas-price
   feedback, in place of its fuel, running and gas-transport cost. Sensitivity row: the v4-s36 mix
   (`extra_running='cost'`).
2. **Gas-price feedback with its demand side (2A; supersedes the central 0.16 of item 2 above and
   decision 0033).** dP/P = dQ / ((e_s + e_d) × Q), Albrizio et al. (2022) equation 5, with
   Albrizio's own pair: supply 0.06 (Krichene 2005 Table 5, short-run) and demand 0.169 (Albrizio
   Table 2, EU-weighted), one (European) market. Sensitivity and range row: Krichene's world long-run
   pair, 0.16 + 0.45 = 0.61. Case B's "0.06" switch (decision 0048) is left as it was (supply only, no
   demand side); what it should mean under this formula is open.
3. **Uplift in the gas crisis (3A).** Shao et al. pooled stays central; the paper says the 2021-23
   uplift is probably low. Sensitivity row: the UCL short-run estimate for 2021-23 (preprint).
4. **Range ends (4A).** The engine's four-block stack estimate leaves the range for the methods page
   (kept as a sensitivity row); the feedback row is the paired 0.61; each printed range end carries
   its switch's name.
5. **Labels (5a, 5b A).** The carbon rest is "carbon in the power price not collected as UK carbon
   tax (the rest)". The headline is "Extra cost of net zero on electricity bills, paid by
   bill-payers". Sensitivity row: B's measurable part (carbon receipts and VAT netted out, Reliable
   Britain's non-power gas cost counted), labelled a partial whole-Britain view.
6. **Cottam (6).** `mixed`, closes on its real date (30 September 2019), abatement null; the §15.4
   item 2 margin test is negative in every year and zone (`work/s37-cottam/margins.md`).
7. **Energy-saving schemes (7A).** The line stays, stated as one-sided (Reliable Britain is priced on
   the demand the schemes lowered without paying for them). Sensitivity row: the line out.
8. NOTEs 8, 9, 11(a)-(c) and option 7C go to the v1.1 list; NOTE 10 is the tests of
   `tests/test_s37_0144.py`.

### 15.7 Richard's decisions for Reliable Britain corrected, 21-22 Oct 2026 (binding; decisions 0159-0170; v4-s39)

Recorded from the decisions folder (`reports-programme/programme/decisions/`); his words for 0164-0170 were relayed by
the chief-executive and checked against his own words by the harness-keeper (card t_e62f8358, rule 0046). Overrides
§15.6 item 3 for May 2021-Dec 2023. Each is central in v4-s39 and tested in `tests/test_v4_s39_central.py`.

1. **Rugeley (0159, "A we have to fix it.")** 1,006 MW (DUKES 2004-16), TNUoS zone 18 (C-005, C-007); the same
   last-edition rule for Barry, Fawley, Deeside, Ironbridge (900 MW, 0169 "a") and Uskmouth (C-009).
2. **Coal (0163, "Agree to all. Yep.")** M2 closure test at the road's own coal load factor; M3 (a) kept coal paid
   its fixed cost less its margin; M4 filter running cost in the price; M6 gas burn both ways in the feedback.
3. **2021-23 uplift (0164 and addendum, "b")** M9 B, direct coefficients re-estimated on outturn, May 2021-Dec 2023;
   Jan-Apr 2021, 2002-20 and 2024-25p keep Shao. The UCL row stays on the methods page; M10 a sensitivity row.
4. **Coal hours (0166, "As long as it was lawful, then it's legitimate. Approved.")** Every coal station, kept and
   existing, on its real permit hours, incl. the 2011-14 LCPD opt-outs and the kept LCPD stations held; H2 2020 pro
   rata; SCR-instead not used; the 1,500-hour route a check row only (C-011).
5. **0167** M7 "A" (carbon at the merit-order marginal plant from 1 Jan 2009); M8 "Approve." (MID half-hour shape,
   both Britains, from 12 Sep 2016 SP32); generators' share "a" (net-zero part counted, way 2); DUoS "a" (no
   defensible share found, t_b6e33391: not counted).
6. **0169** CCL line below zero kept ("a"); RO mutualisation "a" (counted in the RO; not already inside NZ2,
   t_b1fe22de; received, scheme-year basis).
7. **0170** Measure (c), the steelman frame, printed from release keys (`dup_*`); P1, P2, P5 OPEN (provisional
   choices flagged in each key), P3 ruled by 0167, P4 a limitation, P6 inside the frame.

### 15.8 Richard's decision on the input-audit finds, 24 Oct 2026 (binding; decision 0195; v4-s42)

Recorded from `reports-programme/programme/decisions/0195-rb-v4-s42-input-audit-fixes-yes-to-all-three.md`; his words
read first-hand in the chief-executive's chat by the research-director (rule 0046): msg 8539, "And of course we're
fixing these before issueing the technical paper at rev 1."; msg 8676, "yes to all three". Each is central in v4-s42 and
tested in its own `tests/test_*audit*.py` file and `tests/test_bsuos_fy2010_mbss_2011.py`.

1. **The seven fixes** A1 (Kilroot coal 2010-11 520 MW), A2 (NI CCGT 2006 1,036 MW, Coolkeeragh counted), A3 (gas
   transport 2021-25 at National Gas's published rates), A4 (2025 on EGC 2023), A5 (2011 gas plant on PB 2011), C1 (UK
   ETS revenue 2016 £342.2m), D1 (balancing FY2010/11).
2. **D1 basis (i)**: MBSS March 2011 "TOTAL (excl TLIC)" before the Net Imbalance Adjustment, £584.2m external,
   FY2010/11 £685.78m in all. Basis (ii), NIA netted, not taken.
3. **Wind 2002-08 on the UK (including Northern Ireland) basis**, a declared basis (B1, GB-only wind, not taken).
4. **Cost editions follow the stated rule of §4.3**; the §4.3 table rows for 2011 and 2025 corrected to match.

Open, stated, not ruled: the 2002-04 NI station list behind A2 (Q-0195-A: the nearest-year rule, unchanged, takes the
2006 list, so Coolkeeragh is deducted in 2002-04; ruled in decision 0197, §15.9, v4-s43); the A5 price base (2011 taken, 2010 the same in print); coal 2011 on
Mott MacDonald 2010.

### 15.9 Richard's decision on the 2002-05 Northern Ireland station list, 24 Oct 2026 (binding; decision 0197; v4-s43)

Recorded from `reports-programme/programme/decisions/0197-rb-q0195a-each-years-own-ni-list.md`; his words read first-hand
in the chief-executive's chat by the research-director (rule 0046): session 20261019_083633_7f0f53, msg 8982, about 13:08
BST, "each year's own list" (Q-0195-A option (b)).

1. **Each year's own list.** For 2002-05 the Northern Ireland stations taken off UK capacity are each year's own DUKES
   list: DUKES 2002 and DUKES 2003 Table 5.10 entered from the archived editions (`data/raw/dukes_s43/`), DUKES 2004
   and DUKES 2005 from their own sheets of the stored DUKES 5.11 workbook, read by station name (no region column).
   The nearest-year fill is no longer used for those years. From 2006 nothing changes. Tested in
   `tests/test_ni_own_lists_0197.py`.
2. **Classed as each list prints it.** A loosely labelled station is followed as printed and stated (Ballylumford
   "oil/gas" in DUKES 2002-04, NI 'other'); how loose old labels should be classed is not decided by 0197, and any
   such case that moves a printed figure beyond the calibration keys goes to Richard.

## 16. To source before the build

1. DUKES 5.6 (generation by fuel, annual) and Energy Trends 5.1 (quarterly), for nuclear and
   pumped storage 2002–2015.
2. ONS CPIH L522 and RPI CHAW, stored in `data/raw/ons/`.
3. Mott MacDonald 2010 OCGT table; PB 2012/DECC 2012 parameters; EGC 2025 efficiency basis
   (HHV/LHV); DTI 2006 Energy Review cost set (The National Archives).
4. BSUoS cost totals FY2006/07, 2010/11–2012/13, 2014/15–2015/16 (MBSS March issues);
   NGC IBC FY2004/05 target and outturn.
5. TNUoS GB totals FY2005/06–2009/10 and 2017/18–2019/20.
6. RIIO-T1 and RIIO-T2 non-load-related allowances; TPCR4 asset replacement allowance.
7. DUKES 4.1 / Energy Trends 4.1 natural gas demand (feedback threshold).
8. DEHSt 2008–2011 sale prices (EUA cross-check).
9. Ofgem 2025-26 RO obligation level and buy-out price (provisional 2025 row).
10. Ofgem pre-2010 wholesale electricity series (decision 1a); GB national reports
    2007–2012 (1b).
11. EGL monthly receipts (already in `hmrc/s18c-HMRC_NS_Table_Sep2026.ods`, sheet
    `Receipts_Monthly`; reader only).
12. For decision 7i(i) only: a national same-in-both series.

## 17. Out of scope

- The 2022–23 Energy Price Guarantee and Energy Bills Support Scheme: excluded from both
  bills (brief §3), stated on the page.
- The Ofgem household receipt, the 2,500 kWh subtraction, the goods layer, the cautious
  zeros (brief §6).
- A forward view to 2030 (not in the brief).
- Gas-price feedback as a modelled price change: only the threshold (brief §5.4).
- Household gas bills.

<!-- STRAND COMPLETE -->
