# Code generated with the help of Claude (Anthropic; Opus model). Output to be reviewed by Karthik and Tejesh.
"""Combined UK figure (replaces the three Section 2.6 figures): GB, Method 1, real 2026 USD/MWh.

(a) Curtailment raises cost but not the ranking: mean curtailment-adjusted LCOE by build year (solid), min-max band
    across the 360 scenarios per technology and build year, mean unadjusted LCOE (dashed).
(b) Lifetime curtailment rate (c_eff) by build year: mean (line) and min-max across the 360 scenarios (band).
(c) What moves the margin, for BUILD_YEAR builds: for each assumption, the range of mean lifetime margin across its
    cases (averaging over all other assumptions); dot = mean margin over all scenarios. "Curtailment" compares the
    margin with and without curtailment (same prices). Rows are sorted by the average swing over the three technologies.

Margin = levelised lifetime captured price (ORIT H1 2026, GBP, converted to USD at the M1 rate) - adjusted LCOE.
Input : ../3_M1/M1_adj_LCOE_margin_results.csv
Output: fig5_uk_combined.png (300 dpi); the numbers behind every panel are printed
"""
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

BUILD_YEAR = 2030
HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv"
TECHS = ["Solar PV", "Onshore wind", "Offshore wind"]
COL = {"Solar PV": "#f2a600", "Onshore wind": "#00b894", "Offshore wind": "#257de0"}   # same as the other figures
M_LABELS = {"WACC case": "Cost of capital\n(Low–High)", "Curtailment": "Curtailment\n(with vs without)",
            "Policy": "Policy\n(Strong–Weak)", "SSP": "SSP\n(1–5)", "FES pathway": "FES pathway",
            "Grid path": "Grid path"}
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

d = pd.read_csv(SRC)
fx = d["adj_LCOE_GBP_MWh"] / d["adj_LCOE_USD_MWh"]
assert fx.max() - fx.min() < 1e-9, "M1 results use more than one GBP/USD rate"
GBP_PER_USD = float(fx.iloc[0])
d["price_USD"] = d["Captured_price_lifetime_GBP_MWh"] / GBP_PER_USD
d["margin"] = d["price_USD"] - d["adj_LCOE_USD_MWh"]          # with curtailment
d["margin_noc"] = d["price_USD"] - d["LCOE_USD_MWh"]          # without curtailment
assert (abs(d["margin"] - d["Margin_lifetime_GBP_MWh"] / GBP_PER_USD) < 1e-9).all(), "margin does not match M1"
d["c_pct"] = d["c_eff"] * 100

# ---- (a) adjusted LCOE by build year
g = d.groupby(["Technology", "Build year"])
ta = pd.DataFrame({"LCOE_mean": g["LCOE_USD_MWh"].mean(), "adj_mean": g["adj_LCOE_USD_MWh"].mean(),
                   "adj_min": g["adj_LCOE_USD_MWh"].min(), "adj_max": g["adj_LCOE_USD_MWh"].max(),
                   "uplift_mean_pct": g["adj_uplift"].mean() * 100, "uplift_min_pct": g["adj_uplift"].min() * 100,
                   "uplift_max_pct": g["adj_uplift"].max() * 100}).reset_index()

# ---- (b) c_eff by build year
tb = d.groupby(["Technology", "Build year"])["c_pct"].agg(["mean", "min", "max"]).reset_index()
peak = tb.loc[tb.groupby("Technology")["mean"].idxmax(), ["Technology", "Build year", "mean"]]


# ---- (c) margin range across the cases of each assumption
def margin_levers(sub):
    """Rows: lever, technology, lo, hi (USD/MWh), swing = hi - lo."""
    out = []
    for tech, s in sub.groupby("Technology"):
        lo, hi = sorted([s["margin"].mean(), s["margin_noc"].mean()])
        out.append(("Curtailment", tech, lo, hi))
        for f in ["WACC case", "Policy", "SSP", "FES pathway", "Grid path"]:
            mm = s.groupby(f)["margin"].mean()
            out.append((f, tech, mm.min(), mm.max()))
    out = pd.DataFrame(out, columns=["Lever", "Technology", "lo", "hi"])
    out["swing"] = out["hi"] - out["lo"]
    return out


dc = d[d["Build year"] == BUILD_YEAR]
tc = margin_levers(dc)
mean_margin = dc.groupby("Technology")["margin"].mean()
lever_order = tc.groupby("Lever")["swing"].mean().sort_values(ascending=False).index.tolist()
tc_all_years = pd.concat([margin_levers(s).assign(**{"Build year": y}) for y, s in d.groupby("Build year")])
swing_by_year = tc_all_years.groupby(["Lever", "Technology"])["swing"].agg(["min", "max"]).reset_index()

# ---- plot
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False})
fig, (a1, a2, a3) = plt.subplots(1, 3, figsize=(16, 5.2), gridspec_kw={"width_ratios": [1.2, 1.0, 1.25]})
years = sorted(d["Build year"].unique())

