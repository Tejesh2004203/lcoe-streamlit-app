"""Checks that must all pass before any result is written. Each returns (name, passed, detail)."""
import pandas as pd

from assemble import KEYS
from config import FUEL_TECHNOLOGY, INPUTS, POLICIES, SSPS, TECHNOLOGIES, WACC_CASE, YEARS

TOLERANCE = 1e-9  # relative; both sides are the same arithmetic, so only float rounding may differ
ALWAYS = [c for c, (_, _, fuel_only) in INPUTS.items() if not fuel_only] + ["wacc_nominal_pct", "inflation_pct", "r"]
FUEL_ONLY = [c for c, (_, _, fuel_only) in INPUTS.items() if fuel_only] + ["emission_factor"]


def _worst(a, b):
    """Largest relative difference of a from b (absolute where b is 0)."""
    return float(((a - b).abs() / b.abs().where(b != 0, 1.0)).max())


def complete(cases):
    fuel = cases["Technology"] == FUEL_TECHNOLOGY
    gaps = pd.concat([cases[ALWAYS].isna().sum(), cases.loc[fuel, FUEL_ONLY].isna().sum()])
    gaps = gaps[gaps > 0]
    return "Every case has every input", gaps.empty, "none missing" if gaps.empty else gaps.to_dict()


def counts(cases, not_applicable, n_countries):
    expected = n_countries * len(TECHNOLOGIES) * len(SSPS) * len(POLICIES) * len(YEARS)
    dupes = int(cases.duplicated(KEYS).sum())
    # A case marked not applicable must have no build cost in the book, otherwise a real plant would be dropped
    stray = int(not_applicable["OC"].notna().sum())
    ok = len(cases) + len(not_applicable) == expected and dupes == 0 and not stray
    na = not_applicable.groupby("Technology")["Code"].nunique().to_dict()
    return ("Case count, no duplicates, not-applicable cases empty", ok,
            f"{len(cases)} cases + {len(not_applicable)} not applicable (countries per technology {na}) "
            f"= {expected} expected; {dupes} duplicates; not-applicable rows with a build cost: {stray}")


def definitions(cases):
    """Bounds that follow from what each input is, not from judgement."""
    fuel = cases[cases["Technology"] == FUEL_TECHNOLOGY]
    rules = {
        "0 < CF <= 1": cases["CF"].between(0, 1, inclusive="right"),
        "0 < efficiency < 1": fuel["eta"].between(0, 1, inclusive="neither"),
        "0 <= d < 1": cases["d"].between(0, 1, inclusive="left"),
        "OC > 0": cases["OC"] > 0,
        "FOM, VOM >= 0": (cases[["FOM", "VOM"]] >= 0).all(axis=1),
        "gas price, carbon price >= 0": (fuel[["gas_price_hhv", "carbon_price"]] >= 0).all(axis=1),
        "T, n, D whole years >= 1": ((cases[["T", "n", "D"]] >= 1) & (cases[["T", "n", "D"]] % 1 == 0)).all(axis=1),
        "r > -1 and r != 0": (cases["r"] > -1) & (cases["r"] != 0),
    }
    bad = {k: int((~v).sum()) for k, v in rules.items() if not v.all()}
    return "Inputs within their definitions", not bad, bad or "all within"


def closed_form(cases, result, const):
    """Same LCOE by the annuity formulas EXAMPLE_LCOE uses; must equal the year-by-year sum."""
    r, n, T, D, d, OC = (cases[c] for c in ["r", "n", "T", "D", "d", "OC"])
    q = (1 - d) / (1 + r)
    output = cases["CF"] * const.hours_per_year / 1000 / (1 + r) * (1 - q ** n) / (1 - q)
    build = OC / T * ((1 + r) ** T - 1) / r
    fom = cases["FOM"] * (1 - (1 + r) ** -n) / r
    decom = cases["decom_share"] * OC / D * (1 + r) ** -n * (1 - (1 + r) ** -D) / r
    total = (build + fom + decom) / output + result[["lcoe_variable_om", "lcoe_fuel", "lcoe_carbon"]].sum(axis=1)
    worst = _worst(total, result["lcoe_total"])
    return "Closed-form sums equal year-by-year sums", worst < TOLERANCE, f"max relative difference {worst:.1e}"


EXAMPLE_ROWS = {"LCOE: capital": "lcoe_capital", "LCOE: fixed O&M": "lcoe_fixed_om",
                "LCOE: variable O&M": "lcoe_variable_om", "LCOE: fuel": "lcoe_fuel",
                "LCOE: carbon": "lcoe_carbon", "LCOE: decommissioning": "lcoe_decom", "LCOE total": "lcoe_total"}


def worked_example(book, cases, result):
    """Python vs the book's EXAMPLE_LCOE tab (its own country, year and policy), every part.
    Returns (check, comparison table)."""
    name = "EXAMPLE_LCOE matches"
    rows = {r[0]: r for r in book["EXAMPLE_LCOE"].iter_rows(values_only=True) if r and r[0] is not None}
    code, year, policy, wacc = (rows[k][1] for k in ("Country code", "Year built", "Policy", "WACC case"))
    if wacc != WACC_CASE:
        return (name, False, f"tab uses WACC {wacc}, run uses {WACC_CASE}"), None
    sel = (cases.Code == code) & (cases.Policy == policy) & (cases.Year == year)
    here = cases.loc[sel, ["Technology", "SSP"]].join(result.loc[sel])
    lines = []
    for j, (tech, ssp) in enumerate(zip(rows["Technology"], rows["SSP"])):
        if tech not in TECHNOLOGIES:
            continue
        hit = here[(here.Technology == tech) & (here.SSP == ssp)]
        for item, col in EXAMPLE_ROWS.items():
            lines.append({"Code": code, "Year": year, "Policy": policy, "Technology": tech, "SSP": ssp,
                          "Item": item, "Excel": rows[item][j], "Python": float(hit[col].iloc[0])})
    table = pd.DataFrame(lines)
    table["Difference"] = table["Python"] - table["Excel"]
    worst = _worst(table["Python"], table["Excel"])
    detail = f"{code} {year} {policy}: {len(table)} values, max relative difference {worst:.1e}"
    return (name, worst < TOLERANCE, detail), table
