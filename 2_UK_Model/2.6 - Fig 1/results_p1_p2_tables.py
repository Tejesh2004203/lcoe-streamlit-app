# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Data behind Results paragraphs 1-2 (Method 1). Input: ../3_M1/M1_adj_LCOE_margin_results.csv
Output: printed to the terminal (no file):
  P1_LCOE_decline   mean adj LCOE and unadjusted LCOE by technology, 2026 vs 2050 builds, % decline
  P1_ranking_check  share of matched scenarios where solar < onshore < offshore (adj LCOE)
  P2_penalty_by_factor  mean curtailment penalty (adj LCOE - LCOE, GBP/MWh) for 2030 builds, by grid path,
                    FES pathway and WACC case (each averaged over all other dimensions), with min, max, spread
"""
from pathlib import Path

import pandas as pd

HERE = Path(__file__).resolve().parent
d = pd.read_csv(HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv")
# GBP/USD taken from the M1 results themselves, so the figure always matches M1 (no hard-coded rate)
_fx = d["adj_LCOE_GBP_MWh"] / d["adj_LCOE_USD_MWh"]
assert (_fx.max() - _fx.min()) < 1e-9, "M1 results use more than one GBP/USD rate"
GBP_PER_USD = float(_fx.iloc[0])
d["LCOE_GBP_MWh"] = d["LCOE_USD_MWh"] * GBP_PER_USD
d["penalty_GBP_MWh"] = d["adj_LCOE_GBP_MWh"] - d["LCOE_GBP_MWh"]

m = d.groupby(["Technology", "Build year"])[["LCOE_GBP_MWh", "adj_LCOE_GBP_MWh"]].mean().unstack("Build year")
p1 = pd.DataFrame({"adj LCOE 2026": m[("adj_LCOE_GBP_MWh", 2026)], "adj LCOE 2050": m[("adj_LCOE_GBP_MWh", 2050)],
                   "LCOE 2026": m[("LCOE_GBP_MWh", 2026)], "LCOE 2050": m[("LCOE_GBP_MWh", 2050)]})
p1["adj decline %"] = (1 - p1["adj LCOE 2050"] / p1["adj LCOE 2026"]) * 100
p1["LCOE decline %"] = (1 - p1["LCOE 2050"] / p1["LCOE 2026"]) * 100

key = ["FES pathway", "Grid path", "WACC case", "SSP", "Policy", "Build year"]
pv = d.pivot_table(index=key, columns="Technology", values="adj_LCOE_GBP_MWh")
rank = pd.DataFrame({"Check": ["matched scenarios (360 per build year x 5 build years)",
                               "share solar < onshore", "share onshore < offshore"],
                     "Value": [len(pv), (pv["Solar PV"] < pv["Onshore wind"]).mean(),
                               (pv["Onshore wind"] < pv["Offshore wind"]).mean()]})

d30 = d[d["Build year"] == 2030]
rows = []
for f in ["Grid path", "FES pathway", "WACC case"]:
    t = d30.groupby([f, "Technology"])["penalty_GBP_MWh"].mean().unstack("Technology")
    for tech in t.columns:
        rows.append({"Factor": f, "Technology": tech, "min (case)": f"{t[tech].min():.1f} ({t[tech].idxmin()})",
                     "max (case)": f"{t[tech].max():.1f} ({t[tech].idxmax()})", "spread": t[tech].max() - t[tech].min()})
    t.insert(0, "Factor", f)
    rows_detail = t.reset_index().rename(columns={f: "Case"})
    rows_detail = rows_detail[["Factor", "Case"] + [c for c in rows_detail.columns if c not in ("Factor", "Case")]]
    globals().setdefault("detail", []).append(rows_detail)
p2 = pd.DataFrame(rows)

for title, tab in [("P1_LCOE_decline", p1.round(2)), ("P1_ranking_check", rank),
                   ("P2_penalty_by_factor", p2.round(2)), ("P2_penalty_detail", pd.concat(detail).round(2))]:
    print(f"\n=== {title}"); print(tab.to_string())
