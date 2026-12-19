# Changelog: gas-counterfactual engine releases

## v4-s49 (19 Dec 2026; Consolidated Hardening Pass — H1/C-3 GB actual gas burn, M-1/M-3/M-6/M-16/N-5; all v4-s44..v4-s48 forward-model keys preserved)

**What changed.** Implements the consolidated `v4-s49` hardening pass on top of `v4-s48`:

- **H1 / C-3 (GB-scaled actual power gas burn in `gas_feedback`):** Scales UK DUKES 5.6.A Major Power Producers gas burn to Great Britain using the archived primary DUKES 2026 Table 5.8.A Great Britain share of UK MPP gas-fired capacity (`(England & Wales + Scotland) / UK`, 99.5% in 2002, 96.2–97.5% in 2003–2023, 95.0% in 2024–2025). Moves the 2002–24 electricity gap by **−£2.498bn** (£112.544bn → **£110.045bn**) and the Whole GB Energy Bill gap by **−£4.952bn** (£94.235bn → **£89.283bn**).
- **M-1 (Combined low includes `kept_price="actual"` + UK-unilateral combined low):** Adds `kept_price="actual"` to `combined_scenario_settings()` `low_s` (£96.915bn → **£79.541bn**; combined high **£131.710bn**) and exports the coherent UK-unilateral combined low bound (`headline_uk_unilateral_combined_low_gbp_bn`: **£54.009bn**).
- **H2 / M-3 (`src/gascf/measure_m9.py` shipped openly + crisis regression sensitivities):** Promotes `work/t_99299395/measure_m9.py` into `src/gascf/measure_m9.py` so it ships inside public releases; exposes M9 wind (−4.0853, 95% CI [−4.6549, −3.5156]) and solar (−5.6857, 95% CI [−9.2369, −2.1346]) coefficients, uplift ratio R (2.8159, 95% CI [2.2445, 3.3874]), exact joint 95% CI headline range (**£100.939bn** to **£119.151bn**), peer-reviewed Shao-every-month headline (**£135.550bn**), and `m9_ratio_mayon` headline (**£100.383bn**).
- **M-6 (Carbon pass-through sensitivities):** Exports gas-only marginal plant headline (**£101.399bn**, −£8.646bn vs central) and 80% carbon pass-through headline (**£94.045bn**, −£16.000bn vs central).
- **M-16 (Consistent 2022–23 LNG bottleneck on power-station + non-power gas):** Applies the Albrizio demand-only elasticity (`e = 0.169`) in 2022–23 consistently inside `gas_feedback` for power-station gas as well as non-power gas (electricity gap: **£106.386bn**, 2022: **−£2.921bn**; consistent Whole GB Energy Bill: **£81.966bn**, 2022: **−£13.022bn**).
- **N-5 (Jan–Apr 2021 statutory carbon-market gap tag):** Explicitly tags Jan–Apr 2021 in `carbon.c_marg_monthly()` with `regime="statutory-gap"` and an explanatory `note` while preserving £0 allowance price and CPS (£18/tCO₂).

**Headlines (2024 CPIH prices):** Electricity gap 2002–24: **£110.045bn**; 2022: **−£0.385bn**; 2024: **£8.249bn**; 2025p: **£9.599bn**. Whole GB energy bill 2002–24: **£89.283bn**. UK-unilateral policy 2002–24: **£78.166bn** (whole energy bill **£57.403bn**). Renewables net cost `dup_c`: **£17.354bn** (`dup_c_own_bills_per_household_gbp`: **£265.38/hh**). OAT range: **£94.921bn** to **£117.277bn**. Every `v4-s44`..`v4-s48` forward-model projection key (`fwd.*`, `grid.stations_share.*`, `road.eesop_level.*`) is preserved unchanged.

## v4-s48 (18 Dec 2026; Pre-Crisis Remediation Phase 1A — Rulings D1–D4 and bugfixes M1-04/05/06/07/09/13; all v4-s44..v4-s47 forward-model keys preserved)

**What changed.** Implements the approved Pre-Crisis Phase 1A remediation on top of `v4-s47`:

- **M1-04 (`GO1k` & `station_load` signed HH MID shaping):** Replaces unsigned `MonthSums.add` with exact signed half-hourly `sum(w * p8)` shaping (`SignedMonthSums`) for `r.kept` and `r.station_load`, restoring exact `NZ1 == GO1 + GO1k` conservation (`<£0.001m` every year 2016–2025).
- **M1-13 (LEC GB double-scaling):** Removes redundant `* gb` from `nz8_lec` (Ofgem GB LEC volumes are already GB-only).
- **M1-06 (`NZ5` kept-coal CM alignment):** When `kept_coal_pay != "full"` and kept coal earns its margin in GO1 (paid £0 fixed cost), `kept_coal_gw` is included in Reliable Britain's notional CM obligation (`NZ5` 2002–24: £0.326bn).
- **M1-05 (Locational generator TNUoS pass-through):** Central `gen_nz_charge="bsuos_only"` restricts wholesale pass-through deduction to volumetric pre-April-2023 generator BSUoS only (£4.463bn 2002–24, 2024 prices; TNUoS £0.000bn); `"fossil_price"` and `"none"` remain named options and `"none"` is added to `SWITCHES`.
- **M1-07 (`firm_capacity`) & M1-09 (`balancing.py`):** `gasonly_by_type_derated_gw["ccgt"]` now exports total de-rated CCGT (existing + new) alongside `ccgt_existing` and `ccgt_new`; `firm_capacity_nz_gw_2024` notes CM-obligation-only scope; `balancing.fy2025_estimate` fixes the Jan–Mar 2026 leap/year boundary bug.
- **Ruling D1 (Biomass MOE & CPIH-indexed Shao slopes):** Includes removed baseload biomass GW (`BIOMASS` + pre-2017 `OTHER`) in the MOE equation; CPIH-indexes Shao et al. (2022) nominal 2009–2020 slopes outside 2009–2020 (base = 2009–2020 mean CPIH); uses three equal-MW vintage CCGT heat-rate tranches (H/F/E class conserving harmonic mean efficiency) so peak 2024 HH uplift stays below £200/MWh (£192.28/MWh).
- **Ruling D2 (Non-power gas & Whole GB Energy Bill paired headline):** Fixes `non_power_gas.py` 2025p (`!= 0`) and 2002–03 net exporter sign flip; exports paired Whole GB Energy Bill (Electricity + Gross Non-Power Gas) headlines (2002–24: £94.235bn; 2022: −£7.297bn; 2024: £5.519bn; 2025p: £6.963bn; negative years `[2012, 2021, 2022, 2023]`) and a 2022–23 NW Europe LNG-bottleneck (`e_s = 0`, `e = 0.169`) sensitivity (£90.707bn; 2022: −£9.846bn).
- **Ruling D3 (EU ETS visibility, `GO1k` EU import carbon, UK-unilateral & welfare reconciliation):** Retains EU carbon inside net EU interconnector imports in `GO1k`; exports a co-equal UK-unilateral policy scenario (EU ETS 2005–2020 retained in both worlds: £80.664bn electricity, £62.355bn whole energy bill), exact EU ETS (£32.427bn) / UK ETS (£23.385bn) / CPS (£27.047bn) breakdown of `NZ1c` (£82.860bn), and includes HMRC Electricity Generator Levy receipts (CY2023–24: £2.215bn) in `5bB` / `welfare_net_tax_2002_24_gbp_bn` (£74.464bn).
- **Ruling D4 (IED symmetry, seasonal CCGT maintenance, Krichene 1974–2004, combined range, own-bill renewables key & Ofgem GB RO share):** Applies EU IED 1,500-hr NOₓ caps symmetrically to Drax 1–4 and Lynemouth (`route_1500`); applies seasonal CCGT maintenance derating (80% Apr–Sep / 88% Oct–Mar); promotes Krichene 1974–2004 (`e = 0.27`) and `closures="actual"` into ranked `SWITCHES`; exports multi-parameter Combined Scenario Range (£96.915bn to £133.806bn), `dup_c_own_bills_per_household_gbp` (£302.22/hh vs whole-economy £791.50/hh), fixed `kept_price` plain labels, and Ofgem GB share of UK ROC obligations (~98.84%) for `NZ2`.

