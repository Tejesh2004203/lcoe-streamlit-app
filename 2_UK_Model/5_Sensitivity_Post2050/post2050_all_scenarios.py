# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Post-2050 curtailment scenarios for Method 1 and the per-pathway Method 2 (M2, with grid paths), for the HTML results page.

c after 2050 (calendar years > 2050 only; c up to 2050 is unchanged):
    flat   c(2050) held (base case)
    plus   c(2050) + 5 pp (clipped to [0, 0.95])
    minus  c(2050) - 5 pp (clipped to [0, 0.95])
    fade   c falls linearly from c(2050) to 0.5 x c(2050) by 2070, then stays there
For each: c_eff, adjusted LCOE (GBP), lifetime margin (flat price after 2050), lifetime margin (price trend after 2050),
margin at build-year price. Method 1 = 4 FES pathways x 3 grid paths; Method 2 = 4 pathways x 3 grid paths (M2_adj_lcoe_margin.py).
Rows: 450 x 12 x 2 methods x 4 scenarios = 43,200. Check: 'flat' reproduces the saved M1 and M2 results.
Run: python post2050_all_scenarios.py [--root <project folder>] [--shift 0.05] [--fade-frac 0.5] [--fade-end 2070]"""
import argparse, sys
from pathlib import Path
import numpy as np, pandas as pd
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "3_M1")); sys.path.insert(0, str(HERE.parent / "4_M2"))
import M1_adj_lcoe_margin as m1
import M2_adj_lcoe_margin as m2          # per-pathway Method 2 (the main M2 script)
INPUTS = HERE.parent / "2_Data_Modification" / "UK_Model_Inputs.xlsx"

ap = argparse.ArgumentParser()
ap.add_argument("--root", default=m1.find_root()); ap.add_argument("--out", default=HERE / "Post2050_all_scenarios_results.csv")
ap.add_argument("--shift", type=float, default=0.05); ap.add_argument("--fade-frac", type=float, default=0.5); ap.add_argument("--fade-end", type=int, default=2070)
a = ap.parse_args()
Y = np.array(m1.CAL_YEARS); post = Y > 2050; i50 = list(Y).index(2050); FX = m1.GBP_PER_USD
L, _ = m1.build_uk_lcoe(Path(a.root)); L = L[L["Year"].isin(m1.MILESTONES)]
m1.DELAYED_END = 1.0
cf = m1.load_c_fes(INPUTS); _, ct1 = m1.build_c_total(cf)
gp = m2.gamma_by_pathway(INPUTS)
cap_flat = m1.price_arrays(trend=False)[1]; cap_trend = m1.price_arrays(trend=True)[1]

def scen(c, name):
    c = c.copy()
    if name == "plus": c[post] = np.clip(c[post] + a.shift, 0.0, 0.95)
    elif name == "minus": c[post] = np.clip(c[post] - a.shift, 0.0, 0.95)
    elif name == "fade":
        f = np.clip((Y - 2050) / (a.fade_end - 2050), 0, 1); c[post] = c[i50] * (1 - (1 - a.fade_frac) * f[post])
    return c

def run(l, carr):
    n = int(l["n"]); t = np.arange(1, n + 1); w = (1 + l["r"]) ** -t * (1 - l["d"]) ** (t - 1)
    ii = [int(l["Year"]) + k - 2024 for k in t]; c = carr[ii]
    fixed = l["lcoe_capital"] + l["lcoe_fixed_om"] + l["lcoe_decom"]
    ceff = (w * c).sum() / w.sum(); adj = (fixed / (1 - ceff) + l["lcoe_variable_om"]) * FX
    wd = w * (1 - c); k = l["Technology"]
    pf = (wd * cap_flat[k][ii]).sum() / wd.sum(); pt = (wd * cap_trend[k][ii]).sum() / wd.sum()
    pb = cap_flat[k][int(l["Year"]) - 2024]                                  # captured price of the build-year period
    return ceff, adj, pf - adj, pt - adj, pb - adj

NAMES = ["flat", "plus", "minus", "fade"]
rows = []
for _, l in L.iterrows():
    tech = l["Technology"]
    base = {"WACC case": l["WACC case"], "Technology": tech, "SSP": l["SSP"], "Policy": l["Policy"], "Build year": int(l["Year"])}
    for p in m1.PATHWAYS:
        for g in m1.GRID_PATHS:
            for meth, carr in (("Method 1", ct1[(p, g, tech)]), ("Method 2", m2.c_total_for_pathway(cf, p, gp[p][0], g)[3][tech])):
                for s in NAMES:
                    ce, ad, ml, mt, mb = run(l, scen(carr, s))
                    rows.append(dict(Method=meth, **{"FES pathway": p, "Grid path": g}, **base, **{"Post-2050 c": s, "c_eff": ce, "adj_LCOE_GBP_MWh": ad,
                                     "Margin_lifetime_GBP_MWh": ml, "Margin_lifetime_trend_GBP_MWh": mt, "Margin_GBP_MWh": mb}))
D = pd.DataFrame(rows)
assert len(D) == 450 * 12 * 2 * 4
# ---- checks: 'flat' reproduces the saved results
key = ["FES pathway", "Grid path", "WACC case", "Technology", "SSP", "Policy", "Build year"]
for meth, f in (("Method 1", HERE.parent / "3_M1" / "M1_adj_LCOE_margin_results.csv"), ("Method 2", HERE.parent / "4_M2" / "M2_adj_LCOE_margin_results.csv")):
    s = pd.read_csv(f); j = D[(D.Method == meth) & (D["Post-2050 c"] == "flat")].merge(s, on=key, suffixes=("", "_s"))
    assert len(j) == 5400
    print(f"{meth} flat vs saved ({len(j)} rows): c_eff {np.abs(j.c_eff - j.c_eff_s).max():.1e}, adj LCOE {np.abs(j.adj_LCOE_GBP_MWh - j.adj_LCOE_GBP_MWh_s).max():.1e}, "
          f"margin life {np.abs(j.Margin_lifetime_GBP_MWh - j.Margin_lifetime_GBP_MWh_s).max():.1e}, trend {np.abs(j.Margin_lifetime_trend_GBP_MWh - j.Margin_lifetime_trend_GBP_MWh_s).max():.1e}, "
          f"build-year {np.abs(j.Margin_GBP_MWh - j.Margin_GBP_MWh_s).max():.1e}")
D.to_csv(a.out, index=False); print("Wrote", len(D), "rows to", a.out)
