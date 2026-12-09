# 2_UK_Model: curtailment-adjusted LCOE and margins for Great Britain

This folder takes the levelised cost of electricity (LCOE) of **solar PV, onshore wind and offshore wind in Great Britain** from the global model in `1_Base_LCOE/` and asks: *what happens to the cost per delivered MWh, and to the margin against the price the plant actually captures, once curtailment is taken into account?*

Curtailment (output that cannot be sold because of surplus generation or network limits) means a plant produces less than it could, so its fixed costs are spread over fewer MWh. The folder does this in two ways:

- **Method 1:** curtailment = a technical (network) layer **plus** NESO's own modelled curtailment (non-network) from the Future Energy Scenarios (FES).
- **Method 2:** curtailment = the same starting point, **plus** growth in curtailment as wind and solar shares rise, taken from the Ueckerdt et al. (2017) integration-cost curve.

Both methods run for 450 LCOE cases x 4 FES pathways x 3 grid paths = **5,400 rows each**, and a separate script tests what happens to the margins under different assumptions about curtailment after 2050 (43,200 rows).

---

## 1. Quick start

Python 3 with `pandas`, `numpy`, `openpyxl` (and `matplotlib` for the figures) (see `requirements.txt` in the repository root). Run from anywhere; the scripts find the repository root (the folder holding `1_Base_LCOE/`) themselves.

```
python 2_Data_Modification/build_uk_inputs.py              # only if the FES or ORIT source data change
python 3_M1/M1_adj_lcoe_margin.py                          # Method 1
python 4_M2/M2_adj_lcoe_margin.py                          # Method 2 (imports code from 3_M1)
python 5_Sensitivity_Post2050/post2050_all_scenarios.py    # post-2050 sensitivity, both methods
python "2.6 - Fig 1/fig1_adj_lcoe_trend.py"                # figures: run any figure script after the models
```

Useful options (each script lists them in its header):

| Option | Used by | Meaning |
|---|---|---|
| `--gbp-per-usd 0.74` | M1, M2 | USD to GBP rate for real 2026. **The default is a placeholder (1/1.34); set your own.** |
| `--delayed-end 0.75` | M1, M2 | Value of the grid multiplier in 2050 for the "Delayed reinforcement" path (default 1.0). |
| `--shift 0.05` `--fade-frac 0.5` `--fade-end 2070` | post-2050 | Size of the plus/minus shift and the fade target. |

The scripts need the global model's code and input book, so `1_Base_LCOE/` must be present. Each script writes next to itself, and adds a `_2`, `_3` suffix to the output name if the existing file is open in Excel.

---

## 2. Folder layout and order of work

```
2_UK_Model/
  1_Data_Inputs/            source data and the scripts that built the two hand-made workbooks
  2_Data_Modification/      build_uk_inputs.py  ->  UK_Model_Inputs.xlsx   (the data file the models read)
  3_M1/                     Method 1: script, results, step-by-step audit workbook
  4_M2/                     Method 2: script, results, Ueckerdt coefficients
  5_Sensitivity_Post2050/   post-2050 curtailment scenarios for both methods
  2.6 - Fig 1/              Results figure 1: adjusted LCOE and curtailment penalty (Method 1)
  2.6 - Fig 2/              Results figure 2: what drives curtailment, and when (Method 1)
  2.6 - Fig 3/              Results figure 3: lifetime margins (Method 1)
  App 5.2/                  Appendix 5.2: post-2050 sensitivity figures and LaTeX table
```

The figure folders are named after the thesis sections they belong to. Each holds only its Python script(s) and the
PNG (300 dpi); see `README_FIGURES.md`. The scripts read the saved results, so they never change the model; the numbers behind each figure
(and the numbers quoted in the text) are printed in the terminal when the script runs, not saved to a file.

Data flow:

```
NESO FES 2025 workbook (raw) --+
ORIT H1 2026 prices -----------+--> build_uk_inputs.py --> UK_Model_Inputs.xlsx --+--> M1 --> M1 results
Ueckerdt coefficients (typed) -+                                                  +--> M2 --> M2 results
                                                                                  +--> post-2050 --> sensitivity results
1_Base_LCOE (LCOE code + input book) -------------------------------------------> all three (LCOE side)
```

---

## 3. The method, step by step

### Step 1. LCOE cases (from the global model)

For GBR the script rebuilds the LCOE of every case in the base model:

**3 technologies x 5 SSPs x 2 policy cases (Strong/Weak) x 3 WACC cases (LOW/CENTRAL/HIGH) x 5 build years (2026, 2030, 2035, 2040, 2050) = 450 cases.**