**Headlines (2024 CPIH prices):** Electricity gap 2002–24: **£112.544bn** (−£27.767bn vs `v4-s47`'s £140.310bn); 2022: **−£0.119bn**; 2024: **£8.374bn**; 2025p: **£9.738bn**. Renewables net cost `dup_c`: **£19.852bn**. OAT range: **£97.419bn** to **£119.776bn**. Every `v4-s44`..`v4-s47` forward-model projection key (`fwd.*`, `grid.stations_share.*`, `road.eesop_level.*`) is preserved unchanged.

## v4-s47 (29 Nov 2026; a correction to the past years: power stations' share of the grid charge taken off the normal system's grid onshore only; figures move)

**What was wrong.** Power stations pay part of the high-voltage grid charge and pass it on through the price of
power, so the model takes their part off both systems' grids before comparing them. To v4-s46 the share taken off the
normal system's grid (GO5) was power stations' share of NESO's whole charge, the same as the real system's (NZ7). From
the 2010/11 charging year the whole charge includes the cables that connect offshore wind farms to shore, which those
farms pay for through their own offshore local tariffs, and the normal system has no offshore wind. So too large a
share came off the normal system's grid: its grid was too cheap, the grid line too large, and the sum taken off the
normal system's price of power for the net-zero part of power stations' grid charges too small, by the same amount.

**What changed.** The normal system's grid now takes off power stations' share of the onshore network's charge: their
charges less the offshore local tariffs' revenue, over the whole charge less its offshore part, each charging year
2010/11 to 2025/26 read from its saved NESO document, and each calendar year a quarter of the charging year before
and three quarters of its own. Before 2010/11 nothing was offshore and the share is the same. The real system's grid
keeps the whole charge's share. The sum taken off the normal system's price of power is made from the same grid, so
the power line rises by almost exactly what the grid line falls, and the headline barely moves. Four charging years
(2010/11, 2011/12, 2018/19 and 2020/21) print no revenue from offshore local tariffs: it is taken as 75% of each
year's printed offshore revenue, by NESO's own rule in its Final TNUoS tariffs for 2016/17 ("Typically 75% of
offshore revenues are recovered from offshore local tariffs."), and those years, and the calendar years that take
part of one, are labelled estimated; the engine's list of fallbacks gains them.

**By how much** (before, the released v4-s46 figures; after, this release; £bn in 2024 prices, 2002 to 2024 unless
said):

- `grid_line_2002_24_gbp_bn`: £14.55bn to £12.11bn.
- `go5_2002_24_gbp_bn`: £36.01bn to £38.45bn.
- `renewal_allowance_2002_24_gbp_bn`: £4.04bn to £4.47bn.
- `wf_power_before_carbon_gbp_bn`: -£92.17bn to -£89.72bn.
- `dup_cost_gen_share_tnuos_gbp_bn`: £4.05bn to £6.50bn (with the balancing part, unchanged at £4.46bn, power
  stations' share before VAT rises from £8.51bn to £10.96bn).
- `headline_2002_24_gbp_bn`: £140.312bn to £140.310bn.
- `gap_2024_gbp_bn`: £13.2992bn to £13.2984bn.
- `gap_2025p_gbp_bn`: £15.3399bn to £15.3395bn.
- `nz7_2002_24_gbp_bn`: £50.56bn to £50.56bn (the real system's grid does not move).
- `road.unit_cost.2025.real`: £91.87 to £90.69 per MWh (each year's unit cost from 2010 falls, the cut on the price
  of power being larger).
- The normal system's 2025 grid rises by £314.8m in 2024 prices.

In all, 185 of the 683 keys Reliable Britain's figures were cut from move (each to the value of a trial run of the
same correction made on v4-s43's code), the 16 unit costs of 2010 to 2025, the engine summary's list of fallbacks
and its central settings, the parameters table and the change log (both below); every other key is unchanged in value
and words (`tests/test_no_v4_s46_figure_moves.py`, against `out/figures/v4-s46.json` with no family excused). The
Clock export is v4-s46's: the Subsidy Clock's grid keeps power stations' share in.

**The setting.** The share taken off the normal system's grid is one new central setting, `go5_stations_share`:
`onshore_only` in this release, `whole` (power stations' share of the whole charge, as to v4-s46) rebuilding the
earlier releases; no sensitivity, one-at-a-time, method or held row sets it, and it adds one row to
`annex_c_parameters` and one central setting to `annex_c_engine_summary`.

**The change log.** `annex_e_change_log` gains this release's step, the headline as cut less the same build on the
setting's earlier value: -£0.0017bn (£140.312bn to £140.310bn), so the remainder it leaves unexplained is v4-s46's
again, £0.0009bn.

**The forward keys.** Every forward value is unchanged: the forward model starts from v4-s43's released run file.
The v4-s46 entry said that the keys with power stations' share of the whole charge taken off join Report No. 1's 2025
line exactly and that the keys on the onshore-only share stand £314.8m above it. That is no longer so: Report No. 1's
2025 line as now corrected is the onshore-only base, so the keys on the onshore-only share join it exactly, and the
keys with the whole charge's share taken off start from the 2025 charge as first published, £314.8m below it. In
the same way, the first and third join tests compare the forward model with Report No. 1's 2025 cost of power (its
power line plus its kept output) as first published, £23,871.6m in 2024 prices; as now corrected it is £314.4m lower,
the correction taking a larger sum off the normal system's price of power for the net-zero part of power stations'
grid charges (`fwd.check.no1_power_2025.corrected_gbp_m`, `fwd.check.no1_power_2025.step_gbp_m`, read from the run's
own 2025 rows). The words say so: the label of the 50 grid keys with the whole charge's share taken off, the notes of
the 190 keys on the onshore-only share, the label of the onshore-only base's check, and five sentences
(`fwd.words.networks.grid`, `fwd.words.join`, `fwd.words.networks.grid_onshore_share`, `fwd.words.join.j1.result`,
`fwd.words.join.j3`). The figures writer prints the new notes and the two checks only for a run whose past years are
corrected, after checking that the run's own 2025 grid is the onshore-only base, that the cost of power the join
tests compare with is the one first published, and that the run's own is lower.

**New keys (115).** By calendar year, 2002 to 2025, power stations' share of the whole charge by the calendar rule
(`grid.stations_share.whole.cy.<year>`; the real system's grid takes the share off charging year by charging year, so
its share of a calendar year's charge differs from this by up to 0.28 points, in 2021) and the share taken off the
normal system's grid (`grid.stations_share.normal.cy.<year>`); both by charging year, 2009/10 to 2025/26, the share
each grid takes off that year's charge (`grid.stations_share.whole.fy.<year>`, `grid.stations_share.onshore.fy.<year>`);
offshore local tariffs over the offshore part of the charge in the twelve charging years that print both
(`grid.stations_share.offshore_local_ratio.fy.<year>`) with its lowest and highest, 2023/24 left out
(`.printed_min`, `.printed_max`); NESO's 75% (`grid.stations_share.rule_ratio`) and its sentence
(`grid.words.stations_share.rule`); the estimated years in words (`grid.words.stations_share.estimated_years`); and
the weak points below (`grid.stations_share.weak.printed_generators.fy.2021`,
`grid.stations_share.weak.later_offshore_history.fy.2020` and `.later_offshore_history_low.fy.2020`,
`grid.stations_share.weak.estimated_low.fy.<year>` and `.estimated_high.fy.<year>` for the four estimated charging
years, `grid.words.stations_share.weak_points`); the offshore row less the offshore owners' own revenue in 2023/24 and
the largest either way in the other years from 2014/15 (`grid.stations_share.offshore_owners_gap.fy.2023`,
`.others_max`): 113 keys, read from the run file's `stations_share` block, never worked out again. And the two checks
of Report No. 1's 2025 cost of power above.

**Weak points.**

1. In six charging years (2010/11 to 2013/14, 2017/18 and 2021/22) power stations' part is the printed share times
   the whole charge, so that the share taken off the real system's grid and the one taken off the normal system's
   start from one number. For 2021/22 NESO also prints power stations' revenue, £774.0m: on it the onshore-only share
   would be 12.62%, not 12.59%, so the normal system's grid would be a little cheaper.
2. The offshore revenue of 2018/19 is a later table's record of the forecast made when that year's tariffs were set;
   every later table that prints it gives it within £0.1m, so no second figure sizes it; a larger figure would make
   the share lower. Weak point 4 gives its size on the 75% rule's range.
3. The offshore revenue of 2020/21 is that year's own document's, £431.5m, net of an interconnector's contribution;
   the later tables' records for the year disagree, £443.8m, which would make the share 1.75%, and £387.0m, which
   would make it 3.45%, so the 2.13% used could err either way (a higher share makes the normal system's grid
   cheaper, a lower one dearer).
4. The 75% rule: in the charging years that print both, offshore local tariffs were 0.73 to 0.79 of the offshore
   revenue, 2023/24 apart (1.02), whose offshore row nets off £180.8m for the interconnectors; in the other years
   from 2014/15 the offshore row is within £37.1m of the offshore owners' own revenue. At the highest and the lowest
   of that range the share is 26.49% to 26.55% in 2010/11 (26.53% used), 23.77% to 24.15% in 2011/12 (24.04%
   used), 7.55% to 8.38% in 2018/19 (8.15% used) and 1.34% to 2.44% in 2020/21 (2.13% used).

The forward model's notes follow, made by `python -m tools.forward_notes <run file>` from the figures file, so every
figure in them is read from its key.

<!-- v4-s47 notes: made by tools/forward_notes.py, do not edit by hand -->
### What the forward model is

Report No. 1's engine builds the normal system (Britain's electricity with no climate policy and no carbon price) from what actually happened, so it stops at 2025. The forward model carries that system on from 2026 to 2050, year by year, for Report No. 3. It starts from Report No. 1's own 2025 (its volume, its fleet, its kept nuclear, imports and pumped storage, its networks) and runs Report No. 1's own method, the like-for-like fleet, with only what does not exist after 2025 replaced: demand follows, on route a, the Climate Change Committee's Balanced Pathway (its baseline plus what the pathway adds less what it saves), the things counted being what it adds, and in case b a straight line to UK FIRES's 2050 figure, each shaped by the Committee's hourly curves; there is no market price after 2025, so each hour's price is the running cost of the dearest plant running, with no carbon and no scarcity premium; stations are kept or closed by whether keeping them is the cheaper way to meet the reliability standard; new plant is sized afresh each year on what the plant Britain has cannot meet; wind and solar are built only where their cost with their backup is below a new gas station's; networks grow with the peak and balancing with the volume. It is run for two routes, five demand cases and nine settings: 50 runs.

Five inputs of every run are fixed, held in one input file and read like any other input: Sizewell B closes in 2035, its closing date without the subsidy contract that would extend it to 2055, since nothing that exists only through a subsidy contract is in the normal system; every station, whether Britain has it already or it is new, runs in order of its running cost, cheapest running cost first; each case is grown from its own 2025 demand, so the things are only what is added after 2025; the heat part is not scaled to the government's plan; and the route's demand is the Balanced Pathway's own, with the things counted in full. The other value of each (Sizewell B running to 2055; the plant Britain has before new plant; each case grown from the route's whole demand in 2025; the heat part scaled to the plan; the route's demand the baseline plus the increases only, or the things the increases less the decreases) is built and tested but in no released run. Every whole-run figure here is on the five fixed inputs; the first and third join tests are given under both orders. The readings in force, in words: Each case's electricity is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case starts from 2025 as it was and the things are only what is added after 2025. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. The route's demand is the Balanced Pathway's own (the baseline plus the increases less the decreases); the things are the increases, counted in full, and the system without them keeps the decreases.

In route a's whole demand in the central setting, the normal system's whole yearly cost is £33,913m in 2026, £38,607m in 2030 and £72,508m in 2050 (2024 prices); the price that stands in for the market price is £65.54 per MWh in 2026 and £54.73 in 2050; the cost of the things' electricity is £33,658m in 2050.

### J1: the join on 2025's own inputs

The forward rules for pricing and running the plant are run for 2025 on the load the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station load, pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel prices, the cost set in force in 2025 (EGC 2023) and Report No. 1's reliability standard alone, and compared with Report No. 1's 2025 as first published (its power line plus its kept output, £23,871.6m in 2024 prices; £314.4m less as now corrected, the correction taking a larger sum off the normal system's price of power for the net-zero part of power stations' grid charges).

(a) Volume, the peak the fleet is sized on and the firm capacity it needs, each within 1%: under either order 0.0%, 0.0% (47.540 GW) and 0.0% (44.088 GW). Passed.

(b) The difference in the cost of power, the forward rules' less Report No. 1's, split into five causes, each switched one at a time in this order and given as the part of the difference it accounts for:

- the plant Britain has first: difference -£4,446.0m; (1) the stand-in price in place of the actual price less carbon on the plant Britain has, hydro and kept output +£4,224.9m; (2) no merit-order uplift -£5,748.6m; (3) no gas-price feedback -£2,924.9m; (4) yearly in place of monthly fuel prices +£1.3m; (5) the keep-or-close rule +£68.5m; remainder -£67.1m, 1.5% of the difference. Passed (under 5%).
- every station cheapest first: difference -£5,161.8m; (1) +£3,042.9m; (2) -£5,748.6m; (3) -£2,924.9m; (4) -£39.8m; (5) +£445.2m; remainder +£63.5m, 1.2%. Passed.

Two further differences, measured beside and outside the five (the forward rules' cost less the same with Report No. 1's way): station load in the fleet's load with its cost taken off, against none, +£315.4m and +£65.0m (the two orders); hydro taken off the load before the plant Britain has rather than off its output, -£300.1m and -£73.8m.

(c) The difference per MWh: -18.6% (the plant Britain has first) and -21.6% (cheapest first). Both are beyond the design's 10% line, which sent the result with its causes for a decision before the release; the step was accepted, and is printed here with its causes. Most of it is the two parts of Report No. 1's road to 2025 that the forward model does not carry after 2025, the merit-order uplift and the gas-price feedback, against a stand-in price higher than 2025's actual price less carbon.

This test was first run on 2025's actual customer demand (national demand plus embedded wind and solar) with nuclear, imports and pumped storage placed by the forward model's own rules; on that run (a) and (b) failed, and the test was then run on Report No. 1's own load as above, a change made after the first result. The first run is printed beside, under its own name. It mixes the forward demand rule, which the second join test measures, into the first: the sizing peak comes out -12.5% from Report No. 1's, the remainder 8.8% of a difference of -£5,197.5m, and the cost per MWh -21.8%.

The run above on Report No. 1's own load hands the forward rules Report No. 1's own sizing peak, so it cannot test the forward rule for the peak; and with the fixed amount below, the second join test passes by construction. The one result that tests the forward rule for the peak on 2025's real demand is the forward rule with the fixed amount added, on 2025's actual customer demand: 51.39 GW against Report No. 1's 47.54 GW, 8.1% high (the firm capacity needed 9.4% high). In plain words: on 2025's real demand, the forward rule with its fixed amount asks for more firm plant than Report No. 1 counted in 2025.

### J2: the forward demand rule

The 2025 curve the forward rules make (the Committee's 2025 shape scaled to Report No. 1's 2025 volume) must give a sizing peak and a firm requirement within 5% of Report No. 1's. As the design first had it, it gives 37.76 GW and 33.58 GW, 20.6% and 23.8% low: it fails. Most of the gap is what the forward curve leaves out at the peak that Report No. 1's own series counts: exports 5.06 GW, station load and pumping 0.77 GW, pumped storage run at full output 2.05 GW, nuclear run flat 0.19 GW, and the curve's own peak 1.71 GW. With those held at their 2025 size, a fixed 9.78 GW added to every year's sizing peak, it gives 47.54 GW and 44.09 GW, 0.0% low: it passes. The runs use the second.

### J3: the step from 2025 to 2026

The step in the cost of power (power plus kept output) from Report No. 1's 2025 as first published to the forward model's 2026 (route a, whole demand, central), split one part at a time:

- the plant Britain has first: from £23,871.6m to £19,076.7m: the pricing rule (the forward rules on 2025's own inputs) -£4,446.0m; the fuel path (the government's 2026 reference fuel prices and the 2026/27 gas transport charges in place of 2025's actual) -£629.6m; the cost set (the 2026 price list in place of EGC 2023) +£944.9m; demand (2026's curve, with nuclear, imports and pumped storage placed by the forward rules and the sizing peak joined) -£664.3m.
- every station cheapest first: from £23,871.6m to £19,076.7m: the pricing rule -£5,161.8m; the fuel path -£520.7m; the cost set +£871.5m; demand +£16.1m.

### R2: the fleet it starts from

The plant Britain has at the start is Report No. 1's 2025 fleet block by block: coal 8,401.0 MW, combined-cycle gas 29,946.0 MW, other gas 2,557.4 MW, oil 994.7 MW; the station list (DUKES 2026 Table 5.11) is scaled to add to each block (by 1.007, 1.329, 1.364 and 1.000), since the blocks are Table 5.7's major power producers at the end of December with mixed and dual-fired plant in other gas. Britain's real 2025 fleet by kind, from the same table: combined-cycle gas 29,747 MW, single-cycle 2,534 MW, conventional steam 120 MW, nuclear 5,883 MW, onshore wind 12,151 MW, offshore wind 16,625 MW, solar 6,160 MW, bioenergy 3,838 MW, hydro 1,467 MW, pumped storage 2,900 MW.

### R3: wind and solar built on merit

With the merit build off, no wind or solar is built in any year. In the central setting, the wind and solar standing in 2050 is 0.00 GW against 0.00 GW with it off: at the reference fuel prices no wind or solar passes the test in any year (in 2030 onshore wind's cost with its backup is £81.19 per MWh, offshore £93.76, solar £95.65, against a new gas station's £60.60). Where something is built (the high fuel prices: 37.08 GW standing in 2050; the low end of the government's 2020 wider system costs: 84.61 GW), every year's build passes the test at the share it brings, stays within 30% of the volume and within each technology's largest one-year addition.

### The design's weak points, as built

Each is an assumption of the model's own; its direction is on Report No. 3's total where known.

1. The stand-in price is the dearest running plant's cost with no scarcity premium: it errs low, so the normal system's power is cheaper: lowers the total.
2. Keeping or closing: a station is kept, and paid its shortfall, while the standard needs it and it is cheaper than a new open-cycle station; closures take effect the year after. It replaces actual closing dates and a margin test at actual prices. Direction unknown. As built, in every run at the whole demand, no existing combined-cycle station closes before the end of 2050, and none closes at the end of 2050 under the high fuel prices either.
3. Station lives (25 years for gas, 35 for coal, 25 for oil) and the life-extension cost: gas stations past their life bear a published gas figure; coal and oil bear none in the central setting, so coal stays longer and the normal system is cheaper: lowers the total.
4. No gas-price feedback after 2025: the normal system's power cheaper: lowers the total.
5. Yearly fuel prices: small; direction unknown.
6. Interconnectors and pumped storage held at 2025: unknown.
7. The United Kingdom's demand growth applied to Great Britain: unknown.
8. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. Unknown.
9. One weather year of the Committee's curve, carrying its own managed charging, and straight lines between its printed years: a peakier real shape raises both sides' peaks alike.
10. The demand curve without the things keeps today's shape, and a case with one part removed blends the two curves by that part's share of the things' energy: heat's share of the peak is understated and road's overstated; it moves the split between heat, road and the rest, not their total.
11. The parts take the increases, subsector by subsector; the route's demand is the Balanced Pathway's own, so the decreases (4.9 TWh in 2025, 17.9 in 2030 and 22.8 in 2050 (UK)) are in both runs and the system without the things keeps them: the things are counted in full, larger than the CCC's own net figure. Gross parts are set against a final-demand total; commercial and public heat sit in the rest. Beside it, route a's whole demand in 2050 is 692.2 TWh against the Balanced Pathway's own 682.4 TWh final and 692.0 TWh gross demand.
12. Case b's straight line to FIRES's 580 TWh, FIRES's supply against the Committee's final demand, its Figure 1.14 mapped by label: unknown.
13. The standard under the central setting is the larger of Report No. 1's rule and the 1987 cold year's peak; without it the normal system would be held to a lower standard than the route: with it, unknown.
14. The share of wind and solar is read for all of them together: 30% is reached sooner, so the build is smaller.
15. Wind and solar sit as a flat block, with no profile cost: the build is larger.
16. The order within a year: small. The yearly ceilings: a slower build.
17. NEA's backup figures taken in 2011 prices: unknown.
18. Offshore wind's connection taken to be in its use-of-system charge, so NEA's connection row is left out: if not, offshore wind is cheaper here than it should be and the build larger.
19. Networks scale with the peak: if they grow less, the normal system's networks are dearer here: the cost above them smaller (lowers the total), the things' electricity dearer (raises it).
20. Local wires' 2025 base includes their price control's net zero spending: the normal system dearer: the total smaller.
21. Balancing grows with the volume: raises the normal system's balancing.
22. Suppliers' own costs flat per household: unknown. Metering nil above legacy metering: the normal system cheaper: the total larger.
23. The build test is run at the investor's rate in every cost-of-capital option: a reading.
24. The standard's fixed terms (contracted interconnector capacity, the system's own unlisted firm plant) held at 2025; kept output and hydro spread flat; the Committee's capital costs read as 2023 prices; the merchant uplift taken at 1.5 points (its survey ran to 3: a higher uplift means a smaller build); spending on new fossil plant read as the rise in the new block; kept coal's permit limits held at 2025's: each unknown.
25. The road's unit cost of power to 2025 is per unit generated, station load included: slightly lower than per unit delivered: lowers the total.
26. When every station runs cheapest first, the new plant is still sized, and its mix of combined-cycle, open-cycle and coal plant still chosen, on what the plant Britain has cannot meet, as if it ran only after the existing plant: the mix is chosen for a running pattern it no longer has. Direction unknown.
27. Under the two settings that take the government's 2020 wider system costs, wind and solar keep the firm credit the central setting gives them while those costs are paid; the 2020 figures are measured against a nuclear plant, not against the fossil fleet, so the credit kept beside them may be too generous (not sized): in those two settings the normal system errs cheap.
28. Sizewell B closes in 2035, read as closed from 1 January 2035, since no month is published and the government's page has the new contract starting from 2035, the original closure date: 1.198 GW and about 6.7 TWh of nuclear output gone in 2035.
29. Where kept coal's running is cut to hold it to its energy limit (when the plant Britain has runs first, from 2031), its whole capacity still counts for the reliability standard while its running is cut in every hour, the peak included, so the peak is provided for twice. It never binds when every station runs cheapest first.
30. Each case being grown from its own 2025 demand, the three parts, each measured alone, do not add exactly to the things' electricity in volume (on route a they fall 1.6% short in 2026, widening to 1.9% in 2050; in case b 0.7% short in every year), so the split between heat, road and the rest is scaled to add. It moves the split, not the things' total.
31. Left out: a profile cost for the normal system's wind and solar, Hinkley Point C and Sizewell C, new interconnectors, hydrogen from surplus wind.
32. Each case is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case joins 2025 exactly; the two routes' systems without the things differ: route a's keeps the Balanced Pathway's decreases, case b's is the CCC's baseline, 333.8 against 356.6 TWh in 2050 across the UK, and, each grown from 2025's volume by its own growth, 326.9 against 343.0 TWh for Great Britain.

### Where the build fills a gap in the design or departs from it

- Sizewell B closes in 2035, its date without a new contract, as Hinkley Point C is left out: nothing that exists only through a subsidy contract is in the normal system; 2055, its date with the contract, is built and tested but in no released run.
- One edition of DUKES Table 5.11 throughout, the one for 2025 (DUKES 2026); a station opened in 2026 is left out.
- The heat part is not scaled to the government's plan: the Committee counts heat pumps in existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the scaling the design wrote is built and tested but in no released run, and the plan's figures are printed beside.
- Under the central price list the Committee's one capital figure stands for the cost set's pre-development, construction and infrastructure costs together: gas, offshore wind and solar may be dearer than priced, by a few per cent of capital cost.
- Hydro is not taken off the sizing peak: its firm capacity is already in the system's own unlisted plant.
- Gas transport after 2025 is the 2026/27 charges held flat in real terms; the higher indicative charges for later years are printed beside.
- FIRES's Figure 1.14 is split over its seven uses, distribution losses carried by each.
- The station list is scaled to Report No. 1's blocks (the factors above).
- The 2025 cost set's efficiencies are read on the gross basis.
- Nuclear output falls with the capacity open, each station counted for the months it is open.
- Nothing is taken out of suppliers' own costs: the price cap does not separate the policy items.
- The conventions file is read from a pinned copy with its version record beside it.
- Report No. 1's 2025 is read from its released run file, checked by its sha256.
- Each case is grown from its own 2025 demand, as the design wrote it, so the things already in place in 2025 are not counted (on the side that would raise the total); growing each case from the route's whole 2025 demand is built and tested but in no released run.
- The route's demand is the Balanced Pathway's own, the baseline plus the increases less the decreases, with the things the increases counted in full, a departure from the design's baseline plus the increases only; the design's reading, and the things as the increases less the decreases, are built and tested but in no released run. The decreases are printed by year beside.
- Case b's line starts at the Committee's Balanced Pathway final demand for 2025.
- The Committee's printed curves are joined hour by hour, then scaled.
- The standard's larger-of is tested on the peak the fleet is sized on, before the interconnectors and unlisted plant come off.
- The 2020 wider system costs' 2018 prices are restated by the government's own GDP deflator path.
- **A case's curve with a part removed departs from the design's rule:** the curve without the things keeps today's shape and a case with one part removed blends the two, since the design's rule could not be applied (it needed factors below nil or above one). The design's figure for the curve without the things is printed beside.
- Pumped storage's pumping is held at its 2025 energy, placed in the lowest hours.
- Oil stations' emissions use the government's 2026 conversion factor for gas oil.
- Report No. 1's new-plant sum is carried beside it for later years, line for line, with the cost set and prices as arguments.
- Oil's price moves with crude: the oil stations' fuel is Report No. 1's 2025 price moved in step with the government's crude oil path of the same case, since the design names gas and coal only.
- The plant code is handed its cost set; under the central setting new combined-cycle plant is on the Committee's price list.
- **The sizing peak joins 2025 by a fixed 9.78 GW (the second join test above), a departure from the design's rule, which failed its own join test.**
- The networks' peak: networks grow with the case's own highest hour of customer demand on the average weather year, before nuclear, pumped storage or wind and solar come off it.
- Every forward key's basis is "modelled"; where a quantity is an estimate its notes say so.
- The keys are one per run and quantity, each a series of years (the figures file would otherwise pass 90 MB).
- Gas delivery in the build test: the test's gas station pays gas transport, about £1 per MWh, as the normal system's own new gas plant does; this decides two settings: under the low end of the 2020 wider system costs solar passes in 2030 to 2032 with it and fails without it; under the high fuel prices offshore wind passes in 2038 with it and fails without it, and in the system without the things onshore wind passes in 2046 and 2047 only with it. The figure without transport is printed beside.
- The cost set's method reproduces the printed capital rows within 5%, not within rounding: the construction rows are 4.8% (onshore wind) and 5.1% (solar) above the printed rows and the totals 3.2% and 3.4% above, which the cost set's own calculator puts down to rounded inputs; wind and solar are then about £2 per MWh dearer than printed, a slightly smaller build; it decides no central result.
- A run in which standing wind and solar pass 30% of the volume stops rather than being capped; none did.
- Coal's running cut: where moving kept coal to the top of the order cannot hold it to its 2025 energy limit, its running capacity is cut until it does, a rule neither the design nor Report No. 1 gives; its whole capacity still counts for the standard (weak point 29).
- Every station, existing or new, runs cheapest running cost first, a departure from the design's order, the plant Britain has before new plant, which is built and tested but in no released run; the first and third join tests are run under each.
- What the first join test is run on: Report No. 1's own 2025 load, its sizing peak on Report No. 1's own definition, a change made after the test's first run on 2025's customer demand failed two of its parts; both results are printed.
- When every station runs cheapest first, new plant enters the order at its de-rated capacity, as the plant Britain has does, by the factors it is counted at for the standard; its size and fixed cost are unchanged.
- Under the plant Britain has first, new plant still runs up to its full capacity on the shortfall, by Report No. 1's own new-plant sum, carried line for line.
- When every station runs cheapest first, the new plant is still sized, and its mix chosen, on what the plant Britain has cannot meet (weak point 26).
- Under the two settings that take the 2020 wider system costs, wind and solar keep the central setting's firm credit while those costs are paid: the design as written (weak point 27).
- Sizewell B's 2035 is read as closed from 1 January 2035 (weak point 28).
- Coal's whole capacity counts for the standard where its running is cut (weak point 29).
- Two quantities of the design's list are not built: hydro's capacity (the model holds hydro as output, not capacity) and spare plant's output (it runs inside new open-cycle plant's).

### The high-voltage grid on the onshore-only share

Each run's high-voltage grid is also given with power stations' share taken off for the onshore network only. The share taken off in this model's main figures is power stations' share of the whole charge, 23.0% in 2025, as Report No. 1 first published it; most of it is offshore wind farms' own local charges for the cables that bring their power to shore, and the normal system starts with no offshore wind (it builds some only under the high fuel prices, each farm paying for its connection in its own use-of-system charge). On the onshore network alone, power stations' charges less those local charges over the whole charge less the offshore networks' part, the share is 9.6%, so the normal system's grid is dearer: its 2025 base is £2,124m against £1,809m, in 2024 prices. Report No. 1's past years, as now corrected, take off the onshore-only share, so the keys on it join Report No. 1's 2025 line exactly. The cost of the things' electricity, each run's whole yearly cost and its yearly cost after 2050 are given both ways.

In route a's whole demand in the central setting, the high-voltage grid comes to £97,367m over 2026 to 2050 on the onshore-only share, against £82,938m with power stations' share of the whole charge taken off (2024 prices); the 2025 base is £2,124.2m against £1,809.4m. The cost of the things' electricity in 2050 is £34,068m on the onshore-only share against £33,658m, and the normal system's whole yearly cost in 2050 £73,307m against £72,508m.

Its weak points, each with its direction and size on route a's whole demand in the central setting, summed over 2026 to 2050:

1. Another reading of the onshore network's charge takes the offshore network owners' revenue alone out of the whole charge, leaving in the interconnectors' term that NESO prints in the same line as the offshore networks: the share is then 9.63% in place of 9.56%, and the high-voltage grid £66m less.
2. Offshore wind farms also pay part of power stations' wider charges and the adjustment, which NESO does not print by kind of plant, so they stay in the share taken off: where their wider charges outweigh their part of the adjustment, as the Scottish zones' tariffs do, a share for the onshore network alone would be lower still and the normal system's grid dearer. If every wider charge and the adjustment came out, leaving only power stations' local charges for onshore circuits and substations, the share would be 1.53%, on which the high-voltage grid would be £8,649m more; it is a floor while onshore power stations' own wider charges outweigh their part of the adjustment.
3. NESO's limit on power stations' average charge per unit of their output ties their part of the charge to how much they generate, not to the size of the network, so the onshore-only share is the real system's ratio applied to a smaller network. Had the normal system's power stations paid the same pounds as today's do, less offshore wind farms' own local charges (£371.23m in 2025, in cash), that would be 15.22% of the normal system's grid before the share is taken off, and the high-voltage grid would come to £91,276m, £6,091m less than on the onshore-only share.
4. Report No. 1's past years, as now corrected, take off power stations' share of the onshore network's charge only, so the keys on the onshore-only share join Report No. 1's 2025 line exactly; the keys with power stations' share of the whole charge taken off start from the 2025 charge as first published, £314.8m below it.

<!-- v4-s47 notes end -->

## v4-s46 (29 Nov 2026; new keys only: the high-voltage grid with power stations' share taken off onshore only; no figure of v4-s45 moves)

Adds 197 keys to the `fwd.*` family: Report No. 1's normal system after 2025 with its high-voltage grid on power
stations' share of the onshore network's charge, beside the grid with their share of the whole charge taken off.
The share in the main figures, power stations' share of NESO's whole charge in calendar 2025, is mostly offshore wind
farms' own local charges for their cables to shore, and the normal system starts with no offshore wind (it builds
some only under the high fuel prices, each farm paying for its connection in its own use-of-system charge). The new
share is read from the two saved NESO tariff tables that calendar 2025 needs (2024/25 and 2025/26), each cell by its
printed label in the January Final column: power stations' charges less the offshore local tariffs' revenue, over the
total to collect less the line "Offshore (plus interconnector contribution / allowance)", a quarter of the one charging
year and three quarters of the other. Every v4-s45 key, the `fwd.*` keys among them, is unchanged in value, label
and notes (`tests/test_no_v4_s45_figure_moves.py`, against `out/figures/v4-s45.json` to a relative 1e-9, with no family
excused; through it `tests/test_no_v4_s43_figure_moves.py`), and the Clock export is v4-s45's.

- The siblings, each ending `.onshore_share.real`, one for every key the grid enters: the grid itself
  `fwd.<route>.<case>.<setting>.cost.grid.onshore_share.real` (50), the run's whole yearly cost with the grid on the
  new share and every other part as before `fwd.<route>.<case>.<setting>.cost.total.onshore_share.real` (50), the
  yearly cost after 2050 `fwd.<route>.<case>.<setting>.after2050.onshore_share.real` (50), and the things'
  electricity and its three shares `fwd.<route>.<setting>.things.<all|heat|road|rest>.onshore_share.real` (40), by
  the same rules as the keys beside them.
- The checks: the 2025 base on the new share, `fwd.check.networks_base_2025.grid_onshore_share_gbp_m`, beside
  `fwd.check.networks_base_2025.grid_gbp_m`; and the shares as fractions, `fwd.check.stations_share_2025.whole`,
  `.onshore_only`, and three readings printed as weak points, `.owners_only` (the offshore owners' revenue alone out
  of the total), `.onshore_local_only` (a low reading: the onshore local tariffs alone) and `.same_pounds` (the same
  pounds as today's power stations pay less the offshore local tariffs, over the normal system's 2025 grid before the
  share is taken off).
- One printed sentence, `fwd.words.networks.grid_onshore_share`, its shares and bases read, never typed; the release
  notes gain a section on the new share with its weak points.
- Basis "modelled" and status "PENDING", as the other forward keys.
- The run reads the two tariff tables through the forward model's source check and v4-s43's released Clock export
  against its sha256 in `releases.yaml`, and records all three in the block's fingerprints; it stops unless its whole
  share equals Report No. 1's own for 2025 and the released GO5 2025 over the Clock export's 2025 is one less that
  share. The whole suite and the export need what v4-s45's need (RERUN.md).

The release's notes follow, made by `python -m tools.forward_notes <run file>` from the figures file, so every figure
in them is read from its key.

<!-- v4-s46 notes: made by tools/forward_notes.py, do not edit by hand -->
### What the forward model is

Report No. 1's engine builds the normal system (Britain's electricity with no climate policy and no carbon price) from what actually happened, so it stops at 2025. The forward model carries that system on from 2026 to 2050, year by year, for Report No. 3. It starts from Report No. 1's own 2025 (its volume, its fleet, its kept nuclear, imports and pumped storage, its networks) and runs Report No. 1's own method, the like-for-like fleet, with only what does not exist after 2025 replaced: demand follows, on route a, the Climate Change Committee's Balanced Pathway (its baseline plus what the pathway adds less what it saves), the things counted being what it adds, and in case b a straight line to UK FIRES's 2050 figure, each shaped by the Committee's hourly curves; there is no market price after 2025, so each hour's price is the running cost of the dearest plant running, with no carbon and no scarcity premium; stations are kept or closed by whether keeping them is the cheaper way to meet the reliability standard; new plant is sized afresh each year on what the plant Britain has cannot meet; wind and solar are built only where their cost with their backup is below a new gas station's; networks grow with the peak and balancing with the volume. It is run for two routes, five demand cases and nine settings: 50 runs.

Five inputs of every run are fixed, held in one input file and read like any other input: Sizewell B closes in 2035, its closing date without the subsidy contract that would extend it to 2055, since nothing that exists only through a subsidy contract is in the normal system; every station, whether Britain has it already or it is new, runs in order of its running cost, cheapest running cost first; each case is grown from its own 2025 demand, so the things are only what is added after 2025; the heat part is not scaled to the government's plan; and the route's demand is the Balanced Pathway's own, with the things counted in full. The other value of each (Sizewell B running to 2055; the plant Britain has before new plant; each case grown from the route's whole demand in 2025; the heat part scaled to the plan; the route's demand the baseline plus the increases only, or the things the increases less the decreases) is built and tested but in no released run. Every whole-run figure here is on the five fixed inputs; the first and third join tests are given under both orders. The readings in force, in words: Each case's electricity is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case starts from 2025 as it was and the things are only what is added after 2025. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. The route's demand is the Balanced Pathway's own (the baseline plus the increases less the decreases); the things are the increases, counted in full, and the system without them keeps the decreases.

In route a's whole demand in the central setting, the normal system's whole yearly cost is £33,913m in 2026, £38,607m in 2030 and £72,508m in 2050 (2024 prices); the price that stands in for the market price is £65.54 per MWh in 2026 and £54.73 in 2050; the cost of the things' electricity is £33,658m in 2050.

### J1: the join on 2025's own inputs

The forward rules for pricing and running the plant are run for 2025 on the load the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station load, pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel prices, the cost set in force in 2025 (EGC 2023) and Report No. 1's reliability standard alone, and compared with Report No. 1's 2025 (its power line plus its kept output, £23,871.6m in 2024 prices).

(a) Volume, the peak the fleet is sized on and the firm capacity it needs, each within 1%: under either order 0.0%, 0.0% (47.540 GW) and 0.0% (44.088 GW). Passed.

(b) The difference in the cost of power, the forward rules' less Report No. 1's, split into five causes, each switched one at a time in this order and given as the part of the difference it accounts for:

- the plant Britain has first: difference -£4,446.0m; (1) the stand-in price in place of the actual price less carbon on the plant Britain has, hydro and kept output +£4,224.9m; (2) no merit-order uplift -£5,748.6m; (3) no gas-price feedback -£2,924.9m; (4) yearly in place of monthly fuel prices +£1.3m; (5) the keep-or-close rule +£68.5m; remainder -£67.1m, 1.5% of the difference. Passed (under 5%).
- every station cheapest first: difference -£5,161.8m; (1) +£3,042.9m; (2) -£5,748.6m; (3) -£2,924.9m; (4) -£39.8m; (5) +£445.2m; remainder +£63.5m, 1.2%. Passed.

Two further differences, measured beside and outside the five (the forward rules' cost less the same with Report No. 1's way): station load in the fleet's load with its cost taken off, against none, +£315.4m and +£65.0m (the two orders); hydro taken off the load before the plant Britain has rather than off its output, -£300.1m and -£73.8m.

(c) The difference per MWh: -18.6% (the plant Britain has first) and -21.6% (cheapest first). Both are beyond the design's 10% line, which sent the result with its causes for a decision before the release; the step was accepted, and is printed here with its causes. Most of it is the two parts of Report No. 1's road to 2025 that the forward model does not carry after 2025, the merit-order uplift and the gas-price feedback, against a stand-in price higher than 2025's actual price less carbon.

This test was first run on 2025's actual customer demand (national demand plus embedded wind and solar) with nuclear, imports and pumped storage placed by the forward model's own rules; on that run (a) and (b) failed, and the test was then run on Report No. 1's own load as above, a change made after the first result. The first run is printed beside, under its own name. It mixes the forward demand rule, which the second join test measures, into the first: the sizing peak comes out -12.5% from Report No. 1's, the remainder 8.8% of a difference of -£5,197.5m, and the cost per MWh -21.8%.

The run above on Report No. 1's own load hands the forward rules Report No. 1's own sizing peak, so it cannot test the forward rule for the peak; and with the fixed amount below, the second join test passes by construction. The one result that tests the forward rule for the peak on 2025's real demand is the forward rule with the fixed amount added, on 2025's actual customer demand: 51.39 GW against Report No. 1's 47.54 GW, 8.1% high (the firm capacity needed 9.4% high). In plain words: on 2025's real demand, the forward rule with its fixed amount asks for more firm plant than Report No. 1 counted in 2025.

### J2: the forward demand rule

The 2025 curve the forward rules make (the Committee's 2025 shape scaled to Report No. 1's 2025 volume) must give a sizing peak and a firm requirement within 5% of Report No. 1's. As the design first had it, it gives 37.76 GW and 33.58 GW, 20.6% and 23.8% low: it fails. Most of the gap is what the forward curve leaves out at the peak that Report No. 1's own series counts: exports 5.06 GW, station load and pumping 0.77 GW, pumped storage run at full output 2.05 GW, nuclear run flat 0.19 GW, and the curve's own peak 1.71 GW. With those held at their 2025 size, a fixed 9.78 GW added to every year's sizing peak, it gives 47.54 GW and 44.09 GW, 0.0% low: it passes. The runs use the second.

### J3: the step from 2025 to 2026

The step in the cost of power (power plus kept output) from Report No. 1's 2025 to the forward model's 2026 (route a, whole demand, central), split one part at a time:

- the plant Britain has first: from £23,871.6m to £19,076.7m: the pricing rule (the forward rules on 2025's own inputs) -£4,446.0m; the fuel path (the government's 2026 reference fuel prices and the 2026/27 gas transport charges in place of 2025's actual) -£629.6m; the cost set (the 2026 price list in place of EGC 2023) +£944.9m; demand (2026's curve, with nuclear, imports and pumped storage placed by the forward rules and the sizing peak joined) -£664.3m.
- every station cheapest first: from £23,871.6m to £19,076.7m: the pricing rule -£5,161.8m; the fuel path -£520.7m; the cost set +£871.5m; demand +£16.1m.

### R2: the fleet it starts from

The plant Britain has at the start is Report No. 1's 2025 fleet block by block: coal 8,401.0 MW, combined-cycle gas 29,946.0 MW, other gas 2,557.4 MW, oil 994.7 MW; the station list (DUKES 2026 Table 5.11) is scaled to add to each block (by 1.007, 1.329, 1.364 and 1.000), since the blocks are Table 5.7's major power producers at the end of December with mixed and dual-fired plant in other gas. Britain's real 2025 fleet by kind, from the same table: combined-cycle gas 29,747 MW, single-cycle 2,534 MW, conventional steam 120 MW, nuclear 5,883 MW, onshore wind 12,151 MW, offshore wind 16,625 MW, solar 6,160 MW, bioenergy 3,838 MW, hydro 1,467 MW, pumped storage 2,900 MW.

### R3: wind and solar built on merit

With the merit build off, no wind or solar is built in any year. In the central setting, the wind and solar standing in 2050 is 0.00 GW against 0.00 GW with it off: at the reference fuel prices no wind or solar passes the test in any year (in 2030 onshore wind's cost with its backup is £81.19 per MWh, offshore £93.76, solar £95.65, against a new gas station's £60.60). Where something is built (the high fuel prices: 37.08 GW standing in 2050; the low end of the government's 2020 wider system costs: 84.61 GW), every year's build passes the test at the share it brings, stays within 30% of the volume and within each technology's largest one-year addition.

### The design's weak points, as built

Each is an assumption of the model's own; its direction is on Report No. 3's total where known.

1. The stand-in price is the dearest running plant's cost with no scarcity premium: it errs low, so the normal system's power is cheaper: lowers the total.
2. Keeping or closing: a station is kept, and paid its shortfall, while the standard needs it and it is cheaper than a new open-cycle station; closures take effect the year after. It replaces actual closing dates and a margin test at actual prices. Direction unknown. As built, in every run at the whole demand, no existing combined-cycle station closes before the end of 2050, and none closes at the end of 2050 under the high fuel prices either.
3. Station lives (25 years for gas, 35 for coal, 25 for oil) and the life-extension cost: gas stations past their life bear a published gas figure; coal and oil bear none in the central setting, so coal stays longer and the normal system is cheaper: lowers the total.
4. No gas-price feedback after 2025: the normal system's power cheaper: lowers the total.
5. Yearly fuel prices: small; direction unknown.
6. Interconnectors and pumped storage held at 2025: unknown.
7. The United Kingdom's demand growth applied to Great Britain: unknown.
8. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. Unknown.
9. One weather year of the Committee's curve, carrying its own managed charging, and straight lines between its printed years: a peakier real shape raises both sides' peaks alike.
10. The demand curve without the things keeps today's shape, and a case with one part removed blends the two curves by that part's share of the things' energy: heat's share of the peak is understated and road's overstated; it moves the split between heat, road and the rest, not their total.
11. The parts take the increases, subsector by subsector; the route's demand is the Balanced Pathway's own, so the decreases (4.9 TWh in 2025, 17.9 in 2030 and 22.8 in 2050 (UK)) are in both runs and the system without the things keeps them: the things are counted in full, larger than the CCC's own net figure. Gross parts are set against a final-demand total; commercial and public heat sit in the rest. Beside it, route a's whole demand in 2050 is 692.2 TWh against the Balanced Pathway's own 682.4 TWh final and 692.0 TWh gross demand.
12. Case b's straight line to FIRES's 580 TWh, FIRES's supply against the Committee's final demand, its Figure 1.14 mapped by label: unknown.
13. The standard under the central setting is the larger of Report No. 1's rule and the 1987 cold year's peak; without it the normal system would be held to a lower standard than the route: with it, unknown.
14. The share of wind and solar is read for all of them together: 30% is reached sooner, so the build is smaller.
15. Wind and solar sit as a flat block, with no profile cost: the build is larger.
16. The order within a year: small. The yearly ceilings: a slower build.
17. NEA's backup figures taken in 2011 prices: unknown.
18. Offshore wind's connection taken to be in its use-of-system charge, so NEA's connection row is left out: if not, offshore wind is cheaper here than it should be and the build larger.
19. Networks scale with the peak: if they grow less, the normal system's networks are dearer here: the cost above them smaller (lowers the total), the things' electricity dearer (raises it).
20. Local wires' 2025 base includes their price control's net zero spending: the normal system dearer: the total smaller.
21. Balancing grows with the volume: raises the normal system's balancing.
22. Suppliers' own costs flat per household: unknown. Metering nil above legacy metering: the normal system cheaper: the total larger.
23. The build test is run at the investor's rate in every cost-of-capital option: a reading.
24. The standard's fixed terms (contracted interconnector capacity, the system's own unlisted firm plant) held at 2025; kept output and hydro spread flat; the Committee's capital costs read as 2023 prices; the merchant uplift taken at 1.5 points (its survey ran to 3: a higher uplift means a smaller build); spending on new fossil plant read as the rise in the new block; kept coal's permit limits held at 2025's: each unknown.
25. The road's unit cost of power to 2025 is per unit generated, station load included: slightly lower than per unit delivered: lowers the total.
26. When every station runs cheapest first, the new plant is still sized, and its mix of combined-cycle, open-cycle and coal plant still chosen, on what the plant Britain has cannot meet, as if it ran only after the existing plant: the mix is chosen for a running pattern it no longer has. Direction unknown.
27. Under the two settings that take the government's 2020 wider system costs, wind and solar keep the firm credit the central setting gives them while those costs are paid; the 2020 figures are measured against a nuclear plant, not against the fossil fleet, so the credit kept beside them may be too generous (not sized): in those two settings the normal system errs cheap.
28. Sizewell B closes in 2035, read as closed from 1 January 2035, since no month is published and the government's page has the new contract starting from 2035, the original closure date: 1.198 GW and about 6.7 TWh of nuclear output gone in 2035.
29. Where kept coal's running is cut to hold it to its energy limit (when the plant Britain has runs first, from 2031), its whole capacity still counts for the reliability standard while its running is cut in every hour, the peak included, so the peak is provided for twice. It never binds when every station runs cheapest first.
30. Each case being grown from its own 2025 demand, the three parts, each measured alone, do not add exactly to the things' electricity in volume (on route a they fall 1.6% short in 2026, widening to 1.9% in 2050; in case b 0.7% short in every year), so the split between heat, road and the rest is scaled to add. It moves the split, not the things' total.
31. Left out: a profile cost for the normal system's wind and solar, Hinkley Point C and Sizewell C, new interconnectors, hydrogen from surplus wind.
32. Each case is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case joins 2025 exactly; the two routes' systems without the things differ: route a's keeps the Balanced Pathway's decreases, case b's is the CCC's baseline, 333.8 against 356.6 TWh in 2050 across the UK, and, each grown from 2025's volume by its own growth, 326.9 against 343.0 TWh for Great Britain.

### Where the build fills a gap in the design or departs from it

- Sizewell B closes in 2035, its date without a new contract, as Hinkley Point C is left out: nothing that exists only through a subsidy contract is in the normal system; 2055, its date with the contract, is built and tested but in no released run.
- One edition of DUKES Table 5.11 throughout, the one for 2025 (DUKES 2026); a station opened in 2026 is left out.
- The heat part is not scaled to the government's plan: the Committee counts heat pumps in existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the scaling the design wrote is built and tested but in no released run, and the plan's figures are printed beside.
- Under the central price list the Committee's one capital figure stands for the cost set's pre-development, construction and infrastructure costs together: gas, offshore wind and solar may be dearer than priced, by a few per cent of capital cost.
- Hydro is not taken off the sizing peak: its firm capacity is already in the system's own unlisted plant.
- Gas transport after 2025 is the 2026/27 charges held flat in real terms; the higher indicative charges for later years are printed beside.
- FIRES's Figure 1.14 is split over its seven uses, distribution losses carried by each.
- The station list is scaled to Report No. 1's blocks (the factors above).
- The 2025 cost set's efficiencies are read on the gross basis.
- Nuclear output falls with the capacity open, each station counted for the months it is open.
- Nothing is taken out of suppliers' own costs: the price cap does not separate the policy items.
- The conventions file is read from a pinned copy with its version record beside it.
- Report No. 1's 2025 is read from its released run file, checked by its sha256.
- Each case is grown from its own 2025 demand, as the design wrote it, so the things already in place in 2025 are not counted (on the side that would raise the total); growing each case from the route's whole 2025 demand is built and tested but in no released run.
- The route's demand is the Balanced Pathway's own, the baseline plus the increases less the decreases, with the things the increases counted in full, a departure from the design's baseline plus the increases only; the design's reading, and the things as the increases less the decreases, are built and tested but in no released run. The decreases are printed by year beside.
- Case b's line starts at the Committee's Balanced Pathway final demand for 2025.
- The Committee's printed curves are joined hour by hour, then scaled.
- The standard's larger-of is tested on the peak the fleet is sized on, before the interconnectors and unlisted plant come off.
- The 2020 wider system costs' 2018 prices are restated by the government's own GDP deflator path.
- **A case's curve with a part removed departs from the design's rule:** the curve without the things keeps today's shape and a case with one part removed blends the two, since the design's rule could not be applied (it needed factors below nil or above one). The design's figure for the curve without the things is printed beside.
- Pumped storage's pumping is held at its 2025 energy, placed in the lowest hours.
- Oil stations' emissions use the government's 2026 conversion factor for gas oil.
- Report No. 1's new-plant sum is carried beside it for later years, line for line, with the cost set and prices as arguments.
- Oil's price moves with crude: the oil stations' fuel is Report No. 1's 2025 price moved in step with the government's crude oil path of the same case, since the design names gas and coal only.
- The plant code is handed its cost set; under the central setting new combined-cycle plant is on the Committee's price list.
- **The sizing peak joins 2025 by a fixed 9.78 GW (the second join test above), a departure from the design's rule, which failed its own join test.**
- The networks' peak: networks grow with the case's own highest hour of customer demand on the average weather year, before nuclear, pumped storage or wind and solar come off it.
- Every forward key's basis is "modelled"; where a quantity is an estimate its notes say so.
- The keys are one per run and quantity, each a series of years (the figures file would otherwise pass 90 MB).
- Gas delivery in the build test: the test's gas station pays gas transport, about £1 per MWh, as the normal system's own new gas plant does; this decides two settings: under the low end of the 2020 wider system costs solar passes in 2030 to 2032 with it and fails without it; under the high fuel prices offshore wind passes in 2038 with it and fails without it, and in the system without the things onshore wind passes in 2046 and 2047 only with it. The figure without transport is printed beside.
- The cost set's method reproduces the printed capital rows within 5%, not within rounding: the construction rows are 4.8% (onshore wind) and 5.1% (solar) above the printed rows and the totals 3.2% and 3.4% above, which the cost set's own calculator puts down to rounded inputs; wind and solar are then about £2 per MWh dearer than printed, a slightly smaller build; it decides no central result.
- A run in which standing wind and solar pass 30% of the volume stops rather than being capped; none did.
- Coal's running cut: where moving kept coal to the top of the order cannot hold it to its 2025 energy limit, its running capacity is cut until it does, a rule neither the design nor Report No. 1 gives; its whole capacity still counts for the standard (weak point 29).
- Every station, existing or new, runs cheapest running cost first, a departure from the design's order, the plant Britain has before new plant, which is built and tested but in no released run; the first and third join tests are run under each.
- What the first join test is run on: Report No. 1's own 2025 load, its sizing peak on Report No. 1's own definition, a change made after the test's first run on 2025's customer demand failed two of its parts; both results are printed.
- When every station runs cheapest first, new plant enters the order at its de-rated capacity, as the plant Britain has does, by the factors it is counted at for the standard; its size and fixed cost are unchanged.
- Under the plant Britain has first, new plant still runs up to its full capacity on the shortfall, by Report No. 1's own new-plant sum, carried line for line.
- When every station runs cheapest first, the new plant is still sized, and its mix chosen, on what the plant Britain has cannot meet (weak point 26).
- Under the two settings that take the 2020 wider system costs, wind and solar keep the central setting's firm credit while those costs are paid: the design as written (weak point 27).
- Sizewell B's 2035 is read as closed from 1 January 2035 (weak point 28).
- Coal's whole capacity counts for the standard where its running is cut (weak point 29).
- Two quantities of the design's list are not built: hydro's capacity (the model holds hydro as output, not capacity) and spare plant's output (it runs inside new open-cycle plant's).

