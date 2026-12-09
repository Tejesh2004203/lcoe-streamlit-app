# AI attribution: initial version generated with Claude (Anthropic), 2026-11-07.
# Reviewed/modified by: <your name>. Used for: Python code support (NPV cash-flow engine). Transcript: ai_transcripts/<file>.
"""Project NPV for one case, on the same timeline and discount rate as lcoe.py.

    NPV = PV(power revenue) - PV(project costs)
        = Tariff x PV(MWh sold) - PV(project costs)
        = (Tariff - LCOE) x PV(MWh sold)        <- holds when the tariff is flat in real terms;
                                                   with an escalating tariff, 'Tariff' is the LEVELISED tariff.

Units: per kW of capacity, real base-year USD, discounted at the real rate r (same as the LCOE).
Timeline (as lcoe.py): build t = -T+1..0, operation t = 1..n, decommissioning t = n+1..n+D.
Tax, debt and depreciation are NOT modelled here (this is the pre-tax project view that matches the LCOE).
"""
import numpy as np
import pandas as pd

HOURS_PER_YEAR = 8760


def index_value(index, year):
    """Linear interpolation of an index given as {year: value}; flat outside its range."""
    years = sorted(index)
    return float(np.interp(year, years, [index[y] for y in years]))


def tariff_at_build_year(base_tariff, base_year, build_year, index):
    """Roll a PPA/auction tariff observed in base_year forward to the build year with a price index."""
    return base_tariff * index_value(index, build_year) / index_value(index, base_year)


def cash_flows(case, tariff, real_escalator=0.0):
    """Year-by-year cash flows (per kW) for one case (a row of lcoe_results.csv).

    tariff         real USD/MWh in the first operating year (t = 1)
    real_escalator real growth of the tariff per operating year (0 = flat in real terms)
    """
    T, n, D = int(case["T"]), int(case["n"]), int(case["D"])
    t = np.arange(1 - T, n + D + 1)
    op = (t >= 1) & (t <= n)
    build = t <= 0
    decom = t > n

    energy = np.where(op, case["CF"] * HOURS_PER_YEAR / 1000 * (1 - case["d"]) ** (t - 1), 0.0)  # MWh/kW
    price = np.where(op, tariff * (1 + real_escalator) ** (t - 1), 0.0)                            # USD/MWh
    # Per-MWh costs (variable O&M, fuel, carbon) are the LCOE's own per-MWh parts, so the two reconcile exactly
    per_mwh = case["lcoe_variable_om"] + case["lcoe_fuel"] + case["lcoe_carbon"]

    df = pd.DataFrame({
        "t": t,
        "discount_factor": (1 + case["r"]) ** -t.astype(float),
        "energy_mwh_per_kw": energy,
        "price_usd_per_mwh": price,
        "revenue": energy * price,
        "capex": np.where(build, -case["OC"] / T, 0.0),
        "fixed_om": np.where(op, -case["FOM"], 0.0),
        "variable_cost": -energy * per_mwh,
        "decommissioning": np.where(decom, -case["decom_share"] * case["OC"] / D, 0.0),
    })
    df["net"] = df[["revenue", "capex", "fixed_om", "variable_cost", "decommissioning"]].sum(axis=1)
    df["pv_net"] = df["net"] * df["discount_factor"]
    return df


def summary(case, cf):
    """NPV two ways (they must agree), levelised tariff, IRR and the plain cost / revenue PVs."""
    pv = lambda col: float((cf[col] * cf["discount_factor"]).sum())
    pv_mwh = pv("energy_mwh_per_kw")
    pv_rev = pv("revenue")
    pv_cost = -sum(pv(c) for c in ["capex", "fixed_om", "variable_cost", "decommissioning"])
    levelised_tariff = pv_rev / pv_mwh
    return {
        "PV_MWh_sold_per_kW": pv_mwh,
        "PV_revenue": pv_rev,
        "PV_costs": pv_cost,
        "NPV_direct": pv_rev - pv_cost,
        "LCOE_model": float(case["lcoe_total"]),
        "LCOE_from_cashflows": pv_cost / pv_mwh,
        "levelised_tariff": levelised_tariff,
        "NPV_via_identity": (levelised_tariff - case["lcoe_total"]) * pv_mwh,
        "IRR_real": irr(cf["net"].to_numpy(), cf["t"].to_numpy()),
        "discount_rate_real": float(case["r"]),
    }


def irr(net, t, lo=-0.5, hi=1.0):
    """Real IRR by bisection (NPV falls as the rate rises for a build-then-earn profile). NaN if no sign change."""
    f = lambda r: float((net * (1 + r) ** -t.astype(float)).sum())
    if f(lo) * f(hi) > 0:
        return float("nan")
    for _ in range(200):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if f(lo) * f(mid) > 0 else (lo, mid)
    return (lo + hi) / 2
