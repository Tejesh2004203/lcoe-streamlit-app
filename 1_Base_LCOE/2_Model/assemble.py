"""Line up every input for every case: country x technology x SSP x policy x year built."""
import itertools

import pandas as pd

from config import FUEL_TECHNOLOGY, INPUTS, POLICIES, SSPS, TECHNOLOGIES, YEARS

KEYS = ["Code", "Technology", "SSP", "Policy", "Year"]


def _merge(cases, t):
    return cases.merge(t, on=[k for k in t.columns if k in cases.columns], how="left")


def assemble(tables, const):
    """All cases with every input; also the cases the book marks not applicable (blank maturity)."""
    grid = pd.DataFrame(itertools.product(tables["countries"]["Code"], TECHNOLOGIES, SSPS, POLICIES, YEARS),
                        columns=KEYS)
    cases = tables["countries"].merge(grid, on="Code")
    for col in INPUTS:
        cases = _merge(cases, tables[col])
    cases = _merge(cases, tables["Maturity level"])

    # Blank maturity marks "not applicable" in the book (e.g. offshore wind in landlocked countries)
    applicable = cases["Maturity level"].notna()
    not_applicable, cases = cases[~applicable], cases[applicable]

    cases = _merge(cases, tables["wacc_nominal_pct"])
    cases["inflation_pct"] = cases["Year"].map(const.inflation)
    cases["r"] = (1 + cases["wacc_nominal_pct"] / 100) / (1 + cases["inflation_pct"] / 100) - 1

    cases["carbon_price"] *= const.deflator[const.base_year] / const.deflator[const.carbon_dollar_year]
    cases["emission_factor"] = pd.Series(const.emission_factor, index=cases.index).where(
        cases["Technology"] == FUEL_TECHNOLOGY)
    return cases.reset_index(drop=True), not_applicable