### The high-voltage grid on the onshore-only share

Each run's high-voltage grid is also given with power stations' share taken off for the onshore network only. The share taken off in the main figures is power stations' share of the whole charge, 23.0% in 2025; most of it is offshore wind farms' own local charges for the cables that bring their power to shore, and the normal system starts with no offshore wind (it builds some only under the high fuel prices, each farm paying for its connection in its own use-of-system charge). On the onshore network alone, power stations' charges less those local charges over the whole charge less the offshore networks' part, the share is 9.6%, so the normal system's grid is dearer: its 2025 base is £2,124m against £1,809m, in 2024 prices. The cost of the things' electricity, each run's whole yearly cost and its yearly cost after 2050 are given both ways.

In route a's whole demand in the central setting, the high-voltage grid comes to £97,367m over 2026 to 2050 on the onshore-only share, against £82,938m with power stations' share of the whole charge taken off (2024 prices); the 2025 base is £2,124.2m against £1,809.4m. The cost of the things' electricity in 2050 is £34,068m on the onshore-only share against £33,658m, and the normal system's whole yearly cost in 2050 £73,307m against £72,508m.

Its weak points, each with its direction and size on route a's whole demand in the central setting, summed over 2026 to 2050:

1. Another reading of the onshore network's charge takes the offshore network owners' revenue alone out of the whole charge, leaving in the interconnectors' term that NESO prints in the same line as the offshore networks: the share is then 9.63% in place of 9.56%, and the high-voltage grid £66m less.
2. Offshore wind farms also pay part of power stations' wider charges and the adjustment, which NESO does not print by kind of plant, so they stay in the share taken off: where their wider charges outweigh their part of the adjustment, as the Scottish zones' tariffs do, a share for the onshore network alone would be lower still and the normal system's grid dearer. If every wider charge and the adjustment came out, leaving only power stations' local charges for onshore circuits and substations, the share would be 1.53%, on which the high-voltage grid would be £8,649m more; it is a floor while onshore power stations' own wider charges outweigh their part of the adjustment.
3. NESO's limit on power stations' average charge per unit of their output ties their part of the charge to how much they generate, not to the size of the network, so the onshore-only share is the real system's ratio applied to a smaller network. Had the normal system's power stations paid the same pounds as today's do, less offshore wind farms' own local charges (£371.23m in 2025, in cash), that would be 15.22% of the normal system's grid before the share is taken off, and the high-voltage grid would come to £91,276m, £6,091m less than on the onshore-only share.
4. The keys on the onshore-only share do not join Report No. 1's published 2025 line: their 2025 base is £314.8m above it. The keys with power stations' share of the whole charge taken off join it exactly.

