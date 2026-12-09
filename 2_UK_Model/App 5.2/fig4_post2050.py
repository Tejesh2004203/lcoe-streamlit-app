# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Post-2050 sensitivities: one panel per technology, colour = sensitivity case.
Fig A: adjusted LCOE, 4 curtailment cases (prices do not enter LCOE).
Fig B: lifetime merchant margin, all 8 combinations: colour = curtailment case, solid = prices flat, dashed = price trend.
Case: Method 1, SSP2, Strong policy, Central WACC, Holistic Transition, Persistent grid path.
Reads ../5_Sensitivity_Post2050/Post2050_all_scenarios_results.csv; writes the two PNGs next to itself and prints the plotted numbers.
Run from any folder: python "2_UK_Model/App 5.2/fig4_post2050.py"
"""
from pathlib import Path
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D

HERE = Path(__file__).resolve().parent
SRC = HERE.parent / "5_Sensitivity_Post2050" / "Post2050_all_scenarios_results.csv"
OUT = HERE
p = pd.read_csv(SRC)
c = p[(p.Method == "Method 1") & (p.SSP == "SSP2") & (p.Policy == "Strong") & (p["WACC case"] == "CENTRAL")
      & (p["FES pathway"] == "Holistic Transition") & (p["Grid path"] == "Persistent")]

TECHS = ["Offshore wind", "Onshore wind", "Solar PV"]
# colour = curtailment case (validated categorical palette, fixed order); marker shape as a second cue
C_CASES = [("flat", "Flat (base)", "#257de0", "o"), ("plus", "+5 pp", "#f47230", "^"),
           ("minus", "−5 pp", "#00b894", "v"), ("fade", "Fade to half by 2070", "#f2a600", "s")]
P_CASES = [("Margin_lifetime_GBP_MWh", "Flat after 2050", "-"), ("Margin_lifetime_trend_GBP_MWh", "Trend after 2050", "--")]
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": INK2,
                     "axes.labelcolor": INK, "xtick.color": INK2, "ytick.color": INK2})


def style(ax, t, zero=False):
    ax.axvspan(2037.5, 2051, color="#f6f6f6", zorder=0)
    if zero:
        ax.axhline(0, color=INK2, lw=1, zorder=1)
    ax.set_title(t, color=INK, fontsize=11, loc="left")
    ax.text(2044.2, 0.03, "post-2050 sensitive", transform=ax.get_xaxis_transform(), ha="center", va="bottom", color=INK2, fontsize=8.5)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_xticks([2026, 2030, 2035, 2040, 2050]); ax.set_xlim(2024.5, 2051); ax.set_xlabel("Build year")
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)


def plot(ax, s, col, color, ls, mk):
    s = s.sort_values("Build year")
    ax.plot(s["Build year"], s[col], ls=ls, marker=mk, ms=6, lw=2, color=color, mec="white", mew=1, zorder=3)


curt_handles = [Line2D([], [], color=cl, marker=mk, ms=7, lw=2.5, mec="white") for _, _, cl, mk in C_CASES]
curt_labels = [lab for _, lab, _, _ in C_CASES]

# ---------- Fig A: adjusted LCOE
f, axes = plt.subplots(1, 3, figsize=(12, 4.2))
for ax, t in zip(axes, TECHS):
    d = c[c.Technology == t]; style(ax, t)
    for key, _, cl, mk in C_CASES:
        plot(ax, d[d["Post-2050 c"] == key], "adj_LCOE_GBP_MWh", cl, "-", mk)
axes[0].set_ylabel("Adjusted LCOE (£/MWh, real 2026)")
f.legend(curt_handles, curt_labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.5, 1.0),
         title="Curtailment after 2050", title_fontsize=9.5)
f.tight_layout(rect=(0, 0, 1, 0.86))
f.savefig(OUT / "fig4a_post2050_adj_lcoe.png", dpi=300, bbox_inches="tight"); plt.close(f)

# ---------- Fig B: margin, all 8 combinations
f, axes = plt.subplots(1, 3, figsize=(12, 4.6))
for ax, t in zip(axes, TECHS):
    d = c[c.Technology == t]; style(ax, t, zero=True)
    for key, _, cl, mk in C_CASES:
        for col, _, ls in P_CASES:
            plot(ax, d[d["Post-2050 c"] == key], col, cl, ls, mk)
axes[0].set_ylabel("Lifetime merchant margin (£/MWh, real 2026)")
leg1 = f.legend(curt_handles, curt_labels, loc="upper center", ncol=4, frameon=False, bbox_to_anchor=(0.36, 1.0),
                title="Curtailment after 2050 (colour)", title_fontsize=9.5)
f.add_artist(leg1)
price_handles = [Line2D([], [], color=INK, ls=ls, lw=2.5) for _, _, ls in P_CASES]
f.legend(price_handles, [lab for _, lab, _ in P_CASES], loc="upper center", ncol=2, frameon=False,
         bbox_to_anchor=(0.84, 1.0), title="Prices (line style)", title_fontsize=9.5)
f.tight_layout(rect=(0, 0, 1, 0.85))
f.savefig(OUT / "fig4b_post2050_margin.png", dpi=300, bbox_inches="tight"); plt.close(f)
cols = ["Technology", "Build year", "Post-2050 c", "c_eff", "adj_LCOE_GBP_MWh", "Margin_lifetime_GBP_MWh", "Margin_lifetime_trend_GBP_MWh"]
print(c[cols].sort_values(cols[:3]).round(3).to_string(index=False))
