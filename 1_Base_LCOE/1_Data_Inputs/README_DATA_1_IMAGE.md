# Data_1_image: how it is built, and how it was checked

Tejesh, [Data_1_image.xlsx](Data_1_image.xlsx) is the new data book, built on 2 November 2026 by `data/build_data1_image.py`. Data_1.xlsx and Data_1_simple.xlsx are untouched.

## 1. The rule: no calculated number is typed in

- **Raw numbers** are copied, unchanged, into tabs whose names start with `SRC_`. Each tab says on row 3 where its numbers come from.
- **Every calculated cell is a live Excel formula** that points at those tabs. Click any cell in OVERNIGHT_COST and you can follow it back.
- **Helper columns** sit to the right of the 2100 column and show each piece: base, base year, dollar year, deflator, factor row, factor base value.

| Source tab | What it holds | From |
|---|---|---|
| SRC_IRENA | Country values: solar, onshore, offshore and hydro build cost; onshore and offshore O&M (79 values, country rows only). No capacity factors (your decision, 2 Nov 21:33) | IRENA Renewable Power Generation Costs in 2025, data file |
| SRC_WEO | 9 regions × 5 technologies: capital cost, O&M, capacity factor, efficiency for 2024, 2035, 2050 | IEA WEO 2025 power generation technology costs |
| SRC_IMAGE | IMAGE 3.2 SSP1–5 baselines, 5 regions: capital cost, fixed O&M, gas price, 2005–2100 | IPCC AR6 Scenarios Database v1.1 |
| SRC_ATB_GAS | Gas CCGT overnight cost, Advanced/Moderate/Conservative, 2024–2060 | NREL ATB 2025 (default H-frame row) |
| SRC_IGU | 2025 wholesale gas price per country (own price or IGU regional average) | IGU Wholesale Gas Price Survey 2026 |
| SRC_GDPDEF | 2026 quarterly deflator | BEA via FRED (GDPDEF) |
| SRC_RULES | Cited constants: gas case per SSP, post-2060 rates, CCGT CF 0.85, LHV/HHV 0.9 | MESSAGEix, GCAM, IEA/NEA 2020, IEA WEO notes |

## 2. The formulas

**Build cost and fixed O&M**

```
Value(country, tech, SSP, year) = Base × IMAGE(SSP, region, year) ÷ IMAGE(SSP, region, base year) × deflator
```

- **Base:** India's (or any country's) own IRENA value if IRENA has that country, otherwise the WEO value for its region. It is the same in every SSP.
- **IMAGE:** IMAGE 3.2's own run for that SSP, for the country's world region. Values between IMAGE's 5-year points are read off a straight line. Only the ratio is used, so IMAGE's 2010 dollars cancel out.
- **Deflator:** USD_DEFLATOR 2026 ÷ USD_DEFLATOR in the base's dollar year (SETTINGS: WEO 2024, IRENA 2025).
- **Gas build cost:** IMAGE has none, so it uses ATB's ratio, value(year) ÷ value(2024), with the case per SSP from MESSAGE: SSP1 and SSP5 Advanced, SSP2 and SSP4 Moderate, SSP3 Conservative. After 2060 it follows GCAM's rate for that case.

**Capacity factor:** WEO's 2024, 2035 and 2050 values for the country's WEO region, joined by straight lines, flat after 2050, for every country and technology. IRENA is used only for build cost and fixed O&M (your decision, 2 Nov 21:33). It is the same in every SSP (GCAM). Gas plants use 0.85 (IEA/NEA 2020).

**Straight lines between points** (IMAGE's 5-year steps, WEO's 2024/2035/2050): linear interpolation, the same as Hatton et al.'s code does for SSP GDP (`wacc_calculator.py`, `calculate_country_risk`, commit dbb16b8).

**Gas plant efficiency:** WEO line (gross, LHV).

**Gas price:** IGU 2025 × deflator × IMAGE gas price(year) ÷ IMAGE gas price(2026).

**Emission factor:** 56,100 kg/TJ ÷ 1000 × 0.0036 (formula). **USD_DEFLATOR 2026:** the average of the 2026 quarters (formula).

**EXAMPLE_LCOE tab:** a live LCOE for one country (yellow cell, default India), one year (default 2050) and one policy (default Strong), for solar and gas in all five SSPs. The same chapter is in the textbook, chapter 18.

## 3. Settings you can change (SETTINGS tab)

