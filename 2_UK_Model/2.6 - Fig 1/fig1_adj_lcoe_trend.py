# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Figure 1 (Results): Method 1 curtailment-adjusted LCOE by build year, GB, real 2026 USD/MWh (same currency as Fig. 7 and the Section 2.6 text).

Left panel : mean adj LCOE per technology (solid), min-max band across the 360 M1 scenarios per technology-year
             (5 SSP x 2 policy x 3 WACC x 4 FES pathways x 3 grid paths), mean unadjusted LCOE (dashed).
Right panel: curtailment penalty (adj LCOE - LCOE) per technology and build year: min-max bar, mean dot.
Input : ../3_M1/M1_adj_LCOE_margin_results.csv     Output: fig1_adj_lcoe_trend.png (300 dpi); the plotted numbers are printed
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv"
TECHS = ["Solar PV", "Onshore wind", "Offshore wind"]
COL = {"Solar PV": "#f2a600", "Onshore wind": "#00b894", "Offshore wind": "#257de0"}   # fixed per technology
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

d = pd.read_csv(SRC)
# GBP/USD taken from the M1 results themselves, so the figure always matches M1 (no hard-coded rate)
_fx = d["adj_LCOE_GBP_MWh"] / d["adj_LCOE_USD_MWh"]
assert (_fx.max() - _fx.min()) < 1e-9, "M1 results use more than one GBP/USD rate"
GBP_PER_USD = float(_fx.iloc[0])
# Plot in USD so Figs 5-7 and the text all use one currency
d["LCOE_GBP"] = d["LCOE_USD_MWh"]              # column names kept; values are USD
d["adj_LCOE_GBP_MWh"] = d["adj_LCOE_USD_MWh"]
d["pen"] = d["adj_LCOE_GBP_MWh"] - d["LCOE_GBP"]
g = d.groupby(["Technology", "Build year"])
t = pd.DataFrame({"LCOE_mean": g["LCOE_GBP"].mean(), "adj_mean": g["adj_LCOE_GBP_MWh"].mean(),
                  "adj_min": g["adj_LCOE_GBP_MWh"].min(), "adj_max": g["adj_LCOE_GBP_MWh"].max(),
                  "penalty_mean": g["pen"].mean(), "penalty_min": g["pen"].min(), "penalty_max": g["pen"].max(),
                  "uplift_min_pct": g["adj_uplift"].min() * 100, "uplift_max_pct": g["adj_uplift"].max() * 100, "uplift_pct": g["adj_uplift"].mean() * 100,
                  "c_eff_mean_pct": g["c_eff"].mean() * 100}).reset_index()

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.35, 1]})
years = sorted(d["Build year"].unique())

for tech in TECHS:
    s = t[t["Technology"] == tech]
    a1.fill_between(s["Build year"], s["adj_min"], s["adj_max"], color=COL[tech], alpha=0.15, lw=0)
    a1.plot(s["Build year"], s["LCOE_mean"], color=COL[tech], lw=1.5, ls="--")
    a1.plot(s["Build year"], s["adj_mean"], color=COL[tech], lw=2.2, marker="o", ms=6, mec="white", mew=1.5, label=tech)
a1.plot([], [], color=INK2, lw=1.5, ls="--", label="Unadjusted LCOE (mean)")
a1.fill_between([], [], [], color=INK2, alpha=0.15, label="Range across scenarios (min–max)")
a1.set_xticks(years)
a1.set_xlim(years[0] - 1.5, years[-1] + 1.5)
a1.set_ylim(0, None)
a1.set_ylabel("Adjusted LCOE, USD/MWh (real 2026)")
a1.set_xlabel("Build year")
a1.set_title("(a)", loc="left", color=INK, fontweight="bold")
a1.grid(axis="y", color=GRID, lw=0.8)
a1.legend(frameon=False, fontsize=9, loc="lower left")

w = 0.26
x = np.arange(len(years))
for i, tech in enumerate(TECHS):
    s_ = t[t["Technology"] == tech]
    xi = x + (i - 1) * w
    a2.vlines(xi, s_["penalty_min"], s_["penalty_max"], color=COL[tech], lw=7, alpha=0.45)          # min-max
    a2.plot(xi, s_["penalty_mean"], "o", color=COL[tech], ms=7, mec="white", mew=1.5, label=tech, zorder=3)
a2.vlines([], [], [], color=INK2, lw=7, alpha=0.45, label="Range across scenarios (min–max)")
a2.set_ylim(0, t["penalty_max"].max() * 1.25)
a2.set_xticks(x, [str(y) for y in years])
a2.set_ylabel("Curtailment penalty, USD/MWh (real 2026)")
a2.set_xlabel("Build year")
a2.set_title("(b)", loc="left", color=INK, fontweight="bold")
a2.grid(axis="y", color=GRID, lw=0.8)
a2.set_axisbelow(True)
a2.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=2)

fig.tight_layout()
fig.savefig(HERE / "fig1_adj_lcoe_trend.png", dpi=300)
print("saved", HERE / "fig1_adj_lcoe_trend.png")
print(t.round(2).to_string(index=False))