<!-- v4-s46 notes end -->

## v4-s45 (24 Nov 2026; new keys only: the forward model of the normal system, 2026 to 2050; no figure of v4-s44 moves)

Adds the `fwd.*` family to the figures file: Report No. 1's normal system carried from 2026 to 2050 for Report No. 3,
written from a new run-file block, `forward`. Nothing in the engine's method for 2002 to 2025 changes, and every
v4-s44 figure, the `road.*` keys among them, is unchanged (`tests/test_fwd_release_checks.py`, against
`out/figures/v4-s44.json` to a relative 1e-9; through it `tests/test_no_v4_s43_figure_moves.py`).

- The keys: one key per run and quantity, its value the years 2026 to 2050 as a map of year to value, one meta
  each: `fwd.<route>.<case>.<setting>.<quantity>` (money keys ending `.real`, £m in 2024 prices by CPIH),
  `fwd.<route>.<case>.<setting>.check.<name>`, `fwd.<route>.<setting>.things.<all|heat|road|rest>.real`,
  `fwd.<route>.<case>.<setting>.after2050.real`, the joins `fwd.join.*`, the checks `fwd.check.*` and the printed
  words `fwd.words.*`. Every key's basis is "modelled"; where a quantity is an estimate its notes say so.
- Five inputs of every run are fixed and held in one input file, `reference/forward/settled_inputs.json`, read like
  any other input, so an export needs nothing set by hand: Sizewell B's closing year 2035, the order the stations
  run in `cheapest_first`, the things' starting point `as_written`, the plan's scaling of heat `off` and the route's
  demand `route_at_pathway`, settled on 24 November 2026. A file without any one of them, or with a value that is
  not built, is refused. The other values of each (2055; `existing_first`; `whole_2025`; `on`; `increases_only` and
  `net`) are built and tested but in no released run, and a run file made on them fails the release's whole-run
  tests. The run file's block `meta` records all five.
