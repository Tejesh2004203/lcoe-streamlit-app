# Code generated with the help of Claude (Anthropic; Sonnet and Opus models). Output reviewed by Karthik and Tejesh.
"""Build UK_Model_Inputs.xlsx: the ONLY data file read by the M1 and M2 scripts.

Pulls the relevant rows out of the raw sources in ../1_Data_Inputs and writes them unchanged (no maths) into one workbook:

  FES_ES1            NESO FES 2025 Data Workbook V006, sheet ES1: the four pathways (Ten Year Forecast excluded), rows
                     Generation (TWh) and Curtailment (TWh), all technologies, 2024-2050. Column ES1_row = row in the source sheet.
  FES_ED1_Demand     same workbook, sheet ED1: 'GBFES System Demand: Total', Annual [Fiscal], GWh, four pathways.
  ORIT_Prices        Octopus Renewables Infrastructure Trust H1 2026 results: GB baseload price and capture-price discounts.
  Ueckerdt_Gamma_EU  Ueckerdt et al. Table 5, Europe, gamma column (polynomial coefficients).
  README             sources, row counts, checks.

Run:  python build_uk_inputs.py            (from any folder; paths are relative to this file)
Checks done on every run: curtailment rows reproduce the rows already used in FES2025_Curtailment_Rates_by_Technology.xlsx
(sheet Raw_Data, same ES1 row numbers); ORIT numbers equal the published table in ORIT_GB_Capture_Prices_H1_2026.xlsx.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
INPUT_DIR = HERE.parent / "1_Data_Inputs"
FES_DATA = INPUT_DIR / "FES2025_Data_Workbook_V006.xlsx"
FES_CURT = INPUT_DIR / "FES2025_Curtailment_Rates_by_Technology.xlsx"
ORIT = INPUT_DIR / "ORIT_GB_Capture_Prices_H1_2026.xlsx"
OUT = HERE / "UK_Model_Inputs.xlsx"

PATHWAYS = ["Holistic Transition", "Electric Engagement", "Hydrogen Evolution", "Falling Behind"]
ES1_VARIABLES = ["Generation (TWh)", "Curtailment (TWh)"]
ES1_HEADER_ROW = 8          # 0-based header row in the sheet (Excel row 9); first data row is Excel row 10
DEMAND_ITEM, DEMAND_BASIS = "GBFES System Demand: Total", "Annual [Fiscal]"

# Ueckerdt et al. (accepted manuscript) Table 5, Europe, gamma column, printed p.39. gamma(x, y) = sum a_ij x^i y^j,
# x = wind share, y = solar share (fractions).
GAMMA_COEF = dict(a10=0.048, a01=0.017, a20=-0.220, a11=-0.191, a02=-0.046, a30=0.336, a21=0.556, a12=0.191, a03=0.309)


def year_cols(df):
    return [c for c in df.columns if isinstance(c, (int, np.integer))]


def extract_es1():
    es1 = pd.read_excel(FES_DATA, sheet_name="ES1", header=ES1_HEADER_ROW, usecols="G:AM")
    es1.insert(0, "ES1_row", es1.index + ES1_HEADER_ROW + 2)
    out = es1[es1["Pathway"].isin(PATHWAYS) & es1["Variable"].isin(ES1_VARIABLES)].copy()
    out["Pathway"] = pd.Categorical(out["Pathway"], PATHWAYS, ordered=True)
    out = out.sort_values(["Pathway", "Variable", "ES1_row"]).reset_index(drop=True)
    out["Pathway"] = out["Pathway"].astype(str)
    return out


def check_against_curtailment_file(es1):
    """Wind/solar curtailment rows must equal the rows in FES2025_Curtailment_Rates_by_Technology.xlsx (Raw_Data)."""
    raw = pd.read_excel(FES_CURT, sheet_name="Raw_Data", header=4)
    raw = raw[raw["Pathway"].isin(PATHWAYS)].set_index("ES1 row")
    mine = es1.set_index("ES1_row").loc[raw.index]
    yrs = year_cols(raw)
    assert (raw["Pathway"] == mine["Pathway"]).all() and (raw["Variable"] == mine["Variable"]).all() \
        and (raw["Technology"] == mine["Type"]).all() and (raw["Connection"] == mine["Connection"]).all(), "ES1 rows do not line up"
    diff = np.nanmax(np.abs(raw[yrs].to_numpy(float) - mine[yrs].to_numpy(float)))
    assert diff < 1e-9, f"ES1 values differ from the curtailment file by {diff:.2e}"
    return len(raw), diff


def extract_ed1():
    ed1 = pd.read_excel(FES_DATA, sheet_name="ED1", header=4)
    d = ed1[(ed1["Data item"] == DEMAND_ITEM) & (ed1["Peak/ Annual/ Minimum"] == DEMAND_BASIS) & ed1["Pathway"].isin(PATHWAYS)]
    keep = ["Data item", "Unit", "Pathway", "Peak/ Annual/ Minimum"] + year_cols(d)
    d = d[keep].copy()
    d["Pathway"] = pd.Categorical(d["Pathway"], PATHWAYS, ordered=True)
    d = d.sort_values("Pathway").reset_index(drop=True)
    d["Pathway"] = d["Pathway"].astype(str)
    assert len(d) == len(PATHWAYS), f"expected one demand row per pathway, got {len(d)}"
    return d


def extract_orit():
    raw = pd.read_excel(ORIT, sheet_name="Inputs", header=None)
    hdr = raw.index[raw[0] == "Variable"][0]
    t = raw.iloc[hdr:].reset_index(drop=True)
    t.columns = t.iloc[0]
    t = t.iloc[1:].reset_index(drop=True)
    t.columns = [str(c) for c in t.columns]
    for c in t.columns[2:]:
        t[c] = t[c].astype(float)
    assert len(t) == 4, "expected baseload + three capture discounts"
    return t


def main():
    for p in (FES_DATA, FES_CURT, ORIT):
        if not p.exists():
            sys.exit(f"missing input: {p}")
    es1 = extract_es1()
    n_chk, diff = check_against_curtailment_file(es1)
    ed1 = extract_ed1()
    orit = extract_orit()
    coef = pd.DataFrame([(k, v) for k, v in GAMMA_COEF.items()], columns=["coefficient", "value"])
    readme = pd.DataFrame({"Item": [
        "Purpose", "Raw sources (../1_Data_Inputs)", "FES_ES1", "FES_ED1_Demand", "ORIT_Prices", "Ueckerdt_Gamma_EU", "Checks", "Used by", "Rebuild"],
        "Detail": [
        "Single input workbook for the UK curtailment-adjusted LCOE and margin scripts (M1 and M2). Values are copied from the sources, not modified.",
        "FES2025_Data_Workbook_V006.xlsx (NESO FES 2025); FES2025_Curtailment_Rates_by_Technology.xlsx (extract + observed data, checked only); ORIT_GB_Capture_Prices_H1_2026.xlsx (ORIT H1 2026 results, 22 Sep 2026).",
        f"ES1, four pathways, Generation and Curtailment (TWh), all technologies: {len(es1)} rows. ES1_row = row in the source sheet.",
        f"ED1, '{DEMAND_ITEM}', {DEMAND_BASIS}, GWh: {len(ed1)} rows (one per pathway). Used for the load-based Ueckerdt shares in M2.",
        "GB baseload price (real 2026 GBP/MWh) and capture-price discount to baseload by technology, five periods 2026-2050. Verify against the original ORIT PDF before citing.",
        "Europe, gamma column, Table 5 of Ueckerdt et al. (accepted manuscript), printed p.39.",
        f"{n_chk} wind/solar rows equal the curtailment-rates file (max abs diff {diff:.1e}). ORIT table read back from the source workbook.",
        "3_M1/M1_adj_lcoe_margin.py, 4_M2/M2_adj_lcoe_margin.py, 5_Sensitivity_Post2050/post2050_sensitivity.py (via the two above).",
        "python build_uk_inputs.py"]})
    with pd.ExcelWriter(OUT, engine="openpyxl") as w:
        readme.to_excel(w, sheet_name="README", index=False)
        es1.to_excel(w, sheet_name="FES_ES1", index=False)
        ed1.to_excel(w, sheet_name="FES_ED1_Demand", index=False)
        orit.to_excel(w, sheet_name="ORIT_Prices", index=False)
        coef.to_excel(w, sheet_name="Ueckerdt_Gamma_EU", index=False)
        for ws in w.book.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                ws.column_dimensions[col[0].column_letter].width = min(60, max(10, max(len(str(c.value or "")) for c in col[:50]) + 2))
    print(f"Wrote {OUT}  (ES1 {len(es1)} rows, ED1 {len(ed1)} rows; check vs curtailment file: {n_chk} rows, max diff {diff:.1e})")


if __name__ == "__main__":
    main()
