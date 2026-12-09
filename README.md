# LCOE across SSPs, countries, technologies and financing, plus a UK curtailment and investment tool

MSc thesis code, Department of Chemical Engineering, Imperial College London. The work computes the levelised cost of electricity (LCOE) for 186 countries, five technologies, five SSPs and two policy cases, adds a UK model that adjusts LCOE for curtailment and compares it with merchant prices, and puts both into an interactive Streamlit app. The longer-term aim is an investment tool (Monte Carlo NPV/IRR) for utilities such as RWE and Orsted.

## Repository structure

```
README.md                 this file
requirements.txt          Python packages (numpy, pandas, streamlit>=1.52, plotly, openpyxl, matplotlib)
streamlit_app.py          the interactive app (four pages)
1_Base_LCOE/              global LCOE model
  1_Data_Inputs/            Data_1_image.xlsx and how it was built
  2_Model/                  Python model (run.py)
  3_Data_Outputs/           lcoe_results.csv / .xlsx, run log, worked-example check
2_UK_Model/               UK curtailment-adjusted LCOE and margin
  1_Data_Inputs/            NESO FES 2025 workbook, FES curtailment extract, ORIT GB capture prices
  2_Data_Modification/      build_uk_inputs.py -> UK_Model_Inputs.xlsx
  3_M1/                     Method 1 script and results, step-by-step audit workbook
  4_M2/                     Method 2 script and results (4 FES pathways x 3 grid paths)
  5_Sensitivity_Post2050/   post-2050 curtailment scenarios
  2.6 - Fig 1/ ... 2.6 - Fig 3/, App 5.2/   Results figures and the post-2050 appendix (adjusted LCOE, curtailment drivers, margins, post-2050 sensitivities)
docs/                     AI use log and review checklist
```

Each model folder has its own README with the details: [1_Base_LCOE/README.md](1_Base_LCOE/README.md) and [2_UK_Model/README.md](2_UK_Model/README.md).

## Quick start

```
pip install -r requirements.txt
streamlit run streamlit_app.py                            # the app, using the saved results
python 1_Base_LCOE/2_Model/run.py                         # recompute the global LCOE table (about a minute)
python 2_UK_Model/2_Data_Modification/build_uk_inputs.py  # only if the raw UK data change
python 2_UK_Model/3_M1/M1_adj_lcoe_margin.py              # UK Method 1
python 2_UK_Model/4_M2/M2_adj_lcoe_margin.py              # UK Method 2 (imports code from 3_M1)
python 2_UK_Model/5_Sensitivity_Post2050/post2050_all_scenarios.py
python "2_UK_Model/App 5.2/fig4_post2050.py"           # each figure folder has its own script; run after the models
```

Run order for the UK model: inputs builder (if needed), M1, M2, post-2050 scenarios, then the figure scripts. The UK scripts read the global model code and input book from `1_Base_LCOE/`. The scripts find the repository root themselves, so they can be run from any directory.

## What each part does

**Global LCOE (`1_Base_LCOE`).** Reads one input workbook, `Data_1_image.xlsx` (costs from IRENA, IEA WEO 2025 and NREL ATB, SSP trajectories from IMAGE 3.2 via the IPCC AR6 database, SSP-linked WACC), and computes LCOE with the IEA/NEA 2020 method for every country x technology x SSP x policy x build year. Five built-in checks must pass before any result is written.

**UK model (`2_UK_Model`).** Adjusts the UK LCOE for curtailment: adjusted LCOE = fixed cost / (1 - effective curtailment) + variable cost, where effective curtailment is the discount- and degradation-weighted average over the plant life. Method 1 combines a technical baseline with NESO FES curtailment. Method 2 fits curtailment to wind and solar shares (Ueckerdt et al.), per FES pathway and per grid path (persistent, fast relief, late relief). Margins are measured against ORIT GB baseload and capture prices. Post-2050 curtailment is tested flat, +5 pp, -5 pp and fading to half by 2070.

**Streamlit app (`streamlit_app.py`).** Four pages: Global outputs (clickable world map), Global your inputs, UK outputs, UK your inputs. The "your inputs" pages let an investor change costs, capacity factor, WACC, curtailment buckets, grid connection and balancing costs, revenue and FX, and compare scenarios. The world map needs an internet connection in the browser (country outlines are loaded from the Plotly CDN).

## Reproducibility checks

- The global model reproduces `3_Data_Outputs/lcoe_results.csv` (71,600 rows) from the input book; the app's Global "your inputs" page reproduces the stored results when nothing is changed.
- UK Methods 1 and 2 reproduce the saved results exactly; the "flat" post-2050 rows reproduce them to about 1e-14.
- The UK model's LCOE equals the global model's `lcoe_results.csv` at the milestone years (checked on every run).

## Builder scripts for the hand-made workbooks

`2_UK_Model/1_Data_Inputs/` holds the scripts that built the FES curtailment extract and the ORIT price workbook (they still contain the original working paths). The script that built `2_UK_Model/3_M1/M1_Curtailment_StepByStep.xlsx` is not in the repository. `Data_1_image.xlsx` was built by a collaborator's script that is not available; see `1_Base_LCOE/1_Data_Inputs/README_DATA_1_IMAGE.md`.

## Not in this repository

Raw source datasets (IRENA, IEA, NREL, IPCC AR6, IGU, Ember, ESMAP, FRED, CBO) are not included because of size; `1_Base_LCOE/1_Data_Inputs/README_DATA_1_IMAGE.md` lists what each tab of the input book is built from. Superseded files and the earlier scripts are kept in the author's local archive folders. AI chat transcripts are kept separately.

## Use of generative AI

Code in this repository was written with AI assistance (Claude, Anthropic) and checked and modified by the author, in line with the Imperial College / Department of Chemical Engineering policy on generative AI. Files carry an attribution header where AI-generated code is used. Methodological decisions, data choices, interpretation and conclusions are the author's. See `docs/AI_USE_LOG.md`. Transcripts are kept and available on request.

## Licence

No licence has been chosen yet; until one is added, all rights are reserved by the author.
