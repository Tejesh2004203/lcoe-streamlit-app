# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Figure 2 (Results, paragraph 2): what drives the Method 1 lifetime curtailment rate (c_eff), and how it varies
with build year. GB, all 360 scenarios per technology and build year.

(a) Effect of each scenario dimension on c_eff: for each build year, the spread (max - min, percentage points) of
    mean c_eff across the cases of that dimension (averaging over all other dimensions). Bar = mean spread over the
    five build years; whisker = min-max over build years.
(b) c_eff by build year: mean (line) and min-max across scenarios (band).
Input : ../3_M1/M1_adj_LCOE_margin_results.csv
Output: fig2_curtailment_drivers_timing.png (300 dpi); the numbers behind it are printed
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv"
TECHS = ["Solar PV", "Onshore wind", "Offshore wind"]
COL = {"Solar PV": "#f2a600", "Onshore wind": "#00b894", "Offshore wind": "#257de0"}   # same as Figures 1 and 3
FACTORS = ["SSP", "Policy", "WACC case", "Grid path", "FES pathway"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

d = pd.read_csv(SRC)
d["c_pct"] = d["c_eff"] * 100

# (a) spread of mean c_eff across the cases of each factor, per technology and build year
spread = []
for f in FACTORS:
    m = d.groupby(["Technology", "Build year", f])["c_pct"].mean()
    s = m.groupby(["Technology", "Build year"]).agg(lambda x: x.max() - x.min()).rename("spread_pp").reset_index()
    s.insert(0, "Factor", f)
    spread.append(s)
spread = pd.concat(spread, ignore_index=True)
ta = spread.groupby(["Factor", "Technology"])["spread_pp"].agg(["mean", "min", "max"]).reset_index()

# check: holding grid path and FES pathway fixed, how much does c_eff still vary (SSP x policy x WACC)?
cell = d.groupby(["Technology", "Build year", "Grid path", "FES pathway"])["c_pct"].agg(lambda x: x.max() - x.min())
check = cell.groupby("Technology").max().rename("max spread within grid x FES cell (pp)").reset_index()

# (b) c_eff by build year
tb = d.groupby(["Technology", "Build year"])["c_pct"].agg(["mean", "min", "max"]).reset_index()
peak = tb.loc[tb.groupby("Technology")["mean"].idxmax(), ["Technology", "Build year", "mean"]].rename(
    columns={"Build year": "peak build year (mean)", "mean": "peak mean c_eff (%)"})


plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.15, 1]})

w = 0.26
x = np.arange(len(FACTORS))
for i, tech in enumerate(TECHS):
    s = ta[ta["Technology"] == tech].set_index("Factor").loc[FACTORS]
    xi = x + (i - 1) * w
    a1.bar(xi, s["mean"], w * 0.92, color=COL[tech], edgecolor="white", lw=1, label=tech)
    a1.errorbar(xi, s["mean"], yerr=[s["mean"] - s["min"], s["max"] - s["mean"]], fmt="none", ecolor=INK2,
                elinewidth=1, capsize=2.5)
a1.errorbar([], [], yerr=[], fmt="none", ecolor=INK2, elinewidth=1, capsize=2.5, label="Range over build years")
a1.set_xticks(x, ["SSP", "Policy", "WACC\ncase", "Grid\npath", "FES\npathway"])
a1.set_ylabel(r"Spread in mean $c_{\mathrm{eff}}$ across cases (pp)")
a1.set_title("(a)", loc="left", color=INK, fontweight="bold")
a1.grid(axis="y", color=GRID, lw=0.8)
a1.set_axisbelow(True)
a1.legend(frameon=False, fontsize=8.5, loc="upper left")

years = sorted(d["Build year"].unique())
for tech in TECHS:
    s = tb[tb["Technology"] == tech]
    a2.fill_between(s["Build year"], s["min"], s["max"], color=COL[tech], alpha=0.15, lw=0)
    a2.plot(s["Build year"], s["mean"], color=COL[tech], lw=2.2, marker="o", ms=6, mec="white", mew=1.5, label=tech)
a2.fill_between([], [], [], color=INK2, alpha=0.15, label="Range across scenarios (min–max)")
a2.set_xticks(years)
a2.set_xlim(years[0] - 1.5, years[-1] + 1.5)
a2.set_ylim(0, tb["max"].max() * 1.25)
a2.set_xlabel("Build year")
a2.set_ylabel(r"Lifetime curtailment rate, $c_{\mathrm{eff}}$ (%)")
a2.set_title("(b)", loc="left", color=INK, fontweight="bold")
a2.grid(axis="y", color=GRID, lw=0.8)
a2.legend(frameon=False, fontsize=8.5, loc="upper center", ncol=2)

fig.tight_layout()
fig.savefig(HERE / "fig2_curtailment_drivers_timing.png", dpi=300)
print("saved", HERE / "fig2_curtailment_drivers_timing.png")
for title, tab in [("a_spread_by_factor", ta), ("a_check_within_cell", check), ("b_c_eff_by_build_year", tb), ("b_peak", peak)]:
    print(f"\n=== {title}"); print(tab.round(2).to_string(index=False))
