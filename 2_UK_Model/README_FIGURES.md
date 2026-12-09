# Figures: how the code works and what it produces

The figures for the UK model live in four folders inside `2_UK_Model/`. Each folder holds only Python scripts and the
PNG figures they make.

| Folder | Thesis place |
|---|---|
| `2.6 - Fig 1/` | Results, Figure 1 |
| `2.6 - Fig 2/` | Results, Figure 2 |
| `2.6 - Fig 3/` | Results, Figure 3 |
| `App 5.2/` | Appendix 5.2 (post-2050 sensitivity) |

## How every figure script works

All the scripts follow the same four steps:

1. **Read** a saved results file from the model (they never run or change the model).
2. **Summarise** it with pandas: group by technology and build year, then take the mean, min and max across scenarios.
3. **Plot** with matplotlib and save the PNG (300 dpi) in the script's own folder.
4. **Print** the numbers behind the figure in the terminal, so values quoted in the thesis can be checked.

Each script finds its input from its own location, so it can be run from any folder:

```
python "2_UK_Model/2.6 - Fig 1/fig1_adj_lcoe_trend.py"
```

Run the model first (M1, then the post-2050 script for Appendix 5.2) if the results have changed; then re-run the
figure scripts. Needs `pandas`, `numpy` and `matplotlib`.

Unless stated, a "range" in a figure is min-max across the 360 Method 1 scenarios for each technology and build year
(5 SSP x 2 policy x 3 WACC x 4 FES pathways x 3 grid paths). It is a spread of assumptions, not a probability.

## The scripts and their outputs

| Folder | Script | Reads | Makes | Shows |
|---|---|---|---|---|
| `2.6 - Fig 1/` | `fig1_adj_lcoe_trend.py` | `3_M1/M1_adj_LCOE_margin_results.csv` | `fig1_adj_lcoe_trend.png` | (a) Curtailment-adjusted LCOE by build year: mean line, min-max band, unadjusted LCOE dashed. (b) Curtailment penalty (adjusted minus unadjusted LCOE): min-max bar and mean dot. £/MWh, real 2026. |
| | `results_p1_p2_tables.py` | same | printed tables only | Numbers for Results paragraphs 1-2: LCOE fall 2026-2050, cost ranking check (solar < onshore < offshore), 2030 penalty by grid path, FES pathway and WACC case. |
| `2.6 - Fig 2/` | `fig2_curtailment_drivers_timing.py` | same | `fig2_curtailment_drivers_timing.png` | (a) How much each assumption (SSP, policy, WACC, grid path, FES pathway) moves the lifetime curtailment rate c_eff, in percentage points; whisker = range over build years. (b) c_eff by build year, mean and min-max band. Also prints a check and the peak build year. |
| `2.6 - Fig 3/` | `fig3_margins.py` | same | `fig3_margins.png` | (a) Lifetime margin (captured price minus LCOE) by build year, with curtailment (solid, band) and without (dashed). (b) Margin by WACC case for 2030 builds. **USD/MWh**: the GBP/USD rate is taken from the M1 results. |
| `App 5.2/` | `fig4_post2050.py` | `5_Sensitivity_Post2050/Post2050_all_scenarios_results.csv` | `fig4a_post2050_adj_lcoe.png`, `fig4b_post2050_margin.png` | One example case (Method 1, SSP2, Strong policy, CENTRAL WACC, Holistic Transition, Persistent grid). 4a: adjusted LCOE under the four post-2050 curtailment cases (flat, +5 pp, -5 pp, fade to half by 2070). 4b: lifetime margin for all eight combinations of those cases with prices flat (solid) or trending down (dashed) after 2050. The grey band marks build years whose life falls mostly after 2050. £/MWh. |
| | `table_post2050_sens.py` | same | printed LaTeX table | Over all 1,080 Method 1 cases per build year: the largest fall in margin against the base case, and the share of cases whose margin changes sign. Copy the printed table into the thesis. |

## Use of generative AI

Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
