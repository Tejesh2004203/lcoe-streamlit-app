# AI use log: LCOE / investment-tool thesis project

Purpose: record of generative AI use, kept so it can be produced on request and used to write the AI acknowledgement notice after the reference list.
Policy basis: project instructions (Department of Chemical Engineering AI policy, as pasted into the Claude project). Check the assessment brief for any prohibition.

**Rules I follow**
- AI helps with Python/code support and with explaining concepts. Methodological decisions, data choices, interpretation and conclusions are mine.
- Report text is written in my own words.
- AI-suggested sources are verified (they exist and say what is claimed) before being cited, and the AI suggestion is attributed.
- AI-generated code is attributed in the file header and cited in the report.
- Full conversation transcripts are saved in `ai_transcripts/` (export each session).

## Entries

| Date | Tool | Purpose | What AI produced | What I decided / changed myself | Transcript saved? |
|---|---|---|---|---|---|
| 2026-11-07 | Claude (Sonnet 5.5, Claude Code/claude.ai) | Review of Imperial AI policy against project folder | List of policy risks and recommended actions | Decided to log AI use, to ask supervisor about AI-assisted coding, and to use AI for Python help and concept explanations only | ☐ |
| 2026-11-23 | Claude (Sonnet 5.5, claude.ai) | Investor LCOE tool: Streamlit app wrapping model/lcoe.py (app/app.py, engine.py, constants.json) | Code for override engine, UI, range checks, README | Decided: scope (override inputs, SSP/policy grid), tool concept, which inputs are overridable; TO DO: review code, decide SSP-scaling default for overridden capex | ☐ |
| 2026-11-25 | Claude (Sonnet 5.5, claude.ai) | UK Method 1: curtailment-adjusted LCOE and margin (`UK MODEL/lcoe_extension_calcs-1.py`, `UK_Curtailment_Method1.xlsx`, `UK_adj_LCOE_margin_Method1.xlsx`) | Python code, audit checks, Excel workbooks; two methodological inputs (see section below) | All methodology and inputs were mine, per my own statement (see below) | ☐ |
| 2026-11-26 | Claude (Sonnet 5.5, Claude Code) | Reorganised `UK MODEL` into 1_Data_Inputs / 2_Data_Modification / 3_M1 / 4_M2 / 5_Sensitivity_Post2050 / archive; wrote `build_uk_inputs.py`; changed scripts to read `UK_Model_Inputs.xlsx` | File moves script, extraction script, path and loader edits, README; re-ran all scripts and compared with the old results (differences <= 2e-14) | My instruction: folder structure, what goes in the archive, naming. TO DO: review the code changes | ☐ |
| 2026-12-06 | Claude (Opus 5.5, claude.ai) | Repository tidy-up; added post-2050 sensitivity figures (`2_UK_Model/App 5.2/`) | Adapted `fig4_post2050.py` (from the 2026-12-05 `post2050_figs.py`), new `table_post2050_sens.py` reproducing the hand-made LaTeX table (numbers identical), README updates; figure folders cut to script + PNG only (data files and per-folder READMEs moved to the local archive, scripts print their numbers instead) | Which sensitivities and illustrative case to show; TO DO: review scripts and README text, fill the 'Reviewed/modified by' header | ☐ |


## Method 1 (UK): who decided what (recorded 2026-11-25 03:05, from my own statement; check against the original transcripts before relying on it)

**My decisions / ideas (everything except the one item below):**
- Method 1 structure: technical curtailment layered on FES curtailment, combined as c_total = 1 - (1 - c_tech)(1 - c_FES).
- FES 2025 curtailment as the starting values (pathways, potential-basis rate, Ten Year Forecast excluded, flat after 2050).
- Technical curtailment baselines (IEA Renewables 2025 onshore 8%, offshore 11%; solar ~0%) and the three grid-path scenarios (Persistent, Faster relief, Delayed reinforcement) with their multiplier assumptions.
- Use of ORIT baseload prices and capture-price discounts for margin.
- Extending prices beyond 2050 by extrapolating a fitted trend instead of holding them flat. Claude had suggested holding flat; I rejected that and proposed a linear or any sensible fit.
- Using adjusted LCOE (fixed-cost part / (1 - c_eff)) and the margin comparison.
- Claude pointed out (using grill/me skill) yhat curtailment (c) and wholesale price vary by year and so should not be taken at a single year's value: each needs a single effective value weighted over the plant life and discounted with the project WACC (c_eff = sum w_t c_t / sum w_t; levelised price weighted by delivered output).
- Assessment that a linear fit suits the ORIT price periods (after I proposed extrapolating a linear or other sensible fit).

**Claude's other role:** writing the Python code, audit checks and workbook layout, and (on 2026-11-25) a read-only recap of the steps from the files. Not used to draw conclusions.

## Reconstructed entries (from file evidence, NOT from transcripts; fill in details and attach original chats)

These are inferred from files in the project folder. Dates come from file text. Confirm each against the original conversation.

| Approx. date | Item | Evidence | AI role (to confirm) | My decisions (to fill in) | Original output kept? |
|---|---|---|---|---|---|
| 21-23 Oct 2026 | Data.xlsx / Data_1.xlsx versions | backup/ folder file names | ? | ? | ☐ |
| 28-29 Oct 2026 | Data_1 fill (cost, O&M, CF, fuel price tabs) | Data Sets/README_DATA_1_EXPLAINED.md | AI-written README; fill method | ? | ☐ |
| 2 Nov 2026 | Data_1_image.xlsx built by `data/build_data1_image.py` | README_DATA_1_IMAGE.md | Script, formulas, checks, "my own rules" list | Logged as user decisions: IRENA for cost only, WEO capacity factors (2 Nov 21:33), keep inflation at 2.0% | ☐ script missing from folder |
| 3 Nov 2026 | `model/` LCOE Python package, run_log.md | model/*.py, outputs/run_log.md | Code | ? | ☐ |
| unknown | Sources suggested by AI | to list | ? | Which were verified: ? | ☐ |




