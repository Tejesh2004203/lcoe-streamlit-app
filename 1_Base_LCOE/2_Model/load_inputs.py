"""Read Data_1_image.xlsx (stored values) into tidy tables: one row per key and year."""
import hashlib
import io

import openpyxl
import pandas as pd

from config import HEADER_ROW, INPUTS, MATURITY_TAB, WACC_CASE, YEARS

KEY_ORDER = ["Code", "Technology", "SSP", "Maturity level", "Policy"]


def table(book, tab):
    """The tab's table (header on HEADER_ROW) as a DataFrame."""
    rows = book[tab].iter_rows(min_row=HEADER_ROW, values_only=True)
    header = next(rows)
    return pd.DataFrame([r for r in rows if any(c is not None for c in r)], columns=header)


def label_rows(book, tab):
    """Rows 2-5 of a tab ('Unit', 'Source', ...) as {label: text}."""
    rows = book[tab].iter_rows(min_row=2, max_row=HEADER_ROW - 1, values_only=True)
    return {r[0]: r[1] for r in rows if r and r[0] is not None}


def long_table(book, tab, value_name):
    """Key columns + Year + value, for the study years, countries only (aggregates have Code 'N/A')."""
    df = table(book, tab)
    keys = [k for k in KEY_ORDER if k in df.columns]
    missing = [y for y in YEARS if y not in df.columns]
    if missing:
        raise ValueError(f"{tab}: year columns not found {missing}")
    df = df[df["Code"].notna() & (df["Code"] != "N/A")]
    out = df[keys + list(YEARS)].melt(id_vars=keys, var_name="Year", value_name=value_name)
    out["Year"] = out["Year"].astype(int)
    if out.duplicated(keys + ["Year"]).any():
        raise ValueError(f"{tab}: duplicate rows for the same key and year")
    return out


def load(path):
    """Tidy tables for every registered input, the WACC and maturity, plus the open book and its SHA-256."""
    data = path.read_bytes()
    book = openpyxl.load_workbook(io.BytesIO(data), read_only=True, data_only=True)
    tables = {col: long_table(book, tab, col) for col, (tab, _, _) in INPUTS.items()}
    tables["Maturity level"] = long_table(book, MATURITY_TAB, "Maturity level")
    tables["wacc_nominal_pct"] = long_table(book, f"WACC_{WACC_CASE}", "wacc_nominal_pct")
    tables["countries"] = table(book, "COUNTRY_MAP")[["Country", "Code", "Region"]]
    return book, tables, hashlib.sha256(data).hexdigest()
