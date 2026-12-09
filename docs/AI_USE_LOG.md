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

## 2026-11-29: reconstructed workbook builders

| Date | Tool | Purpose | What AI produced | What I decided / changed myself | Transcript saved? |
|---|---|---|---|---|---|
| 2026-11-29 | Claude (Sonnet 5.5, claude.ai) | The scripts that built `ORIT_GB_Capture_Prices_H1_2026.xlsx`, `FES2025_Curtailment_Rates_by_Technology.xlsx` and `M1_Curtailment_StepByStep.xlsx` were not kept. Asked Claude to work backwards from the workbooks and rebuild the scripts | `build_orit_workbook.py`, `build_fes_curtailment_extract.py`, `build_m1_stepbystep.py`, `compare_workbooks.py`, `check_reconstructed.py`, `recalc.py` in `2_UK_Model/2_Data_Modification/reconstructed/`. Each rebuilt workbook compared with the original cell by cell: 0 differences | I asked for the reconstruction and decided not to rebuild by redesign: the aim was identical outputs. To do: review the scripts, fill in the reviewer line, export the transcript | ☐ |

These scripts are reconstructions: they reproduce the saved workbooks but are not the original code. `Data_1_image.xlsx` was built by a collaborator's script (Tejesh), not available.

## Method 1 (UK): who decided what (recorded 2026-11-25 03:05, from my own statement; check against the original transcripts before relying on it)

**My decisions / ideas (everything except the one item below):**
- Method 1 structure: technical curtailment layered on FES curtailment, combined as c_total = 1 - (1 - c_tech)(1 - c_FES).
- FES 2025 curtailment as the starting values (pathways, potential-basis rate, Ten Year Forecast excluded, flat after 2050).
- Technical curtailment baselines (IEA Renewables 2025 onshore 8%, offshore 11%; solar ~0%) and the three grid-path scenarios (Persistent, Faster relief, Delayed reinforcement) with their multiplier assumptions.
- Use of ORIT baseload prices and capture-price discounts for margin.
- Extending prices beyond 2050 by extrapolating a fitted trend instead of holding them flat. Claude had suggested holding flat; I rejected that and proposed a linear or any sensible fit.
- Using adjusted LCOE (fixed-cost part / (1 - c_eff)) and the margin comparison.

**Suggested by Claude (my statement: the only methodological inputs from Claude):**
- That curtailment (c) and wholesale price vary by year and so should not be taken at a single year's value: each needs a single effective value weighted over the plant life and discounted with the project WACC (c_eff = sum w_t c_t / sum w_t; levelised price weighted by delivered output). I had not thought of this myself. This is therefore third-party (AI) originated and must be attributed and cited as such in the report.

- Assessment that a linear fit suits the ORIT price periods (after I proposed extrapolating a linear or other sensible fit). I accepted it. The fit judgement is AI-originated and must be attributed; I should check the fit myself (e.g. residuals, alternative forms) before citing it.

**Claude's other role:** writing the Python code, audit checks and workbook layout, and (on 2026-11-25) a read-only recap of the steps from the files. Not used to draw conclusions.

**To do:** export the original Method 1 transcripts to `ai_transcripts/`, confirm the above against them, and add the AI header details (name, transcript file) to the script.

## Reconstructed entries (from file evidence, NOT from transcripts; fill in details and attach original chats)

These are inferred from files in the project folder. Dates come from file text. Confirm each against the original conversation.

| Approx. date | Item | Evidence | AI role (to confirm) | My decisions (to fill in) | Original output kept? |
|---|---|---|---|---|---|
| 21-23 Oct 2026 | Data.xlsx / Data_1.xlsx versions | backup/ folder file names | ? | ? | ☐ |
| 28-29 Oct 2026 | Data_1 fill (cost, O&M, CF, fuel price tabs) | Data Sets/README_DATA_1_EXPLAINED.md | AI-written README; fill method | ? | ☐ |
| 2 Nov 2026 | Data_1_image.xlsx built by `data/build_data1_image.py` | README_DATA_1_IMAGE.md | Script, formulas, checks, "my own rules" list | Logged as user decisions: IRENA for cost only, WEO capacity factors (2 Nov 21:33), keep inflation at 2.0% | ☐ script missing from folder |
| 3 Nov 2026 | `model/` LCOE Python package, run_log.md | model/*.py, outputs/run_log.md | Code | ? | ☐ |
| unknown | Sources suggested by AI | to list | ? | Which were verified: ? | ☐ |

## Sources suggested by AI (verify, then attribute)

| Source | Suggested in session (date) | Verified it exists and supports the claim? | Used in report? |
|---|---|---|---|
| | | | |

## AI-generated code files (add header to each)

Suggested header:
```
# AI attribution: initial version generated with Claude (Anthropic), <date>.
# Reviewed/modified by <name>. Used for: <purpose>. Transcript: ai_transcripts/<file>.
```
Files: app/app.py, app/engine.py, model/assemble.py, checks.py, config.py, lcoe.py, load_inputs.py, run.py, settings.py, write_outputs.py; data/build_data1_image.py and checks (not in folder).

## Draft acknowledgement notice (edit when report is written)

"Generative AI (Claude, Anthropic) was used during this project for: [code writing and debugging support for Python scripts; explaining concepts; suggesting candidate data sources, which were independently verified]. It was not used to write this report's text, to draw conclusions, or to make recommendations. [Edit to match the supervisor's guidance and what actually happened.] Original AI outputs are retained and available on request."
