# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Figure 3 (Results): Method 1 lifetime margin, GB, real 2026 USD/MWh.

Margin = levelised lifetime captured price (ORIT H1 2026, GBP, converted to USD) - LCOE.
(a) Mean margin by build year with curtailment (adj LCOE, solid, min-max band across 360 scenarios) and without
    curtailment (unadjusted LCOE, dashed mean).
(b) Margin with curtailment by WACC case for BUILD_YEAR builds: dot = mean, bar = min-max across other dimensions.
The GBP->USD rate is taken from the M1 results (adj_LCOE_GBP / adj_LCOE_USD), so this script follows whatever rate
M1 was run with. Re-run M1 after setting the sourced 2026 average rate, then re-run this script.
Input : ../3_M1/M1_adj_LCOE_margin_results.csv    Output: fig3_margins.png (300 dpi); the numbers behind it are printed
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

BUILD_YEAR = 2030
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv"
TECHS = ["Solar PV", "Onshore wind", "Offshore wind"]
COL = {"Solar PV": "#f2a600", "Onshore wind": "#00b894", "Offshore wind": "#257de0"}   # same as Figures 1-2
WACC_ORDER = ["LOW", "CENTRAL", "HIGH"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

d = pd.read_csv(SRC)
fx = d["adj_LCOE_GBP_MWh"] / d["adj_LCOE_USD_MWh"]
assert fx.max() - fx.min() < 1e-9, "M1 results use more than one GBP/USD rate"
GBP_PER_USD = float(fx.iloc[0])
d["price_USD"] = d["Captured_price_lifetime_GBP_MWh"] / GBP_PER_USD
d["margin"] = d["price_USD"] - d["adj_LCOE_USD_MWh"]                  # with curtailment
d["margin_noc"] = d["price_USD"] - d["LCOE_USD_MWh"]                  # without curtailment (same prices)
assert (abs(d["margin"] - d["Margin_lifetime_GBP_MWh"] / GBP_PER_USD) < 1e-9).all(), "margin does not match M1"

g = d.groupby(["Technology", "Build year"])
ta = pd.DataFrame({"margin_mean": g["margin"].mean(), "margin_min": g["margin"].min(), "margin_max": g["margin"].max(),
                   "margin_noc_mean": g["margin_noc"].mean(),
                   "share_negative_pct": g["margin"].apply(lambda s: (s < 0).mean() * 100),
                   "share_negative_noc_pct": g["margin_noc"].apply(lambda s: (s < 0).mean() * 100),
                   "price_mean": g["price_USD"].mean()}).reset_index()
tb = (d[d["Build year"] == BUILD_YEAR].groupby(["WACC case", "Technology"])["margin"]
      .agg(["mean", "min", "max"]).reset_index())

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (a1, a2) = plt.subplots(1, 2, figsize=(12, 5), gridspec_kw={"width_ratios": [1.35, 1]})
years = sorted(d["Build year"].unique())

for tech in TECHS:
    s = ta[ta["Technology"] == tech]
    a1.fill_between(s["Build year"], s["margin_min"], s["margin_max"], color=COL[tech], alpha=0.15, lw=0)
    a1.plot(s["Build year"], s["margin_noc_mean"], color=COL[tech], lw=1.5, ls="--")
    a1.plot(s["Build year"], s["margin_mean"], color=COL[tech], lw=2.2, marker="o", ms=6, mec="white", mew=1.5,
            label=tech)
a1.axhline(0, color=INK2, lw=1)
a1.plot([], [], color=INK2, lw=1.5, ls="--", label="Without curtailment (mean)")
a1.fill_between([], [], [], color=INK2, alpha=0.15, label="Range across scenarios (min–max)")
a1.set_xticks(years)
a1.set_xlim(years[0] - 1.5, years[-1] + 1.5)
a1.set_xlabel("Build year")
a1.set_ylabel("Lifetime margin, USD/MWh (real 2026)")
a1.set_title("(a)", loc="left", color=INK, fontweight="bold")
a1.grid(axis="y", color=GRID, lw=0.8)
ymin, ymax = a1.get_ylim()
a1.set_ylim(ymin, ymax + (ymax - ymin) * 0.28)   # headroom so the legend sits above the data
a1.legend(frameon=False, fontsize=8.5, loc="upper left", ncol=2)

w = 0.26
x = np.arange(len(WACC_ORDER))
for i, tech in enumerate(TECHS):
    s = tb[tb["Technology"] == tech].set_index("WACC case").loc[WACC_ORDER]
    xi = x + (i - 1) * w
    a2.vlines(xi, s["min"], s["max"], color=COL[tech], lw=7, alpha=0.45)
    a2.plot(xi, s["mean"], "o", color=COL[tech], ms=7, mec="white", mew=1.5, label=tech, zorder=3)
a2.axhline(0, color=INK2, lw=1)
a2.vlines([], [], [], color=INK2, lw=7, alpha=0.45, label="Range across scenarios (min–max)")
a2.set_xticks(x, WACC_ORDER)
a2.set_xlabel(f"WACC case ({BUILD_YEAR} builds)")
a2.set_ylabel("Lifetime margin, USD/MWh (real 2026)")
a2.set_title("(b)", loc="left", color=INK, fontweight="bold")
a2.grid(axis="y", color=GRID, lw=0.8)
a2.set_axisbelow(True)
lo, hi = tb["min"].min(), tb["max"].max()
a2.set_ylim(lo - 3, hi + (hi - lo) * 0.3)
a2.legend(frameon=False, fontsize=8.5, loc="upper right", ncol=2)

fig.tight_layout()
fig.savefig(HERE / "fig3_margins.png", dpi=300)
print("saved", HERE / "fig3_margins.png", "| GBP per USD =", round(GBP_PER_USD, 4))
print(ta.round(1).to_string()); print(tb.round(1).to_string())
