"""The LCOE formula (LCOE_METHOD tab: IEA/NEA 2020 with the Hatton WACC), summed year by year.

Years: build -T+1..0 (OC/T each year), operation 1..n, decommissioning n+1..n+D.
Output E_t = CF x hours x (1-d)^(t-1) / 1000 MWh per kW. Every input is the build-year value.
"""
import numpy as np
import pandas as pd

PARTS = ["lcoe_capital", "lcoe_fixed_om", "lcoe_variable_om", "lcoe_fuel", "lcoe_carbon", "lcoe_decom"]


def lcoe(cases, const):
    """Six LCOE parts and the total (USD/MWh, base-year USD) for every case, same index as cases."""
    # One technology at a time keeps the year grid short (hydro's 80-year life only for hydro)
    return pd.concat(_lcoe(block, const) for _, block in cases.groupby("Technology")).loc[cases.index]


def _lcoe(cases, const):
    a = {c: cases[c].to_numpy(float)[:, None] for c in ["r", "OC", "FOM", "CF", "T", "n", "d", "decom_share", "D"]}
    t = np.arange(1 - int(a["T"].max()), int((a["n"] + a["D"]).max()) + 1)[None, :]
    disc = (1 + a["r"]) ** -t.astype(float)
    building = (t > -a["T"]) & (t <= 0)
    operating = (t >= 1) & (t <= a["n"])
    decommissioning = (t > a["n"]) & (t <= a["n"] + a["D"])

    output = np.where(operating, a["CF"] * const.hours_per_year / 1000 * (1 - a["d"]) ** (t - 1), 0.0)
    disc_output = (output * disc).sum(1)
    disc_build = (np.where(building, a["OC"] / a["T"], 0.0) * disc).sum(1)
    disc_fom = (np.where(operating, a["FOM"], 0.0) * disc).sum(1)
    disc_decom = (np.where(decommissioning, a["decom_share"] * a["OC"] / a["D"], 0.0) * disc).sum(1)

    # Fuel inputs are blank for technologies that burn no fuel, so their fuel and carbon cost is 0
    eta = cases["eta"]
    fuel = (cases["gas_price_hhv"] * const.mbtu_per_mwh / (const.lhv_hhv * eta)).fillna(0.0)
    carbon = (cases["carbon_price"] * cases["emission_factor"] / eta).fillna(0.0)

    out = pd.DataFrame({
        "disc_output_mwh_per_kw": disc_output,
        "lcoe_capital": disc_build / disc_output,
        "lcoe_fixed_om": disc_fom / disc_output,
        "lcoe_variable_om": cases["VOM"].to_numpy(float),
        "lcoe_fuel": fuel.to_numpy(float),
        "lcoe_carbon": carbon.to_numpy(float),
        "lcoe_decom": disc_decom / disc_output,
    }, index=cases.index)
    out["lcoe_total"] = out[PARTS].sum(1)
    return out
