"""Single-value constants, each read from its cell in the book together with its source text."""
import re
from dataclasses import dataclass

from load_inputs import label_rows, table


@dataclass(frozen=True)
class Constants:
    base_year: int
    hours_per_year: float
    mbtu_per_mwh: float
    lhv_hhv: float           # LHV = lhv_hhv x HHV
    emission_factor: float   # tCO2 per MWh of fuel, LHV
    carbon_dollar_year: int
    inflation: dict          # year -> % per year
    deflator: dict           # year -> index
    sources: dict            # constant -> "TAB: row | citation"


def _rows(book, tab, label_col):
    df = table(book, tab)
    if df[label_col].duplicated().any():
        raise ValueError(f"{tab}: duplicate '{label_col}' labels")
    return df.set_index(label_col)


def load_constants(book):
    settings = _rows(book, "SETTINGS", "Setting")
    rules = _rows(book, "SRC_RULES", "Item")
    emission = _rows(book, "EMISSION_FACTOR", "Technology")
    picks = {  # constant -> (tab name, its table, row label)
        "base_year": ("SETTINGS", settings, "Base price year for all costs"),
        "hours_per_year": ("SETTINGS", settings, "Hours per year"),
        "mbtu_per_mwh": ("SETTINGS", settings, "MBtu per MWh"),
        "lhv_hhv": ("SRC_RULES", rules, "Gas LHV / HHV ratio"),
        "emission_factor": ("EMISSION_FACTOR", emission, "Gas CCGT"),
    }
    values = {k: df.loc[label, "Value"] for k, (_, df, label) in picks.items()}
    sources = {k: f"{tab}: {label} | {df.loc[label, 'Source']}" for k, (tab, df, label) in picks.items()}

    carbon_unit = label_rows(book, "CARBON_PRICE")["Unit"]
    carbon_year = re.search(r"(\d{4}) USD", carbon_unit)
    if carbon_year is None:
        raise ValueError(f"CARBON_PRICE: no dollar year in unit '{carbon_unit}'")
    deflator = table(book, "USD_DEFLATOR").iloc[0]
    inflation = table(book, "INFLATION").set_index("Case").loc["Main"]
    sources |= {
        "carbon_dollar_year": f"CARBON_PRICE unit row: '{carbon_unit}'",
        "inflation": f"INFLATION: Main | {inflation['Source']}",
        "deflator": f"USD_DEFLATOR | {deflator['Source']}",
    }
    return Constants(
        base_year=int(values["base_year"]),
        hours_per_year=values["hours_per_year"],
        mbtu_per_mwh=values["mbtu_per_mwh"],
        lhv_hhv=values["lhv_hhv"],
        emission_factor=values["emission_factor"],
        carbon_dollar_year=int(carbon_year.group(1)),
        inflation={k: v for k, v in inflation.items() if isinstance(k, int)},
        deflator={k: v for k, v in deflator.items() if isinstance(k, int)},
        sources=sources,
    )