| Setting | Now | What it does |
|---|---|---|
| WEO cost dollar year | 2024 | The WEO Notes sheet uses "2024 annual average" exchange rates. Used to deflate every WEO-based cost |
| IRENA cost dollar year | 2025 | IRENA tables say "2025 USD" |
| IGU gas price dollar year | 2025 | |
| Build cost base | IRENA where available | Set it to `WEO for all` for the check run (WEO in every country) |

## 4. How it was checked

1. LibreOffice recalculated every formula. A separate Python program then rebuilt every number straight from the raw files, not from the SRC tabs: **88,618 cells, 0 differences** (largest 5 × 10⁻¹⁵), **0 error cells**.
2. No blanks except offshore wind in landlocked countries. No duplicate rows. Every value is in a sensible range.
3. EXAMPLE_LCOE was compared with a year-by-year LCOE sum (the calc.py method) for 2026 and 2050: identical.
4. Gas prices in 2026 equal Data_1_simple's (already audited) exactly.
5. GNESTE cross-check: [GNESTE_CROSSCHECK_2026-11-02.md](sourcing/GNESTE_CROSSCHECK_2026-11-02.md).
6. GDP check, IMAGE vs Hatton's OECD 2025: [GDP_VINTAGE_CHECK_2026-11-02.md](sourcing/GDP_VINTAGE_CHECK_2026-11-02.md).
7. India solar LCOE vs IRENA's 35 USD/MWh (2025) and WEO's own 2050 cost: [INDIA_PV_LCOE_SANITY_2026-11-02.md](sourcing/INDIA_PV_LCOE_SANITY_2026-11-02.md). No unit error; gap is CF, WACC and O&M.

## 5. Things found while checking

| Finding | Evidence | What was done |
|---|---|---|
| WEO costs are 2024 dollars, not 2025 | WEO Notes sheet: "2024 annual average" exchange rates; "years refer to time of plant order" | Fixed: SETTINGS cell, WEO values deflated from 2024 (+5.4 % instead of +2.7 %) |
| IRENA build cost includes **financing costs** and **grid connection** | IRENA Fig 3.3: India solar 8.1 % financing; grid connection 6–12 % | **Your decision** (card in the thread). IEA/NEA 2020 overnight cost excludes both, and WEO excludes interest during construction |
| IMAGE has no 2020 value for offshore wind in Latin America | SRC_IMAGE | For those rows, the factor base is IMAGE's first year, 2025 (my rule, 1 of 4 below) |

## 6. Open items

- **Solar CF, AC or DC:** WEO India PV CF 0.20 vs 0.174 implied by IRENA's LCOE. Neither file states the basis (see check 7).
- **IRENA definitions for wind and hydro:** the full IRENA report is needed (only the executive summary is in the project).
- **Hydro cost rising in IMAGE:** needs IMAGE's documentation as the citation.
- **Gross vs net gas efficiency (D7):** WEO gives gross, and the LCOE needs net. Still parked.
- **Whether WEO cost includes contingency and grid connection:** not stated in the file. SETTINGS still says contingency is inside OC, as before.
- **IGU prices read off a chart:** the column "How" in SRC_IGU marks them.
- **Inflation:** 2.0 % is the Fed's goal. CBO's printed 2026–2056 average is 2.011 %, which you chose to keep at 2.0.

## 7. My own rules (no citation)

1. If IMAGE has no 2020 value, the factor base is its 2025 value (Latin America offshore only).
2. (Removed 2 Nov: capacity factor is now WEO for every country, so no IRENA-to-WEO join is needed.)
3. MESSAGE's "high / medium / low" gas cost reduction is read as ATB Advanced / Moderate / Conservative.
4. Unchanged from before: the landlocked list, the IGU region for countries without their own price, and offshore wind = Commercial maturity.

## 8. Rebuilding it

1. `python3 -I data/build_data1_image.py` writes the formulas (no stored values yet).
2. `soffice --headless --calc --convert-to xlsx --outdir OUT data/Data_1_image.xlsx` makes LibreOffice calculate and store every value, so Python can read them. The file in the project is this recalculated copy. Excel also recalculates on opening.
3. Run the checks in `data/sourcing/checks/`:
   - `verify_data1_image.py <file> ["IRENA where available" | "WEO for all"]`: every formula cell vs the raw files.
   - `checks_data1_image.py <file>`: blanks, duplicates, ranges.
   - `verify_example_lcoe.py <file> <year>`: EXAMPLE_LCOE vs a year-by-year LCOE sum.
