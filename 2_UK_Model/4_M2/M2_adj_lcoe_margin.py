# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""UK curtailment-adjusted LCOE and margin, METHOD 2 (Ueckerdt curve anchored to today's curtailment), run per FES 2025 pathway.

This is the main Method 2 script. It replaces the earlier midpoint version (archived in archive/2026-11-29_M2_midpoint/) and the
separate M2b_by_pathway.py. Nothing is averaged across pathways: each FES pathway has its own gamma curve and its own 2026 start value.

    gamma_p(t)  = Ueckerdt et al. (2017, Energy Economics 64, 665-684) Europe polynomial (Table 5, gamma column) at pathway p's own
                  GROSS wind / solar shares of TOTAL LOAD: x = (wind generation + wind curtailment) / load,
                  y = (solar generation + solar curtailment) / load. FES ES1 "Generation (TWh)" and "Curtailment (TWh)";
                  load = FES ED1 "GBFES System Demand: Total", annual fiscal basis. The paper's fit covers gross shares of 0-120% of load.
    c_p,g(k,t)  = c0_p,g(k,t) + (gamma_p(t) - gamma_p(2026)),  gamma held flat after 2050, increment the same for every technology
    c0_p,g(k,t) = 1 - (1 - c_tech(k) x grid multiplier_g(t)) (1 - c_FES,p,k(2026))
                  c_tech baseline: IEA Renewables 2025 (Jan-Apr 2025): onshore 8%, offshore 11%, solar 0% (assumption).
                  c_FES,p,k(2026): NESO FES 2025 ES1 energy-balancing curtailment of pathway p, potential basis.
                  grid multiplier_g: the three grid paths of Method 1 (Persistent, Faster relief, Delayed reinforcement), imported from there.
    c_eff       = sum_t w_t c_t / sum_t w_t ,  w_t = (1+r)^-t (1-d)^(t-1),  t = 1..n   (r real WACC, d degradation); operating year t = build year + t
    adj LCOE    = fixed-cost part / (1 - c_eff) + variable part
    margin      = price x VF - adj LCOE (GBP/MWh, real 2026), same price bases as Method 1 (build-year period; levelised; levelised with trend)

Rows: 450 LCOE cases x 4 FES pathways x 3 grid paths = 5,400. With the Persistent grid path (multiplier 1) the results equal the old M2b
per-pathway results; all formulas for LCOE, c_eff, prices and margins are Method 1's code (imported, not copied), so the two methods
differ only in how c(t) is built.

Run (from anywhere; the project root repository root, holding 1_Base_LCOE/ is found automatically above 2_UK_Model):
    python M2_adj_lcoe_margin.py
    python M2_adj_lcoe_margin.py --root "C:/path/to/Research Project - Imperial" --gbp-per-usd 0.74 --delayed-end 0.75
Inputs: ../2_Data_Modification/UK_Model_Inputs.xlsx (rebuild with build_uk_inputs.py); ../3_M1/M1_adj_lcoe_margin.py (shared code).
Writes M2_adj_LCOE_margin_results.csv/.xlsx next to this file.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "3_M1"))
import M1_adj_lcoe_margin as m1                      # shared LCOE, c_eff, price and margin code (Method 1)

INPUTS = HERE.parent / "2_Data_Modification" / "UK_Model_Inputs.xlsx"
MIDPOINT_RESULTS = HERE.parent / "archive" / "2026-11-29_M2_midpoint" / "M2_midpoint_results.csv"   # optional: for the midpoint-bias sheet

PATHWAYS, GRID_PATHS, TECHS, CAL_YEARS = m1.PATHWAYS, m1.GRID_PATHS, m1.TECHS, m1.CAL_YEARS
CAL_START = 2026                                     # calibration year: c(k,t) = c0(k,t) + gamma_t - gamma_CAL_START
FIT_MAX_SHARE = 1.2                                  # Ueckerdt fit range: gross shares 0-120% of load
GAMMA_COEF = dict(pd.read_excel(INPUTS, sheet_name="Ueckerdt_Gamma_EU").set_index("coefficient")["value"].astype(float))
KEY = ["FES pathway", "Grid path", "WACC case", "Technology", "SSP", "Policy", "Build year"]