- The whole suite needs what v4-s44's needs (RERUN.md); the export takes about 13 minutes and 1.2 GB.

The release's notes follow, made by `python -m tools.forward_notes <run file>` from the figures file, so every figure
in them is read from its key.

<!-- v4-s45 notes: made by tools/forward_notes.py, do not edit by hand -->
### What the forward model is

Report No. 1's engine builds the normal system (Britain's electricity with no climate policy and no carbon price) from what actually happened, so it stops at 2025. The forward model carries that system on from 2026 to 2050, year by year, for Report No. 3. It starts from Report No. 1's own 2025 (its volume, its fleet, its kept nuclear, imports and pumped storage, its networks) and runs Report No. 1's own method, the like-for-like fleet, with only what does not exist after 2025 replaced: demand follows, on route a, the Climate Change Committee's Balanced Pathway (its baseline plus what the pathway adds less what it saves), the things counted being what it adds, and in case b a straight line to UK FIRES's 2050 figure, each shaped by the Committee's hourly curves; there is no market price after 2025, so each hour's price is the running cost of the dearest plant running, with no carbon and no scarcity premium; stations are kept or closed by whether keeping them is the cheaper way to meet the reliability standard; new plant is sized afresh each year on what the plant Britain has cannot meet; wind and solar are built only where their cost with their backup is below a new gas station's; networks grow with the peak and balancing with the volume. It is run for two routes, five demand cases and nine settings: 50 runs.

Five inputs of every run are fixed, held in one input file and read like any other input: Sizewell B closes in 2035, its closing date without the subsidy contract that would extend it to 2055, since nothing that exists only through a subsidy contract is in the normal system; every station, whether Britain has it already or it is new, runs in order of its running cost, cheapest running cost first; each case is grown from its own 2025 demand, so the things are only what is added after 2025; the heat part is not scaled to the government's plan; and the route's demand is the Balanced Pathway's own, with the things counted in full. The other value of each (Sizewell B running to 2055; the plant Britain has before new plant; each case grown from the route's whole demand in 2025; the heat part scaled to the plan; the route's demand the baseline plus the increases only, or the things the increases less the decreases) is built and tested but in no released run. Every whole-run figure here is on the five fixed inputs; the first and third join tests are given under both orders. The readings in force, in words: Each case's electricity is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case starts from 2025 as it was and the things are only what is added after 2025. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. The route's demand is the Balanced Pathway's own (the baseline plus the increases less the decreases); the things are the increases, counted in full, and the system without them keeps the decreases.

In route a's whole demand in the central setting, the normal system's whole yearly cost is £33,913m in 2026, £38,607m in 2030 and £72,508m in 2050 (2024 prices); the price that stands in for the market price is £65.54 per MWh in 2026 and £54.73 in 2050; the cost of the things' electricity is £33,658m in 2050.

### J1: the join on 2025's own inputs

The forward rules for pricing and running the plant are run for 2025 on the load the fleet carried in 2025 as Report No. 1's model holds it, half-hour by half-hour (demand with station load, pumping and exports, less nuclear and pumped storage as they in fact ran), with 2025's actual fuel prices, the cost set in force in 2025 (EGC 2023) and Report No. 1's reliability standard alone, and compared with Report No. 1's 2025 (its power line plus its kept output, £23,871.6m in 2024 prices).

(a) Volume, the peak the fleet is sized on and the firm capacity it needs, each within 1%: under either order 0.0%, 0.0% (47.540 GW) and 0.0% (44.088 GW). Passed.

(b) The difference in the cost of power, the forward rules' less Report No. 1's, split into five causes, each switched one at a time in this order and given as the part of the difference it accounts for:

- the plant Britain has first: difference -£4,446.0m; (1) the stand-in price in place of the actual price less carbon on the plant Britain has, hydro and kept output +£4,224.9m; (2) no merit-order uplift -£5,748.6m; (3) no gas-price feedback -£2,924.9m; (4) yearly in place of monthly fuel prices +£1.3m; (5) the keep-or-close rule +£68.5m; remainder -£67.1m, 1.5% of the difference. Passed (under 5%).
- every station cheapest first: difference -£5,161.8m; (1) +£3,042.9m; (2) -£5,748.6m; (3) -£2,924.9m; (4) -£39.8m; (5) +£445.2m; remainder +£63.5m, 1.2%. Passed.

Two further differences, measured beside and outside the five (the forward rules' cost less the same with Report No. 1's way): station load in the fleet's load with its cost taken off, against none, +£315.4m and +£65.0m (the two orders); hydro taken off the load before the plant Britain has rather than off its output, -£300.1m and -£73.8m.

(c) The difference per MWh: -18.6% (the plant Britain has first) and -21.6% (cheapest first). Both are beyond the design's 10% line, which sent the result with its causes for a decision before the release; the step was accepted, and is printed here with its causes. Most of it is the two parts of Report No. 1's road to 2025 that the forward model does not carry after 2025, the merit-order uplift and the gas-price feedback, against a stand-in price higher than 2025's actual price less carbon.

This test was first run on 2025's actual customer demand (national demand plus embedded wind and solar) with nuclear, imports and pumped storage placed by the forward model's own rules; on that run (a) and (b) failed, and the test was then run on Report No. 1's own load as above, a change made after the first result. The first run is printed beside, under its own name. It mixes the forward demand rule, which the second join test measures, into the first: the sizing peak comes out -12.5% from Report No. 1's, the remainder 8.8% of a difference of -£5,197.5m, and the cost per MWh -21.8%.

The run above on Report No. 1's own load hands the forward rules Report No. 1's own sizing peak, so it cannot test the forward rule for the peak; and with the fixed amount below, the second join test passes by construction. The one result that tests the forward rule for the peak on 2025's real demand is the forward rule with the fixed amount added, on 2025's actual customer demand: 51.39 GW against Report No. 1's 47.54 GW, 8.1% high (the firm capacity needed 9.4% high). In plain words: on 2025's real demand, the forward rule with its fixed amount asks for more firm plant than Report No. 1 counted in 2025.

### J2: the forward demand rule

The 2025 curve the forward rules make (the Committee's 2025 shape scaled to Report No. 1's 2025 volume) must give a sizing peak and a firm requirement within 5% of Report No. 1's. As the design first had it, it gives 37.76 GW and 33.58 GW, 20.6% and 23.8% low: it fails. Most of the gap is what the forward curve leaves out at the peak that Report No. 1's own series counts: exports 5.06 GW, station load and pumping 0.77 GW, pumped storage run at full output 2.05 GW, nuclear run flat 0.19 GW, and the curve's own peak 1.71 GW. With those held at their 2025 size, a fixed 9.78 GW added to every year's sizing peak, it gives 47.54 GW and 44.09 GW, 0.0% low: it passes. The runs use the second.

### J3: the step from 2025 to 2026

The step in the cost of power (power plus kept output) from Report No. 1's 2025 to the forward model's 2026 (route a, whole demand, central), split one part at a time:

- the plant Britain has first: from £23,871.6m to £19,076.7m: the pricing rule (the forward rules on 2025's own inputs) -£4,446.0m; the fuel path (the government's 2026 reference fuel prices and the 2026/27 gas transport charges in place of 2025's actual) -£629.6m; the cost set (the 2026 price list in place of EGC 2023) +£944.9m; demand (2026's curve, with nuclear, imports and pumped storage placed by the forward rules and the sizing peak joined) -£664.3m.
- every station cheapest first: from £23,871.6m to £19,076.7m: the pricing rule -£5,161.8m; the fuel path -£520.7m; the cost set +£871.5m; demand +£16.1m.

### R2: the fleet it starts from

The plant Britain has at the start is Report No. 1's 2025 fleet block by block: coal 8,401.0 MW, combined-cycle gas 29,946.0 MW, other gas 2,557.4 MW, oil 994.7 MW; the station list (DUKES 2026 Table 5.11) is scaled to add to each block (by 1.007, 1.329, 1.364 and 1.000), since the blocks are Table 5.7's major power producers at the end of December with mixed and dual-fired plant in other gas. Britain's real 2025 fleet by kind, from the same table: combined-cycle gas 29,747 MW, single-cycle 2,534 MW, conventional steam 120 MW, nuclear 5,883 MW, onshore wind 12,151 MW, offshore wind 16,625 MW, solar 6,160 MW, bioenergy 3,838 MW, hydro 1,467 MW, pumped storage 2,900 MW.

### R3: wind and solar built on merit

With the merit build off, no wind or solar is built in any year. In the central setting, the wind and solar standing in 2050 is 0.00 GW against 0.00 GW with it off: at the reference fuel prices no wind or solar passes the test in any year (in 2030 onshore wind's cost with its backup is £81.19 per MWh, offshore £93.76, solar £95.65, against a new gas station's £60.60). Where something is built (the high fuel prices: 37.08 GW standing in 2050; the low end of the government's 2020 wider system costs: 84.61 GW), every year's build passes the test at the share it brings, stays within 30% of the volume and within each technology's largest one-year addition.

### The design's weak points, as built

Each is an assumption of the model's own; its direction is on Report No. 3's total where known.

1. The stand-in price is the dearest running plant's cost with no scarcity premium: it errs low, so the normal system's power is cheaper: lowers the total.
2. Keeping or closing: a station is kept, and paid its shortfall, while the standard needs it and it is cheaper than a new open-cycle station; closures take effect the year after. It replaces actual closing dates and a margin test at actual prices. Direction unknown. As built, in every run at the whole demand, no existing combined-cycle station closes before the end of 2050, and none closes at the end of 2050 under the high fuel prices either.
3. Station lives (25 years for gas, 35 for coal, 25 for oil) and the life-extension cost: gas stations past their life bear a published gas figure; coal and oil bear none in the central setting, so coal stays longer and the normal system is cheaper: lowers the total.
4. No gas-price feedback after 2025: the normal system's power cheaper: lowers the total.
5. Yearly fuel prices: small; direction unknown.
6. Interconnectors and pumped storage held at 2025: unknown.
7. The United Kingdom's demand growth applied to Great Britain: unknown.
8. The heat part is the CCC's own in every year: the CCC's count of heat pumps covers existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the plan's figures are printed beside as a check. Unknown.
9. One weather year of the Committee's curve, carrying its own managed charging, and straight lines between its printed years: a peakier real shape raises both sides' peaks alike.
10. The demand curve without the things keeps today's shape, and a case with one part removed blends the two curves by that part's share of the things' energy: heat's share of the peak is understated and road's overstated; it moves the split between heat, road and the rest, not their total.
11. The parts take the increases, subsector by subsector; the route's demand is the Balanced Pathway's own, so the decreases (4.9 TWh in 2025, 17.9 in 2030 and 22.8 in 2050 (UK)) are in both runs and the system without the things keeps them: the things are counted in full, larger than the CCC's own net figure. Gross parts are set against a final-demand total; commercial and public heat sit in the rest. Beside it, route a's whole demand in 2050 is 692.2 TWh against the Balanced Pathway's own 682.4 TWh final and 692.0 TWh gross demand.
12. Case b's straight line to FIRES's 580 TWh, FIRES's supply against the Committee's final demand, its Figure 1.14 mapped by label: unknown.
13. The standard under the central setting is the larger of Report No. 1's rule and the 1987 cold year's peak; without it the normal system would be held to a lower standard than the route: with it, unknown.
14. The share of wind and solar is read for all of them together: 30% is reached sooner, so the build is smaller.
15. Wind and solar sit as a flat block, with no profile cost: the build is larger.
16. The order within a year: small. The yearly ceilings: a slower build.
17. NEA's backup figures taken in 2011 prices: unknown.
18. Offshore wind's connection taken to be in its use-of-system charge, so NEA's connection row is left out: if not, offshore wind is cheaper here than it should be and the build larger.
19. Networks scale with the peak: if they grow less, the normal system's networks are dearer here: the cost above them smaller (lowers the total), the things' electricity dearer (raises it).
20. Local wires' 2025 base includes their price control's net zero spending: the normal system dearer: the total smaller.
21. Balancing grows with the volume: raises the normal system's balancing.
22. Suppliers' own costs flat per household: unknown. Metering nil above legacy metering: the normal system cheaper: the total larger.
23. The build test is run at the investor's rate in every cost-of-capital option: a reading.
24. The standard's fixed terms (contracted interconnector capacity, the system's own unlisted firm plant) held at 2025; kept output and hydro spread flat; the Committee's capital costs read as 2023 prices; the merchant uplift taken at 1.5 points (its survey ran to 3: a higher uplift means a smaller build); spending on new fossil plant read as the rise in the new block; kept coal's permit limits held at 2025's: each unknown.
25. The road's unit cost of power to 2025 is per unit generated, station load included: slightly lower than per unit delivered: lowers the total.
26. When every station runs cheapest first, the new plant is still sized, and its mix of combined-cycle, open-cycle and coal plant still chosen, on what the plant Britain has cannot meet, as if it ran only after the existing plant: the mix is chosen for a running pattern it no longer has. Direction unknown.
27. Under the two settings that take the government's 2020 wider system costs, wind and solar keep the firm credit the central setting gives them while those costs are paid; the 2020 figures are measured against a nuclear plant, not against the fossil fleet, so the credit kept beside them may be too generous (not sized): in those two settings the normal system errs cheap.
28. Sizewell B closes in 2035, read as closed from 1 January 2035, since no month is published and the government's page has the new contract starting from 2035, the original closure date: 1.198 GW and about 6.7 TWh of nuclear output gone in 2035.
29. Where kept coal's running is cut to hold it to its energy limit (when the plant Britain has runs first, from 2031), its whole capacity still counts for the reliability standard while its running is cut in every hour, the peak included, so the peak is provided for twice. It never binds when every station runs cheapest first.
30. Each case being grown from its own 2025 demand, the three parts, each measured alone, do not add exactly to the things' electricity in volume (on route a they fall 1.6% short in 2026, widening to 1.9% in 2050; in case b 0.7% short in every year), so the split between heat, road and the rest is scaled to add. It moves the split, not the things' total.
31. Left out: a profile cost for the normal system's wind and solar, Hinkley Point C and Sizewell C, new interconnectors, hydrogen from surplus wind.
32. Each case is grown from Report No. 1's 2025 volume by its own 2025 demand, so every case joins 2025 exactly; the two routes' systems without the things differ: route a's keeps the Balanced Pathway's decreases, case b's is the CCC's baseline, 333.8 against 356.6 TWh in 2050 across the UK, and, each grown from 2025's volume by its own growth, 326.9 against 343.0 TWh for Great Britain.

### Where the build fills a gap in the design or departs from it