For each case it keeps the cost components (capital, fixed O&M, decommissioning, variable O&M), the real WACC *r*, degradation *d*, plant life *n* (25 years for these technologies) and the capacity-factor hours. A check on every run confirms the rebuilt LCOE equals `1_Base_LCOE/3_Data_Outputs/lcoe_results.csv` at the milestone years. The cost inputs are held at their build-year values over the life of the plant.

### Step 2. The curtailment rate *c* in each calendar year

*c* is the **share of potential output that is curtailed**, so delivered output = (1 - *c*) x potential. It is built per FES pathway (4), per grid path (3) and per technology, for calendar years 2024 to 2080. Operating year *t* of a plant built in year *Y* falls in calendar year *Y* + *t*.

**(a) c_FES, the NESO modelled curtailment.** From FES 2025 table ES1, for each pathway, technology and year:

> c_FES = curtailed TWh / (generated TWh + curtailed TWh)

Generation is summed over the connection types. Only the four FES pathways are used (Holistic Transition, Electric Engagement, Hydrogen Evolution, Falling Behind); the Ten Year Forecast is excluded. FES ends in 2050, so the 2050 value is held flat after that. NESO's dispatch model counts energy-balancing (surplus) curtailment only. It excludes redispatch for network constraints and uses a single weather year (2013).

**(b) c_tech, technical (network/system) curtailment.**

> c_tech(t) = baseline x grid-path multiplier m(t)

Baselines (IEA Renewables 2025, January to April 2025): onshore wind 8%, offshore wind 11%, **solar 0% (an assumption; evidence is thin)**.