# ----------------------------------------------------------------------------------------------- gamma and c
def gamma_poly(x, y):
    a = GAMMA_COEF
    return (a["a10"] * x + a["a01"] * y + a["a20"] * x**2 + a["a11"] * x * y + a["a02"] * y**2
            + a["a30"] * x**3 + a["a21"] * x**2 * y + a["a12"] * x * y**2 + a["a03"] * y**3)


def gamma_by_pathway(inputs=INPUTS):
    """gamma_p(t), wind share x_p(t), solar share y_p(t) for each pathway (gross shares of total load, not averaged across pathways)."""
    es1 = pd.read_excel(inputs, sheet_name="FES_ES1")
    ed1 = pd.read_excel(inputs, sheet_name="FES_ED1_Demand")
    es1 = es1[es1["Pathway"].isin(PATHWAYS)]
    yrs = sorted(int(c) for c in es1.columns if isinstance(c, (int, np.integer, float)) and not pd.isna(c))
    ren = {int(c): c for c in es1.columns if isinstance(c, (int, np.integer, float)) and not pd.isna(c)}
    dem = ed1[(ed1["Data item"] == "GBFES System Demand: Total") & (ed1["Peak/ Annual/ Minimum"] == "Annual [Fiscal]")]
    dren = {int(c): c for c in dem.columns if isinstance(c, (int, np.integer, float)) and not pd.isna(c)}
    assert not [y for y in yrs if y not in dren], "ED1 demand missing years"
    WIND, SOLAR = ["Offshore Wind", "Onshore Wind"], ["Solar PV"]
    out, over = {}, 0
    for p in PATHWAYS:
        g = es1[es1["Pathway"] == p]
        load = dem[dem["Pathway"] == p][[dren[y] for y in yrs]].astype(float).sum().to_numpy() / 1000.0     # TWh
        assert (load > 0).all(), f"no ED1 demand for {p}"

        def gross(types):
            gen = g[(g["Variable"] == "Generation (TWh)") & g["Type"].isin(types)][[ren[y] for y in yrs]].sum().to_numpy(float)
            cur = g[(g["Variable"] == "Curtailment (TWh)") & g["Type"].isin(types)][[ren[y] for y in yrs]].sum().to_numpy(float)
            return gen + cur
        x, y = gross(WIND) / load, gross(SOLAR) / load
        over += int(((x > FIT_MAX_SHARE) | (y > FIT_MAX_SHARE)).sum())
        out[p] = (pd.Series(gamma_poly(x, y), index=yrs), pd.Series(x, index=yrs), pd.Series(y, index=yrs))
    print(f"gamma shares (gross, of load): max wind {max(v[1].max() for v in out.values()):.2f}, max solar {max(v[2].max() for v in out.values()):.2f};"
          f" pathway-years outside the 0-{FIT_MAX_SHARE:.0%} fit range: {over}")
    return out


def c_total_for_pathway(c_fes, p, gamma, grid):
    """c_p,g(k,t) over CAL_YEARS: grid-path technical curtailment layered on the pathway's 2026 FES value, plus the pathway's gamma increment."""
    i0 = CAL_YEARS.index(CAL_START)
    g = gamma.reindex(CAL_YEARS).ffill()                                       # flat after the last FES year
    c_sur = np.where(np.array(CAL_YEARS) <= CAL_START, 0.0, g.to_numpy() - g.loc[CAL_START])
    mult = m1.multiplier(grid)
    c0 = {t: 1 - (1 - m1.C_TECH_BASE[t] * mult) * (1 - c_fes[(p, t)][i0]) for t in TECHS}
    c_tot = {t: c0[t] + c_sur for t in TECHS}
    assert all(((v >= 0) & (v < 1)).all() for v in c_tot.values()), f"c outside [0,1) for {p}, {grid}"
    return c0, c_sur, g.to_numpy(), c_tot


def add_margins(R, fx):
    R = R.merge(m1.price_table(), on=["Technology", "Build year"], how="left")
    assert R["VF"].notna().all(), "price period missing for a build year"
    R["adj_LCOE_GBP_MWh"] = R["adj_LCOE_USD_MWh"] * fx
    R["Captured_price_GBP_MWh"] = R["Wholesale_GBP_MWh"] * R["VF"]
    R["Margin_GBP_MWh"] = R["Captured_price_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_pct_of_captured"] = R["Margin_GBP_MWh"] / R["Captured_price_GBP_MWh"]
    R["Margin_lifetime_GBP_MWh"] = R["Captured_price_lifetime_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_lifetime_trend_GBP_MWh"] = R["Captured_price_lifetime_trend_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_naive_GBP_MWh"] = R["Wholesale_GBP_MWh"] - R["LCOE_USD_MWh"] * fx           # reference: baseload - unadjusted LCOE
    R["adj_uplift"] = R["adj_LCOE_USD_MWh"] / R["LCOE_USD_MWh"] - 1
    return R