- Sizewell B closes in 2035, its date without a new contract, as Hinkley Point C is left out: nothing that exists only through a subsidy contract is in the normal system; 2055, its date with the contract, is built and tested but in no released run.
- One edition of DUKES Table 5.11 throughout, the one for 2025 (DUKES 2026); a station opened in 2026 is left out.
- The heat part is not scaled to the government's plan: the Committee counts heat pumps in existing homes only and the plan does not say whether its count includes new homes, so the two may not be alike; the scaling the design wrote is built and tested but in no released run, and the plan's figures are printed beside.
- Under the central price list the Committee's one capital figure stands for the cost set's pre-development, construction and infrastructure costs together: gas, offshore wind and solar may be dearer than priced, by a few per cent of capital cost.
- Hydro is not taken off the sizing peak: its firm capacity is already in the system's own unlisted plant.
- Gas transport after 2025 is the 2026/27 charges held flat in real terms; the higher indicative charges for later years are printed beside.
- FIRES's Figure 1.14 is split over its seven uses, distribution losses carried by each.
- The station list is scaled to Report No. 1's blocks (the factors above).
- The 2025 cost set's efficiencies are read on the gross basis.
- Nuclear output falls with the capacity open, each station counted for the months it is open.
- Nothing is taken out of suppliers' own costs: the price cap does not separate the policy items.
- The conventions file is read from a pinned copy with its version record beside it.
- Report No. 1's 2025 is read from its released run file, checked by its sha256.
- Each case is grown from its own 2025 demand, as the design wrote it, so the things already in place in 2025 are not counted (on the side that would raise the total); growing each case from the route's whole 2025 demand is built and tested but in no released run.
- The route's demand is the Balanced Pathway's own, the baseline plus the increases less the decreases, with the things the increases counted in full, a departure from the design's baseline plus the increases only; the design's reading, and the things as the increases less the decreases, are built and tested but in no released run. The decreases are printed by year beside.
- Case b's line starts at the Committee's Balanced Pathway final demand for 2025.
- The Committee's printed curves are joined hour by hour, then scaled.
- The standard's larger-of is tested on the peak the fleet is sized on, before the interconnectors and unlisted plant come off.
- The 2020 wider system costs' 2018 prices are restated by the government's own GDP deflator path.
- **A case's curve with a part removed departs from the design's rule:** the curve without the things keeps today's shape and a case with one part removed blends the two, since the design's rule could not be applied (it needed factors below nil or above one). The design's figure for the curve without the things is printed beside.
- Pumped storage's pumping is held at its 2025 energy, placed in the lowest hours.
- Oil stations' emissions use the government's 2026 conversion factor for gas oil.
- Report No. 1's new-plant sum is carried beside it for later years, line for line, with the cost set and prices as arguments.
- Oil's price moves with crude: the oil stations' fuel is Report No. 1's 2025 price moved in step with the government's crude oil path of the same case, since the design names gas and coal only.
- The plant code is handed its cost set; under the central setting new combined-cycle plant is on the Committee's price list.
- **The sizing peak joins 2025 by a fixed 9.78 GW (the second join test above), a departure from the design's rule, which failed its own join test.**
- The networks' peak: networks grow with the case's own highest hour of customer demand on the average weather year, before nuclear, pumped storage or wind and solar come off it.
- Every forward key's basis is "modelled"; where a quantity is an estimate its notes say so.
- The keys are one per run and quantity, each a series of years (the figures file would otherwise pass 90 MB).
- Gas delivery in the build test: the test's gas station pays gas transport, about £1 per MWh, as the normal system's own new gas plant does; this decides two settings: under the low end of the 2020 wider system costs solar passes in 2030 to 2032 with it and fails without it; under the high fuel prices offshore wind passes in 2038 with it and fails without it, and in the system without the things onshore wind passes in 2046 and 2047 only with it. The figure without transport is printed beside.
- The cost set's method reproduces the printed capital rows within 5%, not within rounding: the construction rows are 4.8% (onshore wind) and 5.1% (solar) above the printed rows and the totals 3.2% and 3.4% above, which the cost set's own calculator puts down to rounded inputs; wind and solar are then about £2 per MWh dearer than printed, a slightly smaller build; it decides no central result.
- A run in which standing wind and solar pass 30% of the volume stops rather than being capped; none did.
- Coal's running cut: where moving kept coal to the top of the order cannot hold it to its 2025 energy limit, its running capacity is cut until it does, a rule neither the design nor Report No. 1 gives; its whole capacity still counts for the standard (weak point 29).
- Every station, existing or new, runs cheapest running cost first, a departure from the design's order, the plant Britain has before new plant, which is built and tested but in no released run; the first and third join tests are run under each.
- What the first join test is run on: Report No. 1's own 2025 load, its sizing peak on Report No. 1's own definition, a change made after the test's first run on 2025's customer demand failed two of its parts; both results are printed.
- When every station runs cheapest first, new plant enters the order at its de-rated capacity, as the plant Britain has does, by the factors it is counted at for the standard; its size and fixed cost are unchanged.
- Under the plant Britain has first, new plant still runs up to its full capacity on the shortfall, by Report No. 1's own new-plant sum, carried line for line.
- When every station runs cheapest first, the new plant is still sized, and its mix chosen, on what the plant Britain has cannot meet (weak point 26).
- Under the two settings that take the 2020 wider system costs, wind and solar keep the central setting's firm credit while those costs are paid: the design as written (weak point 27).
- Sizewell B's 2035 is read as closed from 1 January 2035 (weak point 28).
- Coal's whole capacity counts for the standard where its running is cut (weak point 29).
- Two quantities of the design's list are not built: hydro's capacity (the model holds hydro as output, not capacity) and spare plant's output (it runs inside new open-cycle plant's).

<!-- v4-s45 notes end -->

## v4-s44 (23 Nov 2026; new keys only, for 2002 to 2025 and one carried year, 2026; no figure of v4-s43 moves)