Grid paths (the author's assumptions; multiplier is linear between the stated years and flat after 2050):

| Grid path | Multiplier |
|---|---|
| Persistent | 1.0 throughout |
| Faster relief | 1.0 in 2026 falling to 0.25 in 2050 |
| Delayed reinforcement | 1.0 in 2026, 1.5 in 2030, 1.25 in 2035, then a chosen end value in 2050 (default 1.0) |

### Step 3. Total curtailment, Method 1

> c_total(t) = 1 - (1 - c_tech(t)) x (1 - c_FES(t))

The two layers act one after the other: the network takes its share, then the surplus curtailment takes its share of what is left.

### Step 3 (alternative). Total curtailment, Method 2

Method 2 keeps today's curtailment as the starting point and adds the increase that comes from rising wind and solar shares, using the Ueckerdt et al. (2017, *Energy Economics* 64, 665 to 684) polynomial for Europe.

1. **Shares.** For each pathway and year, the gross wind share *x* and gross solar share *y* of system load:
   *x* = (wind generation + wind curtailment) / system demand, *y* = (solar generation + solar curtailment) / system demand. Generation and curtailment come from FES ES1; demand is FES ED1 "GBFES System Demand: Total" (annual fiscal basis, GWh converted to TWh).
2. **Curve.** The paper gives the curtailed share of surplus as a cubic in *x* and *y*:
   gamma(x, y) = a10 x + a01 y + a20 x^2 + a11 x y + a02 y^2 + a30 x^3 + a21 x^2 y + a12 x y^2 + a03 y^3,
   with coefficients 0.048, 0.017, -0.220, -0.191, -0.046, 0.336, 0.556, 0.191, 0.309 (Europe, Table 5). The paper's fit covers gross shares of 0 to 120% of load; the script reports how many pathway-years fall outside that.
3. **Starting point.** c0(k) = 1 - (1 - c_tech(k) x multiplier) x (1 - c_FES(k, 2026)), using that pathway's own 2026 FES value.
4. **Add the change in gamma since 2026**, the same for every technology:

> c(k, t) = c0(k) + [ gamma(t) - gamma(2026) ]

gamma is held flat after 2050. Nothing is averaged across pathways: each pathway has its own curve and its own 2026 start.

### Step 4. Discount-weighted average curtailment over the plant's life

> c_eff = sum over t of w_t c_t / sum over t of w_t,  with w_t = (1+r)^-t x (1-d)^(t-1),  t = 1..n

This is the exact weighting that makes the adjusted LCOE equal to the LCOE recalculated with output (1 - c_t) x E in each operating year.

### Step 5. Adjusted LCOE

> adj LCOE = fixed-cost part / (1 - c_eff) + variable part

Capital, fixed O&M and decommissioning are spread over the output that survives curtailment. Variable O&M is per MWh produced, so it doesn't change. For wind and solar this equals LCOE / (1 - c_eff). The USD result is converted to GBP with the FX input.

### Step 6. Prices and margins

Prices come from the **ORIT Half-Year Results to 30 June 2026** (22 September 2026), Figure 11, GB rows, in **real 2026 GBP/MWh**. They are period averages, not year-by-year forecasts, and are real values, not present values.

| | 2026-29 | 2030-34 | 2035-39 | 2040-44 | 2045-50 |
|---|---|---|---|---|---|
| Baseload (GBP/MWh) | 79 | 73 | 75 | 71 | 68 |
| Capture discount, solar | 24% | 28% | 27% | 29% | 32% |
| Capture discount, onshore wind | 14% | 19% | 22% | 24% | 25% |
| Capture discount, offshore wind | 12% | 19% | 21% | 24% | 24% |

> captured price = baseload x (1 - capture discount); the value factor VF = 1 - capture discount

Margins are captured price minus adjusted LCOE, in real 2026 GBP/MWh, on several bases:

| Column | Price used |
|---|---|
| `Margin_GBP_MWh` | Price of the build-year ORIT period, held for the whole life. |
| `Margin_lifetime_GBP_MWh` | Levelised price: sum(w_t (1-c_t) P_t) / sum(w_t (1-c_t)), flat after 2050. |
| `Margin_lifetime_trend_GBP_MWh` | As above, but after 2050 prices continue on the straight-line trend of the five period averages (about -0.5 GBP/MWh per year for baseload), floored at zero. A pessimistic sensitivity. |
| `Margin_naive_GBP_MWh` | Reference only: baseload minus the unadjusted LCOE. |

The period steps in the price series explain part of the dip in margins for 2030 builds.

### Step 7. Post-2050 sensitivity

FES stops in 2050, so *c* after 2050 is an assumption. The sensitivity script re-runs both methods with four versions of c after 2050: **flat** (the base case), **plus** (+5 percentage points), **minus** (-5 percentage points), and **fade** (falls in a straight line to half of its 2050 value by 2070, then stays). The size of the shift and the fade target are illustrative choices to test sensitivity, not forecasts. The "flat" rows must reproduce the saved M1 and M2 results, and the script asserts that.

The weight of the post-2050 years depends on the build year: about 2.5% of the discounted weight for 2026 builds, 13% for 2030, 30% for 2035, 49% for 2040 and 100% for 2050 builds.

---

## 4. File-by-file

### `1_Data_Inputs/`

| File | What it is |
|---|---|
| `FES2025_Data_Workbook_V006.xlsx` | NESO's raw FES 2025 data workbook. The model uses sheet ES1 (generation and curtailment by technology, pathway and year) and ED1 (system demand). |
| `FES2025_Curtailment_Rates_by_Technology.xlsx` | Own extract of the FES curtailment rows for wind and solar (`Raw_Data`), with live Excel formulas that derive the rates (`Calculated`) and observed curtailment figures (`Observed_Data`). The rates are the author's derivation, not published by NESO. `build_uk_inputs.py` uses it only as a check. |
| `ORIT_GB_Capture_Prices_H1_2026.xlsx` | The ORIT table above, transcribed by hand, with a calculated sheet. Checked against Figure 11 (page 38) of the ORIT Interim Report on 2026-11-29: all values match. |
| `build_fes_curtailment_extract.py` | The script that built the FES extract workbook. Kept as the record of how it was made. It still contains the original working paths, which must be edited before it can run elsewhere. |
| `build_orit_workbook.py` | The script that built the ORIT workbook. Same note on paths. |

### `2_Data_Modification/`

| File | What it is |
|---|---|
| `build_uk_inputs.py` | Copies the rows the models need into one workbook. No calculations. It checks that the curtailment rows equal the rows in the FES extract (same ES1 row numbers) and that the prices equal the ORIT workbook, and stops if they do not. |
| `UK_Model_Inputs.xlsx` | Sheets: `README`, `FES_ES1` (203 rows, GB electricity supply, 2024-2050, TWh), `FES_ED1_Demand` (total system demand per pathway, GWh), `ORIT_Prices`, `Ueckerdt_Gamma_EU` (9 coefficients). Read by M1, M2 and the post-2050 script. |

### `3_M1/`

| File | What it is |
|---|---|
| `M1_adj_lcoe_margin.py` | Method 1. Contains the code shared by the other scripts: LCOE rebuild, c_FES, grid paths, price series, c_eff, adjusted LCOE, margins. 5,400 rows. |
| `M1_adj_LCOE_margin_results.csv` / `.xlsx` | Results. The workbook adds a summary, an assumptions sheet, the annual c paths and the audit results. Margin and GBP columns are live formulas tied to the FX input. |
| `M1_Curtailment_StepByStep.xlsx` | Method 1 curtailment steps laid out in Excel with live formulas, for checking by hand. M1 cross-checks its c_eff against it. Its builder script is not in the repository. |

### `4_M2/`

| File | What it is |
|---|---|
| `M2_adj_lcoe_margin.py` | Method 2 (see Step 3 alternative). Imports the shared code from M1, so the two methods differ only in how c(t) is built. 5,400 rows. |
| `M2_adj_LCOE_margin_results.csv` / `.xlsx` | Results, with pathway tables, c paths and the audit. An optional comparison sheet against an earlier midpoint version appears only if that archived file exists locally. |
| `ueckerdt_gamma_coefficients.csv` | The nine coefficients as a table, for reference. The scripts read the same values from `UK_Model_Inputs.xlsx`. |

### `5_Sensitivity_Post2050/`

| File | What it is |
|---|---|
| `post2050_all_scenarios.py` | Runs the four post-2050 versions for both methods (450 cases x 12 pathway/grid-path combinations x 2 methods x 4 scenarios = 43,200 rows). |
| `Post2050_all_scenarios_results.csv` | The results. The Streamlit app reads this file. |

### Figure folders (`2.6 - Fig 1/`, `2.6 - Fig 2/`, `2.6 - Fig 3/`, `App 5.2/`)

See [README_FIGURES.md](README_FIGURES.md): how the figure scripts work, what each one reads, and what it produces.

---

## 5. Result columns

| Column | Meaning |
|---|---|
| `FES pathway`, `Grid path`, `WACC case`, `Technology`, `SSP`, `Policy`, `Build year` | The case. |
| `c_eff` | Discount-weighted curtailment over the plant's life. |
| `LCOE_USD_MWh`, `adj_LCOE_USD_MWh` | LCOE before and after the curtailment adjustment (USD/MWh). |
| `adj_LCOE_GBP_MWh` | Adjusted LCOE in GBP/MWh at the FX input. |
| `Wholesale_GBP_MWh`, `VF`, `Captured_price_GBP_MWh` | Baseload price, value factor and captured price for the build-year period. |
| `Margin_*` | The margin bases in Step 6. `Margin_pct_of_captured` is the margin as a share of the captured price. |

---

## 6. Checks built into the scripts

- Rebuilt LCOE equals the global model's `lcoe_results.csv` at the milestone years.
- With *c* = 0 the adjusted LCOE reproduces the unadjusted LCOE.
- With constant *c*, c_eff equals that constant, and c_eff stays within bounds.
- The adjusted LCOE equals an independent recalculation of LCOE with output (1 - c_t) x E in each year.
- Margins recompute exactly from their components.
- M1 compares its c_eff with the step-by-step workbook; the "flat" post-2050 rows reproduce the saved M1 and M2 results (to about 1e-14).

---

## 7. Assumptions and limits

- **Merchant revenue only.** No CfD or subsidy, no tax or financing structure, and no grid or balancing costs. Margins are before those.
- **Average, not marginal, curtailment.** The rates are system averages; new capacity usually faces higher marginal curtailment.
- **Solar technical baseline is 0%.** This is an assumption; evidence for GB solar network curtailment is thin.
- **FES allocation across technologies.** In FES, surplus curtailment falls mostly on solar and onshore wind and hardly on offshore wind. Method 2 adds the same increment to every technology, so solar rises less after 2030 in Method 2 than in Method 1.
- **Ueckerdt curve is an extrapolation.** The fit comes from closed-region models, and GB is a net exporter in the 2030s. The shares are gross wind and solar generation divided by system load.
- **Grid paths and the post-2050 shifts are the author's assumptions**, not published scenarios.
- **Prices are period averages from one portfolio's advisers.** The capture discounts are ORIT's valuation assumptions for its own assets, and they may already embed curtailment (a possible double count).
- **FX.** The GBP/USD rate is an input with a placeholder default.
- **Cost inputs are held at their build-year values** over the plant's life.

---

## 8. Sources

- NESO, *Future Energy Scenarios 2025*, Data Workbook V006 (sheets ES1, ED1).
- IEA, *Renewables 2025* (technical curtailment baselines, January to April 2025).
- Octopus Renewables Infrastructure Trust, *Interim Report, half-year to 30 June 2026* (22 September 2026), Figure 11, page 38.
- Ueckerdt, F., Hirth, L., Luderer, G., Edenhofer, O. (2017), *Energy Economics* 64, 665-684 (as cited in the scripts).
- Global model: `1_Base_LCOE/` (its README lists the sources of the input book).

---

## 9. What is and is not in this repository

Included: the FES workbook, the two extract workbooks and their build scripts, the input builder, the M1, M2 and sensitivity scripts, the figure scripts and figures, and all results. Not included: the raw datasets behind the global input book (kept locally, they are large), the script that built `M1_Curtailment_StepByStep.xlsx`, the AI chat transcripts, and superseded versions of files.

---

## 10. Use of generative AI

Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh. Methodological decisions, data choices, interpretation and conclusions are Karthik's and Tejesh's. 