# ----------------------------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=m1.find_root(), help="project root (repository root, holds 1_Base_LCOE/)")
    ap.add_argument("--inputs", default=INPUTS)
    ap.add_argument("--out", default=HERE / "M2_adj_LCOE_margin_results")
    ap.add_argument("--delayed-end", type=float, default=m1.DELAYED_END, help="delayed-reinforcement multiplier in 2050")
    ap.add_argument("--gbp-per-usd", type=float, default=m1.GBP_PER_USD)
    a = ap.parse_args()
    m1.DELAYED_END, fx = a.delayed_end, a.gbp_per_usd
    root = Path(a.root).resolve()

    L, hours = m1.build_uk_lcoe(root)
    err_model = m1.check_against_model(L, root)
    c_fes = m1.load_c_fes(a.inputs)
    gp = gamma_by_pathway(a.inputs)
    L = L.rename(columns={"WACC case": "WACC_case"})
    c_tot, c0s, ann = {}, {}, []
    for p in PATHWAYS:
        gamma, x, y = gp[p]
        for g in GRID_PATHS:
            c0, c_sur, gam_arr, ct = c_total_for_pathway(c_fes, p, gamma, g)
            for t in TECHS:
                c_tot[(p, g, t)] = ct[t]
                ann.append({"FES pathway": p, "Grid path": g, "Technology": t,
                            **{f"c_{yr}": ct[t][CAL_YEARS.index(yr)] for yr in (2026, 2030, 2035, 2040, 2050)},
                            "gamma_2026": gam_arr[CAL_YEARS.index(CAL_START)], "gamma_peak": gam_arr.max(),
                            "wind_share_max": x.max(), "solar_share_max": y.max()})
    rows, aud = m1.adjust(L, hours, c_tot)
    R = pd.DataFrame(rows)
    assert len(R) == 450 * len(PATHWAYS) * len(GRID_PATHS), f"expected 5400 rows, got {len(R)}"
    R = add_margins(R, fx)
    assert not R.duplicated(KEY).any()
    R = R.sort_values(KEY).reset_index(drop=True)

    # -------------------------------------------------------------------------------- audit
    mm = (R["Margin_GBP_MWh"] - (R["Wholesale_GBP_MWh"] * R["VF"] - R["adj_LCOE_USD_MWh"] * fx)).abs().max()
    A = [("Result rows (450 LCOE cases x 4 FES pathways x 3 grid paths)", f"{len(R)}"),
         ("Model lcoe() vs 3_Data_Outputs/lcoe_results.csv (CENTRAL, milestone years), max rel diff", "skipped" if err_model is None else f"{err_model:.1e}"),
         ("Discounted output reproduced vs model disc_output_mwh_per_kw, max rel diff", f"{aud['disc_output']:.1e}"),
         ("c = 0 reproduces model lcoe_total, max rel diff", f"{aud['c0']:.1e}"),
         ("Constant c = 20% gives LCOE/(1-c), max rel diff", f"{aud['const']:.1e}"),
         ("adj LCOE = fixed/(1-c_eff) + var equals year-by-year recomputation, max rel diff", f"{aud['reconstruct']:.1e}"),
         ("c_eff outside [min c_t, max c_t] (count)", f"{aud['bounds']}"),
         ("Margin = wholesale x VF - adj LCOE x FX recomputed, max abs diff (GBP/MWh)", f"{mm:.1e}"),
         ("adj LCOE >= LCOE for every row", str(bool((R["adj_LCOE_USD_MWh"] >= R["LCOE_USD_MWh"] - 1e-12).all())))]
    assert aud["disc_output"] < 1e-9 and aud["c0"] < 1e-9 and aud["const"] < 1e-9 and aud["reconstruct"] < 1e-9 and aud["bounds"] == 0

    # -------------------------------------------------------------------------------- summary tables (CENTRAL, SSP2, Strong)
    s = R[(R["WACC case"] == "CENTRAL") & (R["SSP"] == "SSP2") & (R["Policy"] == "Strong")]
    per = s[s["Grid path"] == "Persistent"]
    spread = per.pivot_table(index=["Technology", "Build year"], columns="FES pathway", values="Margin_lifetime_GBP_MWh").round(2)
    spread_c = (per.pivot_table(index=["Technology", "Build year"], columns="FES pathway", values="c_eff") * 100).round(2)
    bias = None
    if Path(MIDPOINT_RESULTS).exists():                          # archived midpoint run: Persistent grid path equals its definition
        mid = pd.read_csv(MIDPOINT_RESULTS)
        k5 = ["WACC case", "Technology", "SSP", "Policy", "Build year"]
        mean_p = R[R["Grid path"] == "Persistent"].groupby(k5)[["c_eff", "Margin_lifetime_GBP_MWh"]].mean().reset_index()
        j = mid.merge(mean_p, on=k5, suffixes=("_mid", "_pmean"))
        j["d_c_eff_pp"] = (j["c_eff_mid"] - j["c_eff_pmean"]) * 100
        j["d_margin_life"] = j["Margin_lifetime_GBP_MWh_mid"] - j["Margin_lifetime_GBP_MWh_pmean"]
        bias = j.groupby(["Technology", "Build year"])[["d_c_eff_pp", "d_margin_life"]].agg(["mean", "min", "max"]).round(3)

    out = m1.free_path(Path(a.out))
    R.to_csv(out.with_suffix(".csv"), index=False)
    notes = pd.DataFrame({"Item": ["What", "Rows", "c definition", "Grid paths", "Not averaged", "Checks", "Caveats", "AI use"],
                          "Detail": ["Method 2: Ueckerdt (2017) Europe gamma polynomial, additive calibration, gross shares of total load, run for each FES 2025 pathway",
                                     f"{len(R)} = 450 LCOE cases x {len(PATHWAYS)} pathways x {len(GRID_PATHS)} grid paths",
                                     "c(k,t) = 1-(1-c_tech(k) x multiplier_g(t))(1-c_FES,p,k(2026)) + gamma_p(t) - gamma_p(2026); flat after 2050; same increment for all technologies",
                                     "Persistent / Faster relief / Delayed reinforcement multipliers on the technical baseline, as in Method 1 (author's assumptions)",
                                     "Each pathway has its own gamma curve, gamma_2026 and start value; the earlier midpoint-of-pathways run is archived (sheet Midpoint_bias compares it)",
                                     "Per-row LCOE audits as in Method 1 (asserted); 'flat' rows reproduce the saved post-2050 scenario results",
                                     "GB trades (net exporter in the 2030s), so the Ueckerdt closed-region fit is an extrapolation; average not marginal curtailment; VF may embed curtailment (double-count risk)",
                                     "Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh."]})
    with pd.ExcelWriter(out.with_suffix(".xlsx")) as w:
        notes.to_excel(w, sheet_name="Notes", index=False)
        R.to_excel(w, sheet_name="Results", index=False)
        spread.to_excel(w, sheet_name="Margin_life_by_pathway")
        spread_c.to_excel(w, sheet_name="c_eff_pct_by_pathway")
        if bias is not None:
            bias.to_excel(w, sheet_name="Midpoint_bias")
        pd.DataFrame(ann).to_excel(w, sheet_name="c_by_pathway", index=False)
        pd.DataFrame(A, columns=["Audit", "Result"]).to_excel(w, sheet_name="Audit", index=False)
    pd.options.display.float_format = "{:.2f}".format
    pd.options.display.width = 220
    print(f"Wrote {len(R)} rows to {out.with_suffix('.csv')}")
    print("\nAudit:")
    for k, v in A:
        print(f"  {k}: {v}")
    print("\nc_eff (%) by pathway, CENTRAL SSP2 Strong, Persistent grid:\n", spread_c.to_string())
    print("\nLifetime margin (GBP/MWh) by pathway, CENTRAL SSP2 Strong, Persistent grid:\n", spread.to_string())
    if bias is not None:
        print("\nMidpoint bias (archived midpoint M2 minus mean of pathways, Persistent):\n", bias.to_string())
    print("\n% of rows with positive lifetime margin by pathway:\n", R.groupby("FES pathway")["Margin_lifetime_GBP_MWh"].apply(lambda x: 100 * (x > 0).mean()).to_string())


if __name__ == "__main__":
    main()
