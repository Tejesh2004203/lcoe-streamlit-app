# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""UK curtailment-adjusted LCOE and margin (Method 1: technical + FES curtailment, discount-weighted over plant life).

For every LCOE case (3 technologies x 5 SSP x 2 policy x 3 WACC x 5 build years = 450) and every curtailment scenario
(4 FES pathways x 3 grid paths = 12) the script computes

    c_total(year)  = 1 - (1 - c_tech(year)) * (1 - c_FES(year))          curtailed share of POTENTIAL output
    c_eff          = sum_t w_t c_t / sum_t w_t ,  w_t = (1+r)^-t (1-d)^(t-1),  t = 1..n   (r real WACC, d degradation)
    adj LCOE       = fixed-cost part / (1 - c_eff) + variable part         (= LCOE / (1 - c_eff) for wind and solar)
    margin         = wholesale price x VF - adj LCOE                       (GBP/MWh, real 2026)

giving 450 x 12 = 5,400 rows. c_eff is the exact discount- and energy-weighted curtailment: adj LCOE equals the
LCOE recalculated with output (1 - c_t) E in each operating year t (operating year t falls in calendar year build year + t).

Layers
  c_FES   NESO FES 2025 energy-balancing (surplus) curtailment, ES1, by pathway/technology/year, potential basis
          c = curtailed / (generated + curtailed). Years with no FES data (after 2050) hold the last FES value.
          Source: UK_Model_Inputs.xlsx, sheet FES_ES1 (NESO FES 2025 Data Workbook V006, ES1). Ten Year Forecast is excluded.
  c_tech  technical (network/system) curtailment = baseline x grid-path multiplier m(year).
          Baseline: IEA Renewables 2025 (Jan-Apr 2025): onshore 8%, offshore 11%, solar ~0 (assumption).
          Grid paths (author's assumptions): Persistent m=1; Faster relief 1 -> 0.25 (2026-2050);
          Delayed reinforcement 1 (2026), 1.5 (2030), 1.25 (2035), DELAYED_END (2050). Linear between knots, flat after 2050.
  prices  ORIT Half-Year Results to 30 June 2026, GB, real 2026 GBP/MWh (baseload and capture-price discounts).
          Price period taken at the BUILD year (as in the Germany script).
  FX      GBP_PER_USD converts the USD LCOE to GBP. PLACEHOLDER: set it to the rate you use for real 2026.

Run (from anywhere; the project root, repository root, holding 1_Base_LCOE/, is found automatically above 2_UK_Model):
    python M1_adj_lcoe_margin.py
    python M1_adj_lcoe_margin.py --root "C:/path/to/Research Project - Imperial" --inputs ../2_Data_Modification/UK_Model_Inputs.xlsx
    python M1_adj_lcoe_margin.py --delayed-end 0.75 --gbp-per-usd 0.74
Inputs: ../2_Data_Modification/UK_Model_Inputs.xlsx (rebuild with build_uk_inputs.py).
Needs: pandas, numpy, openpyxl.
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
INPUTS = HERE.parent / "2_Data_Modification" / "UK_Model_Inputs.xlsx"      # built by build_uk_inputs.py from 1_Data_Inputs


def find_root(start=HERE):
    """Repository root = first parent that holds 1_Base_LCOE/2_Model and 1_Base_LCOE/1_Data_Inputs/Data_1_image.xlsx."""
    for p in [start, *start.parents]:
        if (p / "1_Base_LCOE" / "2_Model").is_dir() and (p / "1_Base_LCOE" / "1_Data_Inputs" / "Data_1_image.xlsx").exists():
            return p
    raise FileNotFoundError("repository root (with 1_Base_LCOE/) not found above " + str(start))


# ----------------------------------------------------------------------------------------------- settings
COUNTRY = "GBR"
TECHS = ["Solar PV", "Onshore wind", "Offshore wind"]            # model names
FES_NAME = {"Solar PV": "Solar PV", "Onshore wind": "Onshore Wind", "Offshore wind": "Offshore Wind"}   # model -> FES
SSPS = ["SSP1", "SSP2", "SSP3", "SSP4", "SSP5"]
POLICIES = ["Strong", "Weak"]
WACC_CASES = ["LOW", "CENTRAL", "HIGH"]
MILESTONES = (2026, 2030, 2035, 2040, 2050)                      # build years the model calculates LCOE for
YEARS = list(MILESTONES)
PATHWAYS = ["Holistic Transition", "Electric Engagement", "Hydrogen Evolution", "Falling Behind"]   # no Ten Year Forecast
GRID_PATHS = ["Persistent", "Faster relief", "Delayed reinforcement"]
CAL_YEARS = list(range(2024, 2081))                              # calendar years carried for c (flat after the last FES year)
LAG = 0                                                          # operating year t falls in calendar year (build year + t + LAG)

# technical curtailment baselines (IEA Renewables 2025, Jan-Apr 2025). Solar: assumption (Kpler quotes 0.1% for 2025).
C_TECH_BASE = {"Solar PV": 0.0, "Onshore wind": 0.08, "Offshore wind": 0.11}
DELAYED_END = 1.0                                                # delayed-reinforcement multiplier in 2050 (try 0.75, 0.5)
KNOTS = {
    "Persistent":            [(2026, 1.0), (2050, 1.0)],
    "Faster relief":         [(2026, 1.0), (2050, 0.25)],
    "Delayed reinforcement": [(2026, 1.0), (2030, 1.5), (2035, 1.25), (2050, None)],   # None -> DELAYED_END
}

# Real 2026 GBP per real 2026 USD. PLACEHOLDER (~1.34 USD per GBP, recent quotes 1.33-1.36). Set to your own rate.
GBP_PER_USD = 1 / 1.34

# ORIT Half-Year Results to 30 June 2026 (22 Sep 2026), Portfolio Valuation, GB rows. Real 2026 GBP/MWh.
# https://www.theaic.co.uk/companydata/octopus-renewables-infrastructure/announcements/9783189   (verify against the original PDF)
def load_orit_prices(path):
    """ORIT GB baseload price and capture-price discounts (sheet ORIT_Prices of UK_Model_Inputs.xlsx, built by 2_Data_Modification)."""
    t = pd.read_excel(path, sheet_name="ORIT_Prices")
    cols = [c for c in t.columns if "-" in str(c)]                   # '2026-2029', ...
    periods = [tuple(int(x) for x in c.split("-")) for c in cols]
    base = t[t["Variable"] == "Baseload price"][cols].iloc[0].astype(float).tolist()
    disc = {tech: t[t["Variable"] == f"Capture price discount - {tech}"][cols].iloc[0].astype(float).tolist() for tech in TECHS}
    return periods, base, disc


PRICE_PERIODS, WHOLESALE_GBP, DISCOUNT = load_orit_prices(INPUTS)     # ORIT Half-Year Results to 30 June 2026, GB, real 2026 GBP/MWh
INTERPOLATED = ["OC", "FOM", "CF"]
CONSTANT = ["T", "n", "d", "decom_share", "D", "VOM"]


# ----------------------------------------------------------------------------------------------- LCOE (GBR)
def interp_to_years(df, keys, col):
    wide = df.pivot(index="Year", columns=keys, values=col).sort_index()
    wide = wide.reindex(sorted(set(wide.index) | set(YEARS))).interpolate(method="index", limit_area="inside")
    return wide.loc[YEARS].stack(keys, future_stack=True).rename(col).reset_index()


def uk_inputs(tables):
    base = pd.DataFrame([(t, s, p, y) for t in TECHS for s in SSPS for p in POLICIES for y in YEARS],
                        columns=["Technology", "SSP", "Policy", "Year"])
    base["Code"] = COUNTRY
    for col in INTERPOLATED + CONSTANT:
        t = tables[col]
        t = t[(t["Code"] == COUNTRY) & t["Technology"].isin(TECHS)]
        keys = [k for k in ("Technology", "SSP") if k in t.columns]
        if col in CONSTANT:
            assert t.groupby(keys)[col].nunique().max() == 1, f"{col} varies by year: needs interpolation"
            piece = t[t["Year"] == 2026].drop(columns="Year")[keys + [col]]
        else:
            piece = interp_to_years(t[["Technology", "Year", col] + (["SSP"] if "SSP" in keys else [])], keys, col)
        base = base.merge(piece, on=[k for k in piece.columns if k in base.columns and k != col], how="left")
    mat = tables["Maturity level"]
    assert mat.query("Code==@COUNTRY").groupby("Technology")["Maturity level"].nunique().max() == 1
    mat = mat[(mat["Code"] == COUNTRY) & (mat["Year"] == 2026)][["Technology", "Maturity level"]]
    base = base.merge(mat, on="Technology", how="left")
    assert base[INTERPOLATED + CONSTANT + ["Maturity level"]].notna().all().all(), "missing input after interpolation"
    return base


def wacc_for(li, book, case):
    w = li.table(book, f"WACC_{case}")
    w = w[w["Code"] == COUNTRY].drop(columns=["Country / aggregate", "Region"])
    year_cols = [c for c in w.columns if isinstance(c, (int, float)) and int(c) in YEARS]
    w = w.melt(id_vars=["Code", "SSP", "Maturity level", "Policy"], value_vars=year_cols,
               var_name="Year", value_name="wacc_nominal_pct")
    w["Year"] = w["Year"].astype(int)
    return w


def build_uk_lcoe(root):
    """Model lcoe() for GBR, all cases, keeping the cost components needed to re-weight output by (1 - c_t)."""
    sys.path.insert(0, str(root / "1_Base_LCOE" / "2_Model"))
    import load_inputs as li                       # model package
    from lcoe import lcoe
    from settings import load_constants
    book_path = root / "1_Base_LCOE" / "1_Data_Inputs" / "Data_1_image.xlsx"
    book, tables, _ = li.load(book_path)
    const = load_constants(book)
    infl_vals = set(const.inflation.values())
    if len(infl_vals) != 1:
        raise ValueError("inflation differs by year: extend the script to interpolate it")
    infl = float(next(iter(infl_vals)))
    inputs = uk_inputs(tables)
    out = []
    for case in WACC_CASES:
        cases = inputs.merge(wacc_for(li, book, case), on=["Code", "SSP", "Maturity level", "Policy", "Year"], how="left")
        assert cases["wacc_nominal_pct"].notna().all(), f"WACC missing for {case}"
        cases["inflation_pct"] = infl
        cases["r"] = (1 + cases["wacc_nominal_pct"] / 100) / (1 + cases["inflation_pct"] / 100) - 1   # real WACC
        for c in ("eta", "gas_price_hhv", "carbon_price", "emission_factor"):
            cases[c] = np.nan                      # no fuel or carbon cost for wind and solar
        block = pd.concat([cases, lcoe(cases, const)], axis=1)
        block.insert(0, "WACC case", case)
        out.append(block)
    hours = float(const.hours_per_year)
    book.close()
    df = pd.concat(out, ignore_index=True)
    assert len(df) == len(WACC_CASES) * len(TECHS) * len(SSPS) * len(POLICIES) * len(YEARS), "unexpected LCOE row count"
    return df, hours


def check_against_model(lc, root):
    """At milestone years the UK LCOE (CENTRAL) must equal the main model's lcoe_results.csv."""
    p = root / "1_Base_LCOE" / "3_Data_Outputs" / "lcoe_results.csv"
    if not p.exists():
        print("check skipped: 1_Base_LCOE/3_Data_Outputs/lcoe_results.csv not found")
        return None
    m = pd.read_csv(p, usecols=["Code", "Technology", "SSP", "Policy", "Year", "lcoe_total"])
    m = m[(m["Code"] == COUNTRY) & m["Technology"].isin(TECHS) & m["Year"].isin(MILESTONES)]
    a = lc[(lc["WACC case"] == "CENTRAL") & lc["Year"].isin(MILESTONES)]
    j = a.merge(m.rename(columns={"lcoe_total": "model"}), on=["Technology", "SSP", "Policy", "Year"])
    assert len(j) == len(a) == 150, f"expected 150 matched rows, got {len(j)}"
    err = (j["lcoe_total"] / j["model"] - 1).abs().max()
    assert err < 1e-9, f"UK LCOE differs from 3_Data_Outputs/lcoe_results.csv (max rel diff {err:.2e})"
    print(f"check OK: LCOE equals the model's lcoe_results.csv at milestone years (max rel diff {err:.1e}).")
    return err


# ----------------------------------------------------------------------------------------------- curtailment
def load_c_fes(fes_path):
    """c_FES (potential basis) by FES pathway x model technology x calendar year 2024-2080 (flat after last FES year)."""
    raw = pd.read_excel(fes_path, sheet_name="FES_ES1")
    raw = raw[raw["Pathway"].isin(PATHWAYS) & raw["Type"].isin(FES_NAME.values())].rename(columns={"Type": "Technology"})
    assert set(raw["Pathway"]) == set(PATHWAYS), f"pathways in FES file: {sorted(set(raw['Pathway']))}"
    yrs = [c for c in raw.columns if isinstance(c, (int, np.integer))]
    long = raw.melt(id_vars=["Pathway", "Technology", "Variable", "Connection"], value_vars=yrs, var_name="Year", value_name="TWh")
    long["Year"] = long["Year"].astype(int)
    gen = long[long["Variable"] == "Generation (TWh)"].groupby(["Pathway", "Technology", "Year"])["TWh"].sum(min_count=1)
    cur = long[long["Variable"] == "Curtailment (TWh)"].groupby(["Pathway", "Technology", "Year"])["TWh"].sum(min_count=1)
    tot = gen + cur
    c = (cur / tot).where(tot > 0)
    out = {}
    for p in PATHWAYS:
        for t in TECHS:
            s = c.loc[(p, FES_NAME[t])].reindex(CAL_YEARS).ffill().fillna(0.0)
            out[(p, t)] = s.to_numpy(float)
    assert all(((v >= 0) & (v < 1)).all() for v in out.values()), "c_FES outside [0, 1)"
    return out


def multiplier(path):
    kn = [(y, DELAYED_END if v is None else v) for y, v in KNOTS[path]]
    return np.interp(CAL_YEARS, [k[0] for k in kn], [k[1] for k in kn])      # flat outside the knots


def build_c_total(c_fes):
    """c_tech(grid path, tech) and c_total(FES pathway, grid path, tech) as arrays over CAL_YEARS."""
    c_tech = {(g, t): C_TECH_BASE[t] * multiplier(g) for g in GRID_PATHS for t in TECHS}
    c_tot = {(p, g, t): 1 - (1 - c_tech[(g, t)]) * (1 - c_fes[(p, t)]) for p in PATHWAYS for g in GRID_PATHS for t in TECHS}
    return c_tech, c_tot


# ----------------------------------------------------------------------------------------------- prices
def price_table():
    rows = []
    for k, (y0, y1) in enumerate(PRICE_PERIODS):
        for y in range(y0, y1 + 1):
            for t in TECHS:
                rows.append((t, y, WHOLESALE_GBP[k], 1 - DISCOUNT[t][k]))
    return pd.DataFrame(rows, columns=["Technology", "Build year", "Wholesale_GBP_MWh", "VF"])


def price_arrays(trend=False):
    """Wholesale and captured price (real 2026 GBP/MWh) by calendar year 2024-2080; flat before 2026.
    After 2050: held flat (trend=False) or continued on the OLS linear trend fitted to the five period averages
    (placed at period mid-points), starting from the 2045-50 level (trend=True). Floored at zero."""
    mid = np.array([(a + b) / 2 for a, b in PRICE_PERIODS])

    def period(y):
        return next((k for k, (a, b) in enumerate(PRICE_PERIODS) if y <= b), len(PRICE_PERIODS) - 1)

    def series(vals):
        vals = np.asarray(vals, float)
        slope = np.polyfit(mid, vals, 1)[0] if trend else 0.0
        return np.array([max(0.0, vals[period(y)] + slope * max(0, y - PRICE_PERIODS[-1][1])) for y in CAL_YEARS])
    base = np.array(WHOLESALE_GBP, float)
    who = series(base)
    cap = {t: series(base * (1 - np.array(DISCOUNT[t]))) for t in TECHS}
    return who, cap


# ----------------------------------------------------------------------------------------------- c_eff and adj LCOE
def adjust(L, hours, c_tot):
    who, cap = price_arrays()
    who_t, cap_t = price_arrays(trend=True)
    rows, aud = [], dict(disc_output=0.0, c0=0.0, const=0.0, bounds=0, reconstruct=0.0)
    idx0 = CAL_YEARS[0]
    for x in L.itertuples(index=False):
        n, Yb = int(x.n), int(x.Year)
        t = np.arange(1, n + 1)
        wt = (1 + x.r) ** -t.astype(float) * (1 - x.d) ** (t - 1)
        E = x.CF * hours / 1000.0                                             # MWh per kW-year
        disc_out = float((E * wt).sum())
        fixed = x.lcoe_capital + x.lcoe_fixed_om + x.lcoe_decom               # USD/MWh, per unit of discounted output
        var = x.lcoe_variable_om + x.lcoe_fuel + x.lcoe_carbon                # per delivered MWh (zero for wind/solar)
        aud["disc_output"] = max(aud["disc_output"], abs(disc_out / x.disc_output_mwh_per_kw - 1))
        adj = lambda carr: fixed * disc_out / (E * wt * (1 - carr)).sum() + var
        aud["c0"] = max(aud["c0"], abs(adj(np.zeros(n)) / x.lcoe_total - 1))
        if var == 0:                                                        # constant c: adj LCOE = LCOE / (1 - c)
            aud["const"] = max(aud["const"], abs(adj(np.full(n, 0.2)) / (x.lcoe_total / 0.8) - 1))
        for (p, g, tech), arr in c_tot.items():
            if tech != x.Technology:
                continue
            cy = arr[[Yb + int(k) + LAG - idx0 for k in t]]                   # c for operating years 1..n
            cb = arr[Yb - idx0]                                              # c in the build year (comparison only)
            ii = [Yb + int(k) + LAG - idx0 for k in t]
            wd = wt * (1 - cy)                                               # delivered-output weights
            who_l = float((wd * who[ii]).sum() / wd.sum())                   # levelised (lifetime) wholesale price
            cap_l = float((wd * cap[x.Technology][ii]).sum() / wd.sum())     # levelised captured price
            cap_lt = float((wd * cap_t[x.Technology][ii]).sum() / wd.sum())  # same, prices continue on linear trend after 2050
            ceff = float((wt * cy).sum() / wt.sum())
            a = fixed / (1 - ceff) + var
            aud["reconstruct"] = max(aud["reconstruct"], abs(a / adj(cy) - 1))
            if not (cy.min() - 1e-12 <= ceff <= cy.max() + 1e-12):
                aud["bounds"] += 1
            rows.append({"Technology": x.Technology, "SSP": x.SSP, "Policy": x.Policy, "WACC case": x.WACC_case,
                         "FES pathway": p, "Grid path": g, "Build year": Yb, "r_real": x.r, "d": x.d,
                         "c_total_build_year": cb, "c_eff": ceff, "LCOE_USD_MWh": x.lcoe_total, "adj_LCOE_USD_MWh": a,
                         "adj_LCOE_USD_MWh_buildyear_c": fixed / (1 - cb) + var,
                         "Wholesale_lifetime_GBP_MWh": who_l, "Captured_price_lifetime_GBP_MWh": cap_l,
                         "Captured_price_lifetime_trend_GBP_MWh": cap_lt})
    return rows, aud


def main():
    global DELAYED_END, GBP_PER_USD
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", default=find_root(), help="project root (repository root, holds 1_Base_LCOE/)")
    ap.add_argument("--inputs", default=INPUTS, help="UK_Model_Inputs.xlsx (sheets FES_ES1, ORIT_Prices)")
    ap.add_argument("--out", default=HERE / "M1_adj_LCOE_margin_results")
    ap.add_argument("--delayed-end", type=float, default=DELAYED_END, help="delayed-reinforcement multiplier in 2050")
    ap.add_argument("--gbp-per-usd", type=float, default=GBP_PER_USD)
    a = ap.parse_args()
    DELAYED_END, GBP_PER_USD = a.delayed_end, a.gbp_per_usd
    root, out = Path(a.root).resolve(), Path(a.out)

    L, hours = build_uk_lcoe(root)
    err_model = check_against_model(L, root)
    c_fes = load_c_fes(a.inputs)
    c_tech, c_tot = build_c_total(c_fes)
    L = L.rename(columns={"WACC case": "WACC_case"})
    rows, aud = adjust(L, hours, c_tot)
    R = pd.DataFrame(rows)
    assert len(R) == 450 * len(PATHWAYS) * len(GRID_PATHS), f"expected 5400 rows, got {len(R)}"

    # margin = wholesale x VF - adj LCOE (GBP/MWh, real 2026), price period at the build year
    R = R.merge(price_table(), on=["Technology", "Build year"], how="left")
    assert R["VF"].notna().all(), "price period missing for a build year"
    R["adj_LCOE_GBP_MWh"] = R["adj_LCOE_USD_MWh"] * GBP_PER_USD
    R["Captured_price_GBP_MWh"] = R["Wholesale_GBP_MWh"] * R["VF"]
    R["Margin_GBP_MWh"] = R["Captured_price_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_pct_of_captured"] = R["Margin_GBP_MWh"] / R["Captured_price_GBP_MWh"]
    R["Margin_lifetime_GBP_MWh"] = R["Captured_price_lifetime_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_lifetime_trend_GBP_MWh"] = R["Captured_price_lifetime_trend_GBP_MWh"] - R["adj_LCOE_GBP_MWh"]
    R["Margin_naive_GBP_MWh"] = R["Wholesale_GBP_MWh"] - R["LCOE_USD_MWh"] * GBP_PER_USD     # reference: baseload - unadjusted LCOE
    R["adj_uplift"] = R["adj_LCOE_USD_MWh"] / R["LCOE_USD_MWh"] - 1
    key = ["FES pathway", "Grid path", "WACC case", "Technology", "SSP", "Policy", "Build year"]
    assert not R.duplicated(key).any()
    R = R.sort_values(key).reset_index(drop=True)

    # -------------------------------------------------------------------------------- audit
    A = [("LCOE rows (450) x curtailment scenarios (12) = result rows", f"{len(R)}"),
         ("Model lcoe() vs 3_Data_Outputs/lcoe_results.csv (CENTRAL, milestone years), max rel diff", "skipped" if err_model is None else f"{err_model:.1e}"),
         ("Discounted output reproduced vs model disc_output_mwh_per_kw, max rel diff", f"{aud['disc_output']:.1e}"),
         ("c = 0 reproduces model lcoe_total, max rel diff", f"{aud['c0']:.1e}"),
         ("Constant c = 20% gives LCOE/(1-c), max rel diff", f"{aud['const']:.1e}"),
         ("adj LCOE = fixed/(1-c_eff) + var equals year-by-year recomputation, max rel diff", f"{aud['reconstruct']:.1e}"),
         ("c_eff outside [min c_t, max c_t] (count)", f"{aud['bounds']}"),
         ]
    mm = (R["Margin_GBP_MWh"] - (R["Wholesale_GBP_MWh"] * R["VF"] - R["adj_LCOE_USD_MWh"] * GBP_PER_USD)).abs().max()
    A.append(("Margin = wholesale x VF - adj LCOE x FX recomputed, max abs diff (GBP/MWh)", f"{mm:.1e}"))
    A.append(("adj LCOE >= LCOE for every row", str(bool((R["adj_LCOE_USD_MWh"] >= R["LCOE_USD_MWh"] - 1e-12).all()))))
    assert aud["disc_output"] < 1e-9 and aud["c0"] < 1e-9 and aud["const"] < 1e-9 and aud["reconstruct"] < 1e-9 and aud["bounds"] == 0

    # optional cross-check against the audited workbook from the step-by-step build
    wbp = HERE / "M1_Curtailment_StepByStep.xlsx"
    if wbp.exists():
        try:
            w = pd.read_excel(wbp, sheet_name="c_eff", header=None)
            hdr = w.index[w.iloc[:, 0].astype(str).eq("WACC case")]
            if len(hdr):
                w2 = pd.read_excel(wbp, sheet_name="c_eff", header=hdr[0])
                m = R.merge(w2, on=["WACC case", "SSP", "Policy", "Technology", "Build year", "FES pathway", "Grid path"], suffixes=("", "_x"))
                A.append(("Cross-check vs M1_Curtailment_StepByStep.xlsx c_eff sheet (rows matched; max abs diff in c_eff)",
                          f"{len(m)}; {(m['c_eff'] - m['c_eff (discount-weighted)']).abs().max():.1e}"))
        except Exception as e:                                             # cross-check is optional
            A.append(("Cross-check vs M1_Curtailment_StepByStep.xlsx", f"skipped ({e.__class__.__name__})"))

    write_outputs(R, c_fes, c_tech, c_tot, A, out)
    pd.options.display.float_format = "{:.1f}".format
    print("\nAudit:")
    for k, v in A:
        print(f"  {k}: {v}")
    print("\nMargin (GBP/MWh), CENTRAL WACC, SSP2, Strong, Holistic Transition:")
    s = R[(R["WACC case"] == "CENTRAL") & (R["SSP"] == "SSP2") & (R["Policy"] == "Strong") & (R["FES pathway"] == "Holistic Transition")]
    print(s.pivot_table(index=["Technology", "Grid path"], columns="Build year", values="Margin_GBP_MWh").to_string())
    print("\nSame, levelised (lifetime) price:")
    print(s.pivot_table(index=["Technology", "Grid path"], columns="Build year", values="Margin_lifetime_GBP_MWh").to_string())
    print("\nSame, prices extrapolated on linear trend after 2050:")
    print(s.pivot_table(index=["Technology", "Grid path"], columns="Build year", values="Margin_lifetime_trend_GBP_MWh").to_string())
    print("\nReference: baseload wholesale - unadjusted LCOE:")
    print(s.pivot_table(index=["Technology"], columns="Build year", values="Margin_naive_GBP_MWh").to_string())


# ----------------------------------------------------------------------------------------------- Excel
def free_path(stem):
    """Return stem, or stem_2, stem_3 ... if stem.xlsx / .csv cannot be overwritten (e.g. open in Excel)."""
    for k in range(1, 100):
        cand = stem if k == 1 else stem.with_name(f"{stem.name}_{k}")
        try:
            for ext in (".csv", ".xlsx"):
                with open(cand.with_suffix(ext), "ab"):
                    pass
            return cand
        except PermissionError:
            continue
    raise PermissionError(f"cannot write {stem}.csv/.xlsx: close the files in Excel")


def write_outputs(R, c_fes, c_tech, c_tot, audit, out):
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter as CL

    out = free_path(out)
    R.to_csv(out.with_suffix(".csv"), index=False)
    B, H, blue = Font(bold=True), PatternFill("solid", fgColor="D9E1F2"), Font(color="0000FF")
    wb = Workbook()

    # Notes
    ws = wb.active
    ws.title = "Notes"
    notes = [
        "UK curtailment-adjusted LCOE and margin, Method 1 (technical + FES curtailment, discount-weighted)",
        "adj LCOE = fixed-cost part / (1 - c_eff) + variable part; for wind and solar variable part = 0, so adj LCOE = LCOE / (1 - c_eff).",
        "c_total(year) = 1 - (1 - c_tech)(1 - c_FES): curtailed share of potential output; independence of the two layers is an assumption.",
        "c_eff = sum_t w_t c_t / sum_t w_t, w_t = (1+r)^-t (1-d)^(t-1), t = 1..n; r = real project WACC from the LCOE calculation; operating year t is calendar year build year + t.",
        "c_FES: NESO FES 2025 ES1 energy-balancing curtailment (weather year 2013 dispatch model; no redispatch or network constraints), potential basis; flat after the last FES year (2050).",
        "c_tech: baseline x grid-path multiplier. Baseline IEA Renewables 2025 (Jan-Apr 2025 technical curtailment: onshore 8%, offshore 11%); solar baseline 0% is an assumption. Grid paths are the author's assumptions.",
        "Margin = wholesale baseload x VF - adj LCOE (GBP/MWh, real 2026). ORIT H1 2026 prices, price period at the build year; merchant only (no CfD/subsidy), no grid or balancing costs, tax or financing structure.",
        "VF (capture discount) may already embed some curtailment: possible double count with c. IRENA capex may already include some grid connection cost.",
        "Average (not marginal) curtailment rates; marginal curtailment of new capacity is typically higher.",
        "Margin_GBP_MWh uses the price of the build-year ORIT period held for the whole life; Margin_lifetime_GBP_MWh uses the levelised price sum(w_t(1-c_t)P_t)/sum(w_t(1-c_t)), flat after 2050 (consistent with a levelised cost). Margin_naive = baseload wholesale - unadjusted LCOE (reference only: ignores capture discount and curtailment).",
        "Margin_lifetime_trend: as Margin_lifetime, but after 2050 prices continue on the OLS linear trend of the five ORIT period averages (about -0.5 GBP/MWh per year baseload, -0.6 to -0.8 captured), floored at zero. Extrapolation far beyond the data: a sensitivity only.",
        "FX (GBP per USD) is a live input on the Assumptions sheet: GBP columns on Results recalculate when it is changed.",
        "Results for 2040 and 2050 builds depend mostly on the flat-after-2050 extension (FES ends in 2050).",
        "Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.",
    ]
    for i, t in enumerate(notes, 1):
        ws.cell(i, 1, t)
    ws["A1"].font = Font(bold=True, size=12)
    ws.column_dimensions["A"].width = 160

    # Assumptions
    wa = wb.create_sheet("Assumptions")
    wa["A1"], wa["B1"] = "Assumption", "Value"
    for c in ("A1", "B1"):
        wa[c].font, wa[c].fill = B, H
    items = [("GBP per USD (placeholder: set your rate)", GBP_PER_USD), ("Delayed reinforcement multiplier in 2050", DELAYED_END),
             ("Technical baseline: Solar PV", C_TECH_BASE["Solar PV"]), ("Technical baseline: Onshore wind", C_TECH_BASE["Onshore wind"]),
             ("Technical baseline: Offshore wind", C_TECH_BASE["Offshore wind"]), ("Timing lag (operating year t in calendar year Y+t+lag)", LAG)]
    for i, (k, v) in enumerate(items, 2):
        wa.cell(i, 1, k)
        c = wa.cell(i, 2, v)
        c.font = blue
    wa["A10"] = "Grid-path multiplier knots"
    wa["A10"].font = B
    r = 11
    for g in GRID_PATHS:
        wa.cell(r, 1, g).font = B
        r += 1
        for y, v in KNOTS[g]:
            wa.cell(r, 1, f"  {y}")
            wa.cell(r, 2, DELAYED_END if v is None else v)
            r += 1
    r += 1
    wa.cell(r, 1, "ORIT prices (GB, real 2026 GBP/MWh)").font = B
    r += 1
    wa.cell(r, 1, "Period").font = B
    for j, (nm) in enumerate(["Baseload", "VF Solar PV", "VF Onshore wind", "VF Offshore wind"], 2):
        wa.cell(r, j, nm).font = B
    for k, (y0, y1) in enumerate(PRICE_PERIODS):
        r += 1
        wa.cell(r, 1, f"{y0}-{y1}")
        wa.cell(r, 2, WHOLESALE_GBP[k])
        for j, t in enumerate(TECHS, 3):
            wa.cell(r, j, 1 - DISCOUNT[t][k])
    wa.column_dimensions["A"].width = 52
    for col in "BCDE":
        wa.column_dimensions[col].width = 16

    # Results (values for LCOE side; live formulas for the GBP / margin columns)
    wr = wb.create_sheet("Results")
    cols = ["FES pathway", "Grid path", "WACC case", "Technology", "SSP", "Policy", "Build year", "r_real", "d",
            "c_total_build_year", "c_eff", "LCOE_USD_MWh", "adj_LCOE_USD_MWh", "adj_uplift", "adj_LCOE_USD_MWh_buildyear_c",
            "Wholesale_GBP_MWh", "VF",
            "Wholesale_lifetime_GBP_MWh", "Captured_price_lifetime_GBP_MWh", "Captured_price_lifetime_trend_GBP_MWh"]
    hdr = cols + ["adj_LCOE_GBP_MWh", "Captured_price_GBP_MWh", "Margin_GBP_MWh", "Margin_pct_of_captured",
                  "Margin_lifetime_GBP_MWh", "Margin_lifetime_trend_GBP_MWh", "Margin_naive_GBP_MWh"]
    for j, h in enumerate(hdr, 1):
        c = wr.cell(1, j, h)
        c.font, c.fill = B, H
    ix = {h: j for j, h in enumerate(hdr, 1)}
    fmt = {"r_real": "0.00%", "d": "0.00%", "c_total_build_year": "0.0%", "c_eff": "0.0%", "adj_uplift": "0.0%",
           "VF": "0.00", "Margin_pct_of_captured": "0.0%"}
    for i, row in enumerate(R[cols].itertuples(index=False, name=None), 2):
        for j, v in enumerate(row, 1):
            wr.cell(i, j, v.item() if hasattr(v, "item") else v)
        wr.cell(i, ix["adj_LCOE_GBP_MWh"], f"={CL(ix['adj_LCOE_USD_MWh'])}{i}*Assumptions!$B$2")
        wr.cell(i, ix["Captured_price_GBP_MWh"], f"={CL(ix['Wholesale_GBP_MWh'])}{i}*{CL(ix['VF'])}{i}")
        wr.cell(i, ix["Margin_GBP_MWh"], f"={CL(ix['Captured_price_GBP_MWh'])}{i}-{CL(ix['adj_LCOE_GBP_MWh'])}{i}")
        wr.cell(i, ix["Margin_pct_of_captured"], f"={CL(ix['Margin_GBP_MWh'])}{i}/{CL(ix['Captured_price_GBP_MWh'])}{i}")
        wr.cell(i, ix["Margin_lifetime_GBP_MWh"], f"={CL(ix['Captured_price_lifetime_GBP_MWh'])}{i}-{CL(ix['adj_LCOE_GBP_MWh'])}{i}")
        wr.cell(i, ix["Margin_lifetime_trend_GBP_MWh"], f"={CL(ix['Captured_price_lifetime_trend_GBP_MWh'])}{i}-{CL(ix['adj_LCOE_GBP_MWh'])}{i}")
        wr.cell(i, ix["Margin_naive_GBP_MWh"], f"={CL(ix['Wholesale_GBP_MWh'])}{i}-{CL(ix['LCOE_USD_MWh'])}{i}*Assumptions!$B$2")
        for h, f in fmt.items():
            wr.cell(i, ix[h]).number_format = f
        for h in ("LCOE_USD_MWh", "adj_LCOE_USD_MWh", "adj_LCOE_USD_MWh_buildyear_c", "adj_LCOE_GBP_MWh", "Captured_price_GBP_MWh", "Margin_GBP_MWh",
                  "Wholesale_lifetime_GBP_MWh", "Captured_price_lifetime_GBP_MWh", "Captured_price_lifetime_trend_GBP_MWh", "Margin_lifetime_GBP_MWh",
                  "Margin_lifetime_trend_GBP_MWh", "Margin_naive_GBP_MWh"):
            wr.cell(i, ix[h]).number_format = "0.00"
    wr.freeze_panes = "H2"
    wr.auto_filter.ref = f"A1:{CL(len(hdr))}{len(R) + 1}"
    for j in range(1, len(hdr) + 1):
        wr.column_dimensions[CL(j)].width = 16

    # Summary (values)
    wsu = wb.create_sheet("Summary")
    wsu["A1"] = "CENTRAL WACC, SSP2, Strong policy: c_eff, adj LCOE (USD/MWh) and margin (GBP/MWh) by FES pathway, grid path, technology, build year"
    wsu["A1"].font = B
    s = R[(R["WACC case"] == "CENTRAL") & (R["SSP"] == "SSP2") & (R["Policy"] == "Strong")]
    r = 3
    for label, col, f in [("c_eff", "c_eff", "0.0%"), ("adj LCOE USD/MWh", "adj_LCOE_USD_MWh", "0.0"), ("Margin GBP/MWh", "Margin_GBP_MWh", "0.0")]:
        wsu.cell(r, 1, label).font = B
        r += 1
        pv = s.pivot_table(index=["FES pathway", "Grid path", "Technology"], columns="Build year", values=col)
        for j, h in enumerate(["FES pathway", "Grid path", "Technology"] + list(pv.columns), 1):
            c = wsu.cell(r, j, h)
            c.font, c.fill = B, H
        for idx, vals in pv.iterrows():
            r += 1
            for j, v in enumerate(list(idx) + list(vals.values), 1):
                c = wsu.cell(r, j, float(v) if j > 3 else v)
                if j > 3:
                    c.number_format = f
        r += 2
    wsu.column_dimensions["A"].width = 22
    wsu.column_dimensions["B"].width = 24
    wsu.column_dimensions["C"].width = 15

    # c_total_annual (values)
    wc = wb.create_sheet("c_total_annual")
    wc["A1"] = "c_total(year) by FES pathway, grid path, technology (calendar years); c_tech and c_FES shown separately below"
    wc["A1"].font = B
    for j, h in enumerate(["Layer", "FES pathway", "Grid path", "Technology"] + CAL_YEARS, 1):
        c = wc.cell(3, j, h)
        c.font, c.fill = B, H
    r = 3
    for (p, g, t), arr in c_tot.items():
        r += 1
        for j, v in enumerate(["c_total", p, g, t] + [float(x) for x in arr], 1):
            c = wc.cell(r, j, v)
            if j > 4:
                c.number_format = "0.0%"
    for (g, t), arr in c_tech.items():
        r += 1
        for j, v in enumerate(["c_tech", "", g, t] + [float(x) for x in arr], 1):
            c = wc.cell(r, j, v)
            if j > 4:
                c.number_format = "0.0%"
    for (p, t), arr in c_fes.items():
        r += 1
        for j, v in enumerate(["c_FES", p, "", t] + [float(x) for x in arr], 1):
            c = wc.cell(r, j, v)
            if j > 4:
                c.number_format = "0.0%"
    wc.freeze_panes = "E4"

    # Audit
    wu = wb.create_sheet("Audit")
    wu["A1"], wu["B1"] = "Check", "Result"
    for c in ("A1", "B1"):
        wu[c].font, wu[c].fill = B, H
    for i, (k, v) in enumerate(audit, 2):
        wu.cell(i, 1, k)
        wu.cell(i, 2, v)
    wu.column_dimensions["A"].width = 110
    wu.column_dimensions["B"].width = 22

    wb._sheets = [wb[n] for n in ("Notes", "Results", "Summary", "Assumptions", "c_total_annual", "Audit")]
    wb.save(out.with_suffix(".xlsx"))
    print(f"Wrote {len(R)} rows to {out.with_suffix('.csv')} and {out.with_suffix('.xlsx')}")


if __name__ == "__main__":
    main()