Adds 74 keys to the figures file for 2002 to 2025 (and 2026 for the energy-saving scheme's level), read from the run file and restated to 2024 prices by
CPIH (ONS L522). Nothing in the model's method, inputs or run changes, and every v4-s43 figure is unchanged.

- `road.unit_cost.<year>.real`, 2002 to 2025 (2025 provisional), £ per MWh in 2024 prices: the road's cost of power
  per megawatt hour its fossil fleet generates. It is the run file's `fleet[<year>].gbp_per_mwh`, which is in the cash
  of its own year, restated by CPIH. In it: the fleet's fuel, running cost and gas transport; its new and spare plant's
  fixed cost and the pay of the coal kept open; and the output of the plant Britain had, actual and extra running, at
  the market price with the carbon taken out, with the merit-order uplift and the gas-price feedback on it, less the
  net-zero part of generators' grid and balancing charges. It is per megawatt hour of the fleet's own generation,
  station load included. Not in it: the kept nuclear, imports and pumped storage, the high-voltage grid, balancing,
  the costs the same on both roads, and VAT. It is the fossil fleet's power only, not the whole bill.
- `road.eesop_level.<year>.real` and `road.eesop_level_vat.<year>.real`, 2002 to 2026, £m in 2024 prices: the
  electricity side of the 2001 energy-saving scheme's (EESoP) level as the road keeps it, without VAT and its VAT
  apart (the run file's `on_the_road.years[<year>]`). The road takes it at its 2001/02 cash level and holds it flat in
  real terms, so it is £43.87m (VAT £2.19m) in every year; 2026 is 2025's level carried on, flat in real terms.

The new check `tests/test_no_v4_s43_figure_moves.py`, which every later release must pass: every v4-s43 key is in the
new figures file with the same value (to a relative 1e-9, the rerun's tolerance, since the same code gives different
last binary digits on different processors) and the same words; the only new keys are the 74 above; the keys allowed
to differ are those that name the release, its commit, the day of the run and its test-suite record, and the figure
register, which gains a row for each new key.

Run file, figures file and engine Clock export: as named in this version's `releases.yaml` row, each with its sha256.
The Clock and every published product stay on v4-s43.

What the test suite needs on another machine (the figures do not depend on either): the two tests in
`tests/test_fetch_data.py` that remake a text copy from its PDF need `pdftotext` 25.03.0 (poppler) first on the path,
the version that made the release's bytes; another version lays some pages out differently and the tests report the
copy as changed. `tests/test_cost_register_0168.py` checks the model's copy of the shared cost register against the
register's home, read from `SHARED_COST_REGISTER_HOME` or by default `/srv/aios/projects/report-series/shared-cost-register`;
where there is no home that one test skips, and a release suite must run in full. The rerun itself does not call
`pdftotext`. See RERUN.md.

## v4-s43 (24 Oct 2026; point release for Reliable Britain rev 1: each year's own Northern Ireland station list for 2002-05; merged and tagged on the private Gitea by the modeller, ADR 0014)

Decision 0197 (Richard Lyon, 24 Oct 2026, chief-executive's chat, session 20261019_083633_7f0f53, msg 8982, about 13:08
BST, read first-hand by the research-director, rule 0046): "each year's own list" (Q-0195-A option (b)). Card
t_b7f775eb. Base: v4-s42 (a3c8284, merged as b600aba).

| # | Change | Ruling | Effect (£bn, 2024 prices, 2002-24 end-of-period) | Years moved |
|---|---|---|---|---|
| 0 | v4-s42 | 0195 | | 140.298 |
| 1 | NI stations taken off UK capacity in 2002-05: each year's own DUKES list, classed as each list prints it (f2450b8, 59512c8). DUKES 2002 and DUKES 2003 Table 5.10 entered from the archived editions (end of May 2002 and end of May 2003; data/raw/dukes_s43/, checked cell by cell); DUKES 2004 and DUKES 2005 sheets of the stored DUKES 5.11 read by station name (they print no region column). Was: the 2006 list for all four years (nearest-year fill) | 0197 | +0.014 (+0.013680361) | 2002-05 |

NI fossil MW deducted (Kilroot's coal/oil row is NI coal, already out of GB coal, in every list):

| Year | List | NI CCGT | NI other | v4-s42 (2006 list) |
|---|---|---|---|---|
| 2002 | DUKES 2002 Table 5.10: Coolkeeragh oil 293; Ballylumford oil/gas 1,080 | 0 | 1,373 | CCGT 1,036, other 380 |
| 2003 | DUKES 2003 Table 5.10: Coolkeeragh oil 293; Ballylumford oil/gas 823 | 0 | 1,116 | the same |
| 2004 | DUKES 2004 sheet: Coolkeeragh oil 120; Ballylumford oil/gas 1,216 | 0 | 1,336 | the same |
| 2005 | DUKES 2005 sheet: Coolkeeragh CCGT 420; Ballylumford CCGT 996 | 1,416 | 0 | the same |
| 2006 on | unchanged | | | |

Headline 140.29823638029814 -> 140.31191674096607 (£140.3bn in print, unchanged). Range: £120.843bn (kept output at the
actual price) to £152.678bn (gas-price feedback, Krichene pair 0.61); v4-s42 £120.830bn to £152.671bn; prints £120.8bn
and £152.7bn, unchanged. The early-years check: calib_2002_pct 13.1% -> 19.1%, calib_2003_pct 24.5% -> 21.3%,
calib_2004_pct 14.8% -> 12.3%, pooled 17.9% -> 16.8% (-£3.51 -> -£3.29 per household); it still passes (30.0% and
£25.00 limits). The ni_fossil_nearest_year fallback no longer fires (it did for 2002-05 in v4-s42, 1,416 MW each).

Loose labels, followed as printed (decision 0197 leaves the class of loosely labelled old plant open): DUKES 2002, 2003
and 2004 print the whole of Ballylumford as one "oil/gas" row (1,080, 823 and 1,216 MW), although DUKES 2006 dates
Ballylumford C (616 MW CCGT) to 2003 and DUKES 2005 prints Ballylumford as CCGT 996 MW from 2002. As printed it is NI
'other' (half off GB other gas, half off GB oil), not NI CCGT, in 2002-04. Coolkeeragh is "oil" in 2002-04 and CCGT
from 2005. The DUKES 2002 chapter 5 text speaks of "four major power stations" in Northern Ireland; its Table 5.10
lists three (no Belfast West): the table is followed. The effect of the Ballylumford label is measured in the release
note.

Also in, moving no value (text only; the v4-s42 closure check t_800f7ca9, on the research-director's instruction):
- the `ni_fossil_mw` docstring ("Editions before 2006 list none") and the `ni_fossil_nearest_year` description, which
  Annex C's engine summary prints ("for a year the NI source does not cover"), now say what the engine does (0197 C);
- spec 4.3, the 2016-2019 row now states what the engine reads: BEIS EGC 2016 Annexes Table 19, "CCGT H Class" and
  "OCGT 600MW 500 hr", 2018 commissioning, medium (2014 prices);
- `balancing.mbss_march_2011` docstring and the C1 csv note (`uk-auction-revenue-2013-20-calendar.csv`, 2016 row): ruled
  in decision 0195, no longer "Richard's to rule" / "pending Richard"; the value column is untouched;
- the `wind_gw_dukes_flat` fallback description names Northern Ireland: DUKES 5.6.E is UK wind, so 2002-08 wind
  includes NI (the declared UK basis, decision 0195);
- the `carbon.co2_t_per_mwh_coal` docstring: it said every HMRC CPS row gives the same coal factor to 3 s.f.; the rows
  imply 0.32257 (from Apr 2013), 0.30876, 0.31233 and 0.30958 t/MWh; the first row is used, unchanged (analyst's sort,
  open-items-sorted.md item 3; the factor itself is a choice put to Richard, not changed here);
- the shared cost register v4-s43 (`data/register/shared-cost-register-v4-s43.csv`, sha256 e38ae577...f5b8, 590 rows),
  numerically identical to v4-s42 (only the release label and engine-commit text differ). The Clock and Report No. 2
  pins are not changed;
- Annex E carries the v4-s43 step (`tests/test_change_log_v4_s43.py`), so it runs from v4-s37 to v4-s43;
- re-pins of the value tests this change moves, each from the sealed values (listed in the release note).

Run file `out/v4/2026-10-24-s43.json`; figures `out/figures/v4-s43.json`; engine Clock export `out/clock/v4-s43.json`
(the live Clock is not changed). sha256 of each in the `releases.yaml` row.

## v4-s42 (24 Oct 2026; point release for Reliable Britain rev 1: the seven input-audit fixes; merged and tagged on the private Gitea by the modeller, ADR 0014)

Decision 0195 (Richard Lyon, 24 Oct 2026, chief-executive's chat, session 20261019_083633_7f0f53, read first-hand by
the research-director, rule 0046): msg 8539, about 09:49 BST, "And of course we're fixing these before issueing the
technical paper at rev 1."; msg 8676, about 10:36 BST, "yes to all three". Card t_4c8d4798; fixes built and measured on
card t_9d806708 (candidate branch head 7a78b7b). Base: v4-s41 (919ae75).

Changes, each with its own effect on the headline as measured alone against v4-s41 on the unsealed candidate (M4,
t_9d806708; £bn, 2024 prices, 2002-24 end-of-period total), confirmed together by the cut export, 140.29823638029814:

| # | Change | Ruling | Effect | Years moved |
|---|---|---|---|---|
| 0 | v4-s41 | 0184 | | 140.342 |
| 1 | A1: Kilroot coal 2010-11 520 MW, not 662 (the 142 MW OCGT inside the 'DUKES 2010'/'DUKES 2011' row counted in NI 'other'; 34c4edf) | 0195 | +0.082 | 2010, 2011 |
| 2 | A2: NI CCGT 2006 1,036 MW, Coolkeeragh ('N. Ireland') counted, not 616 (5f02e16) | 0195 | -0.006 | 2002-06 (see the known effect below) |
| 3 | A3: gas transport 2021-25 at National Gas's published uniform rates (exit capacity at DC points plus Exit RRC, GNTS exit), CY = 0.75 GY(y-1) + 0.25 GY(y); 2002-20 keep the CPIH back-cast (0f5b5ee) | 0195 | +0.122 | 2021-24 (2025 provisional) |
| 4 | A4: 2025 costed on EGC 2023, the set in force at the end of 2025 (EGC 2025 first published 14 Jan 2026); EGC 2025 from 2026 (55adc21) | 0195 call 3 | 0.000 | 2025 provisional only |
| 5 | A5: 2011 gas plant on the PB 2011 update (Aug 2011), Appendix B Nth-of-a-kind medium (3fd93fb) | 0195 call 3 | +0.008 | 2011 |
| 6 | C1: UK ETS auction revenue 2016 £342.2m, not £311.0m (EC Oct and Dec 2016 per-auction tables; 5262430) | 0195 | 0.000 | 2016 split of NZ1c only |
| 7 | D1: balancing FY2010/11 on basis (i), MBSS March 2011 "TOTAL (excl TLIC)" before the Net Imbalance Adjustment, £584.2m external + £101.6m internal (CPIH interpolation) = £685.78m, was £851.41m (b0fdfb1) | 0195 call 1 | -0.246 | 2010, 2011 |
| 8 | Interaction of the seven, measured together | | -0.003 | |

All seven together: -0.044 (140.342 -> 140.298). Range: £120.830bn (kept output at the actual price) to £152.671bn
(gas-price feedback, Krichene pair 0.61); v4-s41 £120.884bn to £152.740bn, same two options.

Not in (decision 0195): D1 basis (ii), NIA netted (07a23bd); B1, GB-only wind 2003-08 (025fb24): wind 2002-08 stays on
the UK (including Northern Ireland) basis, a declared basis; the A5 price-base 2010 variant (bf7b231).

Also in, moving no figure:
- spec 4.3 table corrected to the stated rule (0195 call 3): 2002-2010 Mott MacDonald 2010; 2011 PB 2011; 2023-2025
  EGC 2023; EGC 2025 from 2026. The `fossil_fleet.edition` docstring says the same. Text only.
- the shared cost register v4-s42 (`data/register/shared-cost-register-v4-s42.csv`, sha256 cac50cb5...facd, 590
  rows), built by the register home's own tools; it moves BSUOS 2010-11 (D1) and ETS_POWER 2016 (C1) and RB's
  generators'-share rows; the Clock and Report No. 2 adjustment rows absorb them. The Clock and No. 2 pins are not
  changed: they stay on their own releases.
- Annex E (`annex_e_change_log`, reference/change_log_v4_s39.json) carries the seven v4-s42 steps and their
  interaction, so it runs from v4-s37 to v4-s42 with nothing unexplained; `tests/test_change_log_v4_s42.py`.
- re-pins of the value tests the seven fixes move, each from the sealed values and attributed to its fix (listed in
  the release note).

Known effect of A2, stated, not ruled (Q-0195-A in decision 0195): the engine fills 2002-05 with the nearest NI station
list it reads, 'DUKES 2006' (its existing nearest-year rule, unchanged in v4-s42). With Coolkeeragh CCGT (420 MW,
commissioned 2005) now counted in 2006, it is also deducted from GB CCGT in 2002-04, before it existed. Measured on
v4-s42 (isolation run, Coolkeeragh not deducted in 2002-04 against v4-s42 as cut; t_4c8d4798): headline -£0.002bn (no
printed change). Printed figures it moves (without it -> v4-s42): calib_2002_pct 17.1% -> 13.1%; calib_2003_pct 23.3%
-> 24.5%; calib_2004_pct 13.7% -> 14.8%; calib_pooled_2002_04_gbp_hh -£3.48 -> -£3.51; calib_pooled_2002_04_pct 17.8%
-> 17.9%; and 44 table cells (table_calibration_early 11, annex_b_cash_1 7, table_household_by_year 6, the Annex A
register 5, table_results_by_year 3, table_one_at_a_time 3, table_choice6 2, table_gap_per_mwh_by_year 2,
table_npg_working 2, table_choice3 1, dup_c_by_year 1, table_sensitivity_rows_0144 1), listed cell by cell in the
release note. The early-years check still passes (pooled 17.9% against the 30.0% limit; -£3.51 against £25.00).

Open, stated, not decided: the A5 price base (PB 2011 prints none; 2011 taken; 2010 measures the same to £0.00004bn,
no printed difference); coal 2011 stays on Mott MacDonald 2010 (outside the gas-plant rule; PB 2011's coal plant has no
NOx abatement).

Run file `out/v4/2026-10-24-s42.json`; figures `out/figures/v4-s42.json`; engine Clock export `out/clock/v4-s42.json`
(the live Clock is not changed). sha256 of each in the `releases.yaml` row.

## v4-s41 (24 Oct 2026; point release for Reliable Britain Figure 14.1 per MWh; merged and tagged on the private Gitea by the modeller, ADR 0014)

Decision 0184 (Richard Lyon, 23 Oct 2026, chief-executive's chat msg 7888, about 23:58:59 BST: "No, we've plenty of
time. We can do our model run in a few hours. Do it."), on the term he was told: no existing figure changes. Card
t_ad7dadc5. Base: v4-s40 (b4ecc3f).

- `table_results_by_year` gains two columns, 2002-25 (2025 provisional, flagged as the other 2025 rows are), £/MWh in
  2024 prices: `nz_bill_gbp_per_mwh` (the actual bill per MWh billed) and `rb_bill_gbp_per_mwh` (the road's bill per
  MWh billed). Each is the row's own unrounded bill (`bills[y].totals.nz_real` / `.go_real` in 2024 prices) x 1,000
  over the billed volume `years[y].volume_twh`, the volume the paper already uses for per-MWh figures (R19 (a),
  decision 0163). Built in `tools/figures_keys/core.py`; the run file gains nothing. No method change, no new input.
- Tests: `tests/test_v4_s41_bill_per_mwh.py` (7). Red first: 5 failed, 2 passed; green 7 passed. The guard that every
  v4-s40 key is unchanged rebuilds the full figures file from the v4-s40 run file and, with the two columns taken
  out, requires it byte for byte equal to the released `out/figures/v4-s40.json`.
- Headline and range unchanged: 140.34228772292403 / 120.88436340294085 / 152.73969358722132 (£bn, 2024 prices,
  2002-24 end-of-period total).

## v4-s40 (23 Oct 2026; Reliable Britain step-3 corrections; merged and tagged on the private Gitea by the modeller, ADR 0014)

The release decision 0175 calls for (Richard Lyon, 23 Oct 2026, "Yes." at 06:13:51 UTC to the five-point question,
verified on card t_3fa29312): step-3 items 1, 2 and 9, each option (a). Built test-first on card t_4f5c4803
(continuing t_9296014c); cut on card t_18235261. Base: v4-s39 (bf40236).

Changes, each with its own effect on the headline as measured alone against the v4-s39 readings on the M4 (t_4f5c4803
job E; £bn, 2024 prices, 2002-24 end-of-period total), confirmed together by the cut export, 140.34228772292403:

| # | Change | Ruling | Effect | Years moved |
|---|---|---|---|---|
| 0 | v4-s39 | 0159-0170 | | 141.625 |
| 1 | Item 9: the ruled kept-coal rows exported as method checks, `one_at_a_time.method_checks`, 13 printed keys and `table_method_checks`; none can set a range end | 0175 item 9 (a) | 0 | none |
| 2 | Item 1: a permit-derived coal energy limit is absolute (`$GASCF_COAL_CEILING`: `absolute` central; `floored` = v4-s39). Energy limit only, no station-by-station timetable | 0175 item 1 (a) | -3.478 | 2012, 2013 |
| 3 | Item 2: kept coal's M3 margin on the revenue the road assigns its output (`$GASCF_M3_MARGIN`: `road` central; `observed` = v4-s39) | 0175 item 2 (a) | +2.195 | 2017, 2019, 2020, 2023, 2024 (2025 provisional) |

The single-item effects add up to the all-together change, -1.283. Range: £120.884bn (kept output at the actual
price) to £152.740bn (gas-price feedback, Krichene pair 0.61); v4-s39 £122.167bn to £152.675bn, same two options.

Also in, moving no figure:
- the workbook cache (PR #2, 68ef50f, merged as ddeeab8; the same patch as 107b318 on v4-s39): workbooks read once
  per process, in memory only. Byte-identical run files with and without it on v4-s39 (t_795327e7) and on v4-s40
  (t_4f5c4803); no disk cache;
- the ADR 0017 docs (f12d3c6, cherry-picked as 915ea19 and merged with main): AGENTS.md, memory.md and the
  release-suite-run note;
- re-pins of the two central test pins items 1 and 2 move (household step 5; the moe_crisis_0069 central gap), each
  attributed to its item (ba64019);
- Annex E (`annex_e_change_log`, reference/change_log_v4_s39.json) carries the three v4-s40 steps after the v4-s39
  ones, so it runs from v4-s37 to v4-s40 with nothing unexplained.

Legacy check: with items 1 and 2 off (`floored` + `observed`), the v4-s40 code reproduces the v4-s39 run file byte
for byte once item 9's added `one_at_a_time.method_checks` block is removed and `meta.engine_version` reads v4-s39
(t_18235261 job E). The run-file counterfactual text is unchanged.

Fixes before the cut (decision 0177, Richard 23 Oct 2026: "No, fix it first ... make best efforts to get this last
model run correct"; card t_68fa7aba), each test-first, one commit each:
- Clock export `cm_paid_gbp` is the engine's CM paid (LCCC levy, register `CM_PAID`), not the Clock's net-zero CM
  line (0168; cm-sources.md, t_98dc74dc). 2024: £343.819m -> £1,256.981m cash. NZ5, the range and the headline do not
  read it. The frozen v4-s39 export keeps its wrong values (2017-25): a recorded, dated known fault in
  tests/test_releases.py `KNOWN_FAULTS`, checked to the penny.
- The generators' share before VAT test pin 8.674 -> 8.632, attributed to item 1.
- Annex C gas-feedback equation says "both ways", as the engine runs it; the early-years check labels no longer say
  "fails" while it passes.
- `sourced.ucl_*` keys for every pinned UCL cell under both rounding rules, with the counts (0175 item 22 (b)).
- Run file `fleet[y].kept_coal_pay`; a test that the life-extension check's 0.0 comes from the nil floor.
- Part A's register-read merged (1509fd6): every covered series, `CM_PAID` included, read from the shared cost
  register v4-s39 with the 0168 guard.
- cut(): the post-release check runs on every cut; the gate keeps its full suite output and junit (out/tests/,
  pinned in the row, carried into the bundle); `DISCLOSED_FAILURES` emptied (0111's test 7 passes).

Run file `out/v4/2026-10-23-s40.json`; figures `out/figures/v4-s40.json`; engine Clock export `out/clock/v4-s40.json`
(the live Clock is not changed). sha256 of each in the `releases.yaml` row.

## v4-s39 (22 Oct 2026; Reliable Britain corrected; not yet tagged, Richard tags it; LOCAL ONLY until his "publish")

The one corrected release for Reliable Britain (card t_a6fd25b7). Base b2d7df5 (v4-s38, a local working base, never
released). Rulings: decisions 0159-0170 (0046 check of Richard's words for 0164-0170 by t_e62f8358). Corrections log:
C-005, C-007, C-008, C-009, C-011.

Changes in build order, each with its own effect on the headline as measured on the merged code at that point
(£bn, 2024 prices, 2002-24 end-of-period total; measured on the release-candidate builds named, then confirmed by the
cut export, 141.62490946652264):

| # | Change | Ruling / log | Effect | Headline after |
|---|---|---|---|---|
| 0 | v4-s37 as released | 0144 | | 141.101 |
| 1 | Rugeley 1,006 MW (DUKES 2004-16), TNUoS zone 18 (b2d7df5) | 0159; C-005, C-007 | +0.592 | 141.693 |
| 2 | RB v1.1 items needing no ruling (rb-v1.1, t_bf883717): keys, held rows, annex generator | 0160, 0162 | +0.000 | 141.693 |
| 3 | FiT scheme years 1-5 from Ofgem's annual reports | C-008 | +0.003 | 141.696 |
| 4 | Five closures at their last DUKES edition MW: Barry 235 (DUKES 2018), Fawley 968 (2012), Deeside 515 (2017), Ironbridge 900 (DUKES 2013, after its biomass conversion; 940 MW coal is the other reading), Uskmouth 230 (DUKES 2017; 363 MW is the other reading) | C-009; 0169 (Ironbridge) | +0.000 (Ironbridge then reaches the engine through M2: at 1,000 MW the headline would be +0.044) | 141.696 |
| 5 | Coal: M2 closure test at the road's own load factor, M3 (a) kept coal paid its fixed cost less its margin, M4 filter running cost in the price | 0163 | +6.589 | 148.285 |
| 6 | M6 gas burn both ways in the gas-price feedback; F7 keys | 0163 | +3.603 | 151.888 |
| 7 | M9 B: merit-order uplift re-estimated on outturn with direct coefficients, May 2021-Dec 2023 (Shao elsewhere) | 0164 | -24.310 | 127.578 |
| 8 | Coal hours reading (i): every coal station on its real permit hours, incl. the 2011-14 LCPD opt-outs and the kept LCPD stations held; H2 2020 pro rata | 0166; C-011 | -6.012 | 121.566 |
| 9 | M7 carbon at the merit-order marginal plant from 2009 (alone +8.370) and M8 MID half-hour shape in both Britains from 12 Sep 2016 (alone +1.807); together | 0167 | +10.570 | 132.137 |
| 10 | Generators' share of BSUoS and TNUoS, net-zero part, as a cost of real Britain, way 2 (+8.674 before VAT; +8.837 with VAT, alone) | 0167 | +8.836 | 140.973 |
| 11 | RO mutualisation payments received, counted in the RO, scheme-year basis | 0169 | +0.652 | 141.625 |
| 12 | Lost-value double count fixed (t_6c0411d4 item 5); measure (c) keys (0170); run-file and key labels follow the rulings | 0162, 0170 | 0 | 141.625 |

Range: £122.167bn (kept output at the actual price) to £152.675bn (gas-price feedback, Krichene pair 0.61); v4-s37
£123.642bn to £152.858bn, same two options. Methods-page and sensitivity rows (O1-O3, R4 (b), M5 at £81/kW borrowed,
M10, A5) cannot set a range end; case B stays out (R20); the carbon options O6a, O6b and O9 are dropped (0164).

Flags, not settled here:
- RO mutualisation: payments received (£525.5m cash, built) against billed (£526.4m); scheme-year (+0.652, built)
  against payment-year (+0.584, arithmetic only).
- Generators' share: +£8.674bn before VAT, +£8.837bn with VAT (alone); the paper must say which it quotes.
- Measure (c) keys (`dup_*`, decisions 0170 and 0173): choices ruled, decision 0173 (P1 (i) the second system's own
  costs, schemes and CCL out; P2 (i) VAT in on households' share; P5 R1, with the R2 low end `dup_c_low_r2_gbp_bn`
  for Annex D); P3 (0167 way 2), P4 (M7, a limitation) and P6 (0144) are method already ruled. Richard's words for
  0173 come from the chief-executive's chat (card t_895ec83d), not heard by Research; no 0046 check of them is
  recorded on this card. The alternative keys stay as built; none sets a range end. They read the run's own lines;
  reading the shared cost register itself is card t_8962720c (0168).
- M6 (0163) both ways stays the central; the v4-s38 floored reading is now reachable as an explicit setting,
  `$GASCF_M6_FEEDBACK=floored`, used only by the guards that reproduce frozen releases.
- `annex_e_bridge` is replaced by `annex_e_before_after` and `annex_e_change_log` (t_6c0411d4).
- `calib_pooled_2002_04_passed` is now True (2002-04 pooled: -£3.48 a household against £19.54 of lines, 17.8%);
  in v4-s37 it was False (C-004).

Run file `out/v4/2026-10-22-s39.json`; figures `out/figures/v4-s39.json`; engine Clock export `out/clock/v4-s39.json`
(the live Clock is not changed). sha256 of each in the `releases.yaml` row.

## v4-s37 (20 Oct 2026, under decision 0144; not yet tagged; Richard tags it)

Decision 0144 (Richard Lyon, 20 Oct 2026: "Yes, take all the recommendations (headline about £141bn)"), on the
modeller's decision sheet for the critic's review of v4-s36 (card t_1a09bedf, first version, sha256 b3ec6479...).
Spec §15.6 records the rulings; `tests/test_s37_0144.py` holds the sheet's tests 1-7 (12 tests, each red on v4-s36
for the right reason first).

1. **1A, extra running at the market price.** The extra output of the plant real Britain had is charged what its
   actual output is charged, each month (actual price less carbon, plus the merit-order uplift, plus the gas-price
   feedback), in place of its fuel, running and gas-transport cost. `Settings.extra_running` ('market' central,
   'cost' the v4-s36 mix, a methods-page sensitivity row).
2. **2A, the gas-price feedback has its demand side.** dP/P = dQ / ((e_s + e_d) × Q), Albrizio et al. (2022)
   equation 5, central pair 0.06 + 0.169 (Albrizio's own: Krichene 2005 Table 5 supply, Albrizio Table 2 EU-weighted
   demand). Supersedes 0033's central 0.16. The range row is Krichene's world long-run pair 0.16 + 0.45 = 0.61. The
   line-116 comment (which had the direction of the gap backwards) is rewritten. Case B's 'high' (0.06, supply only)
   is left as it was; what it means under the new formula is open (0144 note 2).
3. **3A** Shao pooled stays central; the UCL 2021-23 row is a sensitivity row; key `note_uplift_2021_23_probably_low`.
4. **4A** The engine's four-block stack estimate moves to the methods page; the range ends are named by switch
   (`headline_low_end_switch`, `headline_high_end_switch`, `headline_range_text`).
5. **5a** "collected by nobody in GB" becomes "carbon in the power price not collected as UK carbon tax (the rest)".
   **5b A** The headline is "Extra cost of net zero on electricity bills, paid by bill-payers".
6. **6** Cottam is `mixed` and closes on its real date, 30 Sep 2019; its margin test is stored in `work/s37-cottam/`.
7. **7A** The energy-saving schemes line stays, stated as one-sided; the line-out row is a sensitivity row.

Run file `out/v4/2026-10-20-s37.json` (exported 20 Oct 2026); figures `out/figures/v4-s37.json`; Clock export
`out/clock/v4-s37.json`. sha256 of each in the `releases.yaml` row.

### What moved against v4-s36 (all live figures, 2024 prices, end-of-period totals unless stated)

| Figure | v4-s36 | v4-s37 | Change |
|---|---|---|---|
| Extra cost of net zero on electricity bills, 2002-24 | £161.207bn | £141.101bn | −£20.106bn |
| Range, low end | £121.802bn (gas-price feedback, elasticity 0.06, supply only) | £123.642bn (kept price at the actual price) | +£1.840bn |
| Range, high end | £185.530bn (merit-order uplift, engine's own stack) | £152.858bn (gas-price feedback, Krichene pair 0.61) | −£32.672bn |
| 2024, national | £13.989bn | £12.900bn | −£1.089bn |
| 2025 provisional, national | £15.526bn | £14.248bn | −£1.278bn |
| 2025 provisional, per household | £549.54 | £504.32 | −£45.22 |
| Merit-order uplift, 2002-24 | £37.945bn | £57.255bn | +£19.310bn (now on the extra running too) |
| Non-power gas estimate, central, 2002-24 | £11.014bn | £8.772bn | −£2.242bn (e 0.229) |
| Case B, 2002-24 (outside the range) | £61.640bn | £41.869bn | −£19.771bn |
| Early-years check, 2002-04 pooled (2025 prices) | 36.1% | 36.6% | +0.5 points (0111: still red, disclosed) |

### Sensitivity rows (0144), headline 2002-24 and change from £141.101bn

| Row | Headline | Change |
|---|---|---|
| 1C extra running at cost (the v4-s36 mix) | £164.206bn | +£23.105bn |
| 2B gas-price feedback, Krichene world long-run pair 0.61 | £152.858bn | +£11.757bn |
| 3B uplift 2021-23 from UCL's short-run estimate (preprint) | £116.723bn | −£24.379bn |
| 4 uplift from the engine's four-block stack (methods page) | £174.270bn | +£33.168bn |
| 5bB B's measurable part, a partial whole-Britain view | £105.776bn | −£35.325bn |
| 7B energy-saving schemes line out | £131.898bn | −£9.203bn |

Keys added (22): the sensitivity rows (`sens_*` of `tools/figures_keys/sens_0144.py`, a table and a note), the
range-end switch names and text, `gas_feedback_e_supply_central`, `gas_feedback_e_demand_central`, and three sourced
keys for the pairs' sources. Keys removed (4): `gas_feedback_e_low`, `npg_estimate_2002_24_high_gbp_bn`,
`sens_e006_2002_24_gbp_bn`, `sens_e034_2002_24_gbp_bn` (all supply-only elasticities, gone with the formula).

Recompute, do not copy: read every figure again from `out/figures/v4-s37.json`.

## v4-s36 (re-cut 2, 20 Oct 2026, under decision 0133; not yet tagged; Richard tags it)

Decision 0133 (Richard Lyon, 20 Oct 2026, "a", to "correct the model to the matching year (7.4%), and say so"):
the reliability margin is the midpoint of NESO's T-1 2027/28 recommendation (ECR 2026 p.5, "a de-rated margin in the
range 4 to 5 GW") divided by NESO's 2027/28 Base Case peak (ECR 2026 Data Workbook, Figure B1, Base Case 2026 ACS
peak, 61 GW). The low and high ends use the same peak. Before, the engine divided by the 2030/31 peak (64.2 GW) and
its comment called the quote T-4. NESO does not publish the percentage; it is this division. This re-cut replaces
the 0122 cut at 2fea228 (tag target 8328ac9), never tagged.

Run file `out/v4/2026-10-20-s36.json` (re-exported 20 Oct 2026); figures `out/figures/v4-s36.json`; Clock export
`out/clock/v4-s36.json`. sha256 of each in the `releases.yaml` row.

### What moved against the 2fea228 cut (all live figures, 2024 prices)

| Figure | 2fea228 cut | Re-cut 2 | Change |
|---|---|---|---|
| Spare margin, central / low / high | 7.009% / 6.231% / 7.788% | 7.377% / 6.557% / 8.197% | +0.37 / +0.33 / +0.41 points |
| Extra cost of net zero, 2002-24 | £161.275bn | £161.207bn | −£0.068bn |
| Range, low end (gas-price feedback, elasticity 0.06) | £121.870bn | £121.802bn | −£0.068bn |
| Range, high end (merit-order uplift, engine's own stack) | £185.598bn | £185.530bn | −£0.068bn |
| 2024, national | £13.992bn | £13.989bn | −£0.003bn |
| 2025 provisional, national | £15.530bn | £15.526bn | −£0.004bn |
| 2025 provisional, per household | £549.66 | £549.54 | −£0.13 |
| Capacity Market extra (NZ5), 2002-24 | £0.949bn | £0.933bn | −£0.016bn |
| Early-years check, 2002-04 pooled (2025 prices) | 34.6% | 36.1% | +1.5 points (0111: still red, disclosed) |

A larger margin gives Reliable Britain more spare plant of its own, so its fleet costs a little more and less of
the Capacity Market counts as net zero's: the gap falls. 143 figures keys move; every one comes from the margin
(the uplift, the fixed lines and every input are unchanged; the guards that reproduce v4-s35 pass on the old margin).
Three keys are added: `sourced.ecr2026_t1_derated_margin_low_gw` (4), `..._high_gw` (5) and
`sourced.ecr2026_base_case_peak_2027_28_gw` (61), each with source, locator and an engine check.

Recompute, do not copy: read every figure again from the re-cut `out/figures/v4-s36.json`.

The Clock export's Capacity Market block moves with it (net-zero share, cash): 2024 £198.68m -> £195.52m, 2025
£212.78m -> £209.10m, every year 2017-25 down; its balancing, grid and baseline blocks are unchanged. The public Clock
is not touched (0004); it moves only if Richard re-pins it.

### Release checks

- Suite at b0be4bc, single process: 1,249 passed, 2 failed, 55.8 min. The two are the ones the cut accepts by name:
  `tests/test_fossil_like_for_like.py::test_early_years_gap_close_to_net_zero_extras_pooled` (0111, disclosed; now
  36.1% against the 30% limit) and `tests/test_releases.py::test_latest_release_series_equal_engine_code`
  (release-pending). Post-release check `tests/test_releases.py`: 20 passed.
- sha256: run file 24a52094d4cb020f56bbf4d14104603d6fa92918b4c8bcc97639033fa51e5ce8; figures
  b6a6da959c6c9e646267087db3181ca59cbbf3be355b2858e0cdb6e4dea5e6ab; Clock export
  50accde0cfd264a3a57a2a1a4dc1d61cadcc67610f9a166e9e79004267865955.
- figures.json: 525 keys, no key value None (the 8 empty strings are meta fields `print_prefix` and `period`, as in
  the 2fea228 cut).
- figures meta.commit = the row's commit = tests.commit = b0be4bc7cdb5c28bd7095b656e9001fd51988657, the cut commit.

## v4-s36 as re-cut at 2fea228 under decision 0122, 20 Oct 2026 (superseded by re-cut 2 above; never tagged)

Decision 0122 (Richard Lyon, 19 Oct 2026, "Yes", to "May the modeller fix these and repackage the release?"): v4-s36
was never tagged, so it is re-cut with the gaps filled and the inconsistencies fixed. This replaces the cut at f82e9f9
(release files at 7c36280, bundle at 101d0dc) in full; 0119's approval of 101d0dc is replaced by the new commit, which
Richard approves before it is tagged.

Run file `out/v4/2026-10-20-s36.json` (re-exported 20 Oct 2026; replaces `2026-10-19-s36.json`, never released);
figures `out/figures/v4-s36.json`; Clock export `out/clock/v4-s36.json`. sha256 of each in the `releases.yaml` row.

### What moved against the f82e9f9 cut (bundle 101d0dc)

No headline moved. Every value in the run file is equal except `meta.run_date` and the new
`release_step_effects` field below.

| Figure (2024 prices unless stated) | f82e9f9 cut | Re-cut |
|---|---|---|
| Extra cost of net zero, 2002-24 | £161.275bn | £161.275bn (unchanged) |
| 2025, provisional, per household | £549.66 | £549.66 (unchanged) |
| `sens_grid_rpi_x_2002_24_gbp_bn` | 162.712 (left in 2025 £ by mistake) | £156.699bn (2024 £, as labelled) |
| `scot_share_alt_gap_effect_2002_05_gbp_m` | 0.126 (2025 £) | £0.121m |
| `scot_share_alt_level_shift_gbp_m` | 270.07 (2025 £) | £260.09m |

Recompute, do not copy: read every figure again from the re-cut `out/figures/v4-s36.json`.

### Added (0122 card items 1, 2, 7 and the needs file)

- **Sourced section (0100), 51 keys** `sourced.*` from `data/figures/sourced.yaml`: value, units, source, locator, the
  file read, claims ID (41 as settled with the writer on 17 Oct; 10 flagged `claims_id_tbc`, no ID invented) and
  status. 27 are checked against the engine's own copy of the same figure. Derived entries carry their arithmetic.
- **Modelled keys and tables** (`tools/figures_keys/recut_0122.py`): `sizing_peak_halfhour_2024`,
  `rpi_x_effect_2002_24_gbp_bn` (-£4.577bn), `cm_nuclear_suspended_effect_2017_24_gbp_m` (+£89.54m, 2024 prices; one more build in
  `release_step_effects`), `table_exceptions_register`, `table_calibration`, `table_household_by_year`,
  `annex_b_annual_tables`, `annex_c_engine_summary`, `annex_e_bridge`, `release_version`, `release_commit`, and
  `household_share_gb_2024_pct` (context only). Annex A, `annex_a_figure_register`, is written over the whole file.
- **Plain labels**: every one-at-a-time row carries `plain_option`.
- `sens_grid_base_high_2002_24_gbp_bn`: label now says it equals central by construction (renewal high = central,
  v4-s35 T4); the switch is wired (renewal low moves the headline by +£4.1bn).

### Release records agree

figures.json `meta.commit`, the row's `commit` and its suite record `tests.commit` all name the commit the cut ran at,
2fea2284361bacb1d649701c40a5528dcea78767. The tag names the next commit, which adds only release files;
`gascf.bundle` now refuses any other source and writes both commits into the bundle's RERUN.md.

### Release checks

- Suite at 2fea228, single process: 1,239 passed, 2 failed, 55.4 min. The two failures are the ones the cut accepts by
  name: `tests/test_fossil_like_for_like.py::test_early_years_gap_close_to_net_zero_extras_pooled` (0111, disclosed)
  and `tests/test_releases.py::test_latest_release_series_equal_engine_code` (red until the new row exists). Post-release
  check `tests/test_releases.py`: 20 passed.
- sha256: run file 804303b0fff7084d5a622d18d946a727db9000e4765e56d3cd9eab1da9e51117; figures
  81f464de09d118d48b9d7afee56803c6a29d177302c85295e0ef337545748e58; Clock export
  bd4dba782b96b3065c4036540f7f0ca7759ada9fb8926abeae001e747e6acce3 (its figures equal the f82e9f9 export's; only its
  meta moved).
- figures.json: 522 keys, none None.

### Not in this release (as before, plus 0122's list)

- Not engine outputs: annex D (derived figures) and annex F (changelog); `doi_version`, `doi_concept`,
  `review_window_end_date` and `paper_version` (publication metadata); `release_repo_url` (the public repository of
  0040 does not exist yet).
- As in the f82e9f9 cut: `sens_drax_converts`, `sens_cost_high`, `wh_peak/median_nz_price`, `headline_lec_uncapped`,
  `cca_upper_bound`; the nuclear CM column stays variant D (0118).

## v4-s36 as first cut at f82e9f9, 19 Oct 2026 (superseded by the re-cut above; never tagged)

Everything below still describes the release, except the file names, sha256 values and the suite record, which the re-cut replaced (`2026-10-19-s36.json` is now `2026-10-20-s36.json`).

Run file `out/v4/2026-10-19-s36.json`; figures `out/figures/v4-s36.json`; Clock export `out/clock/v4-s36.json`.
sha256 of each in the `releases.yaml` row. All £ below are 2024 prices unless stated; "unreleased" until the tag.

### Headline against v4-s35 (live figures, 2024 prices)

| Figure | v4-s35 | v4-s36 | Change |
|---|---|---|---|
| Extra cost of net zero, 2002-24 total | £177.763bn | £161.275bn | −£16.488bn |
| 2024 (latest full year) | £14.892bn | £13.992bn | −£0.900bn |
| 2025, provisional | £16.296bn | £15.530bn | −£0.766bn |
| 2025, provisional, per household | £576.79 | £549.66 | −£27.13 |

Recompute, do not copy: every report figure taken from v4-s35 must be read again from `out/figures/v4-s36.json`.

### Rulings built (Richard Lyon; decision files in `reports-programme/programme/decisions/`)

- **0108** (19 Oct): the modeller's recommendations on items that move no headline: 1.2, 1.5 (b), 1.6 (a), 1.7 (a),
  1.9 (a), 1.10 (a), 1.11-1.13, 1.15, 1.16, 1.17, 1.18, 1.20; agent rulings 2.1-2.25 except 2.4.
- **0110** (19 Oct): 1.8 (b), the actual system's own firm test on the same basis as Reliable Britain's under
  contracted interconnectors; 1.19 shortfall rule (b), a methods-page sensitivity 2013-20, and 2019-20 ETS revenue on
  calendar years.
- **0111** (19 Oct): 1.3 (b). Ticket 13 test 7, the pooled 2002-04 early-years check, stays red (34.6% against the
  30% limit) and is disclosed; the release accepts that one failure by name.
- **0112** (19 Oct): 1.4 (a). The printed range is set by `SWITCHES` plus the metered-interconnector row, grid
  RPI-X, CCL cash-frozen, 2001 levels cash-flat and the £85.5m NFFO row. Methods-page rows (UCL row M8 among them) and
  case B stay out.
- **0117** (19 Oct): build case B (ticket 22), the non-power gas estimate (ticket 38) and the register keys that only
  read fields the run has, then cut.

### New in v4-s36 under 0117

- **Case B (ticket 22; 0029, 0034, 0048, 0095).** Three plain second runs: closures as they happened; plus elasticity
  0.06; plus kept output at the actual price. Run-file block `sensitivities_case_b`. Case B is not the central case
  and is outside the range. Its sign check fails and is recorded openly (0034): negative gap in 2013, 2022, 2024 and
  2025. Case B gap 2002-24 £61.708bn; 2025 provisional −£1.158bn. Reliable Britain's extra gas burn for power in
  2025 with closures as they happened is 264.69 TWh (the paper's 264.7, now from the build), a gas-price rise of
  35.3% at elasticity 0.16 and 94.3% at 0.06. One-off check on v4-s35 code: 264.6874 TWh, 0.35345, 0.94254, all
  within the spec's tolerance. Reason text, one constant: "Rejected as the central case: 0.06 is a short-run supply
  elasticity (Krichene 2005, Table 5, used by Albrizio et al. over a 12-month horizon) applied to two decades of
  extra demand."
- **Non-power gas estimate (ticket 38; 0070, 0099, 0033, 0108 item 1.9 (a)).** A labelled estimate of the extra cost
  to Britain's other gas users from Reliable Britain's higher gas price, net of UK producers' gain, 2002-24, beside
  the gap and never added to it; §9 and §16 only. Central £11.014bn (elasticity 0.16), range £5.183bn (0.34) to
  £29.370bn (0.06); gross before netting producers' gain £22.529bn. Great Britain basis: DESNZ sub-national gas
  Table 7.2 (2015-24). For 2012-14 the 2015 GB share (0.98802) is used, the engine's existing nearest-year rule for
  the GB share, recorded in `meta.fallbacks` as `gb_gas_share_nearest_year`; £2.004bn of the central estimate (2025
  prices) sits in those three years, and a share error of 0.001 would move it by about £2m.
- **Register keys read from the run (decision 0117).** 18 keys: closure counts (51 register stations, 6 kept, 1 kept
  after passing the margin test), kept coal 2024, margin on the gross peak 2024, interconnector contracted MW
  (2019, 2024) and calls (0 on this build, by construction, 0063), nuclear CM contracted MW 2024, grid renewal
  allowance 2002-24 (£4.043bn), the balancing low end and the cost of the balancing exception, and three
  release-step effects on the gap, 2002-24: B4 (NBP before October 2009, as the v4-s35 to s36 difference less F1)
  +£0.987bn; F1 −£0.743bn; nuclear CM column against nuclear at peak −£0.108bn. B4 and F1 equal the ticket 09 and 10
  bands (+£1,024.4m and −£771.5m in 2025 prices) to within £0.3m.

### Not in this release (0117: listed here, not blocked on)

- Keys that need a method Richard has not chosen: `sens_drax_converts_2002_24_gbp_bn` (0108 item 1.13 (b): argued in
  words), `sens_cost_high_2002_24_gbp_bn` (item 1.14: not built), `wh_peak_nz_price_gbp_mwh` and
  `wh_median_nz_price_gbp_mwh`, `headline_lec_uncapped_2002_24_gbp_bn`.
- `cca_upper_bound_gbp_bn`: produced outside the engine (ccl-calc), not ported.
- Nuclear CM column: left at variant D (0089, Richard 17 Oct). 0110 item 1.1 records option (a); the clash waits on
  Richard. Option (a) would move the 2002-24 headline by about −£0.13bn.
- Ticket 33's spec-text sections and ticket 34's ten B6 mutation checks are not built; neither moves a figure.
- Not in the engine: retiring `DQ_B = 264.7` in the paper's `numbers/sensitivity_b.py` (reports repo).

### Release checks

- Ticket 35 R-A4: `margins.py` rerun on the release code; Rugeley 2013-15 margins before carbon +£56m, +£14m, +£3m and
  Longannet 2015 −£1m (cash): no sign change; `work/s24-closure-test/margins.json` byte-identical.
- No staged source is PLACEHOLDER or PENDING (`pending.release_stops()` empty).
- Suite record: in the `releases.yaml` row (`tests`), with the disclosed failure (0111) by name.