for tech in TECHS:
    s = ta[ta["Technology"] == tech]
    a1.fill_between(s["Build year"], s["adj_min"], s["adj_max"], color=COL[tech], alpha=0.15, lw=0)
    a1.plot(s["Build year"], s["LCOE_mean"], color=COL[tech], lw=1.5, ls="--")
    a1.plot(s["Build year"], s["adj_mean"], color=COL[tech], lw=2.2, marker="o", ms=6, mec="white", mew=1.5)
a1.legend(handles=[Line2D([], [], color=INK2, lw=2.2, marker="o", ms=6, mec="white", label="Adjusted LCOE (mean)"),
                   Line2D([], [], color=INK2, lw=1.5, ls="--", label="Unadjusted LCOE (mean)"),
                   Patch(color=INK2, alpha=0.15, lw=0, label="Range across scenarios")],
          frameon=False, fontsize=8.5, loc="lower left")
a1.set_xticks(years)
a1.set_xlim(years[0] - 1.5, years[-1] + 1.5)
a1.set_ylim(0, None)
a1.set_xlabel("Build year")
a1.set_ylabel("LCOE, USD/MWh (real 2026)")
a1.set_title("(a) Curtailment raises cost, not the ranking", loc="left", color=INK, fontweight="bold", fontsize=10.5)
a1.grid(axis="y", color=GRID, lw=0.8)

for tech in TECHS:
    s = tb[tb["Technology"] == tech]
    a2.fill_between(s["Build year"], s["min"], s["max"], color=COL[tech], alpha=0.15, lw=0)
    a2.plot(s["Build year"], s["mean"], color=COL[tech], lw=2.2, marker="o", ms=6, mec="white", mew=1.5)
a2.legend(handles=[Line2D([], [], color=INK2, lw=2.2, marker="o", ms=6, mec="white", label="Mean"),
                   Patch(color=INK2, alpha=0.15, lw=0, label="Range across scenarios")],
          frameon=False, fontsize=8.5, loc="upper right", ncol=2)
a2.set_xticks(years)
a2.set_xlim(years[0] - 1.5, years[-1] + 1.5)
a2.set_ylim(0, tb["max"].max() * 1.2)
a2.set_xlabel("Build year")
a2.set_ylabel(r"Lifetime curtailment rate, $c_{\mathrm{eff}}$ (%)")
a2.set_title("(b) Lifetime curtailment by build year", loc="left", color=INK, fontweight="bold", fontsize=10.5)
a2.grid(axis="y", color=GRID, lw=0.8)

h = 0.26
y = np.arange(len(lever_order))
for i, tech in enumerate(TECHS):
    s = tc[tc["Technology"] == tech].set_index("Lever").loc[lever_order]
    yi = y + (i - 1) * h
    a3.hlines(yi, s["lo"], s["hi"], color=COL[tech], lw=7, alpha=0.5)
    a3.plot([mean_margin[tech]] * len(yi), yi, "o", color=COL[tech], ms=6, mec="white", mew=1.2, zorder=3)
a3.axvline(0, color=INK2, lw=1)
a3.set_yticks(y, [M_LABELS[l] for l in lever_order])
a3.invert_yaxis()
a3.set_xlabel(f"Lifetime margin, {BUILD_YEAR} builds, USD/MWh (real 2026)")
a3.set_title("(c) What moves the margin", loc="left", color=INK, fontweight="bold", fontsize=10.5)
a3.grid(axis="x", color=GRID, lw=0.8)
a3.set_axisbelow(True)
a3.tick_params(axis="y", length=0)
fig.legend(handles=[Patch(color=COL[t], label=t) for t in TECHS]
           + [Line2D([], [], color=INK2, lw=7, alpha=0.5, label="(c) range across the lever's cases"),
              Line2D([], [], color=INK2, lw=0, marker="o", ms=6, mec="white", label="(c) mean of all scenarios")],
           loc="upper center", ncol=5, frameon=False, fontsize=10, bbox_to_anchor=(0.5, 1.0))
fig.tight_layout(rect=(0, 0, 1, 0.94))
fig.savefig(HERE / "fig5_uk_combined.png", dpi=300)
print("saved", HERE / "fig5_uk_combined.png", "| GBP per USD =", round(GBP_PER_USD, 4))

pd.set_option("display.width", 160)
print("\n=== (a) LCOE and uplift by build year"); print(ta.round(1).to_string(index=False))
print("\n=== (b) c_eff (%) by build year: mean and min-max across scenarios"); print(tb.round(1).to_string(index=False))
print("\npeak mean c_eff:"); print(peak.round(1).to_string(index=False))
print(f"\n=== (c) margin range by lever, {BUILD_YEAR} builds (USD/MWh)"); print(tc.round(1).to_string(index=False))
print("\nmean margin, all scenarios:"); print(mean_margin.round(1).to_string())
print("\n=== (c) swing by lever, min-max over all build years (USD/MWh)"); print(swing_by_year.round(1).to_string(index=False))
