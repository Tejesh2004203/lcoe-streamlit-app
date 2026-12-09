"""Write results: master CSV, readable Excel, worked-example comparison, run log."""
from datetime import datetime, timezone

import pandas as pd

from config import INPUTS, WACC_CASE
from lcoe import PARTS

ID_COLS = ["Country", "Code", "Region", "Technology", "SSP", "Policy", "Year", "Maturity level"]
UNITS = {
    "wacc_nominal_pct": f"% per year, nominal after tax (Hatton WACC_{WACC_CASE})",
    "inflation_pct": "% per year", "r": "fraction per year, real",
    **{col: unit for col, (_, unit, _) in INPUTS.items()},
    "emission_factor": "tCO2/MWh fuel, LHV",
    "disc_output_mwh_per_kw": "MWh per kW, discounted",
    **{p: "USD/MWh" for p in PARTS}, "lcoe_total": "USD/MWh",
}
INPUT_COLS = [c for c in UNITS if c not in PARTS and c not in ("disc_output_mwh_per_kw", "lcoe_total")]


def results_table(cases, result):
    return cases[ID_COLS + INPUT_COLS].join(result)


def write_excel(results, base_year, path):
    readme = pd.DataFrame([
        ("What", f"LCOE by country, technology, SSP, Hatton policy and year built, {base_year} USD"),
        ("Method", "Data_1_image LCOE_METHOD tab: IEA/NEA (2020) with the Hatton WACC; inputs at build-year values"),
        ("Full table", "lcoe_results.csv: every input and the six LCOE parts per case"),
        ("Technology tabs", "LCOE total, USD/MWh; columns are SSP and year built"),
    ] + list(UNITS.items()), columns=["Item", "Meaning / unit"])
    with pd.ExcelWriter(path, engine="openpyxl") as xl:
        readme.to_excel(xl, sheet_name="README", index=False)
        for tech, block in results.groupby("Technology", sort=False):
            wide = block.pivot_table(index=["Country", "Code", "Region", "Policy"], columns=["SSP", "Year"],
                                     values="lcoe_total", aggfunc="first")
            wide.columns = [f"{s} {y}" for s, y in wide.columns]
            wide.reset_index().to_excel(xl, sheet_name=tech, index=False)


def write_log(path, book_path, book_sha256, const, checks, n_cases, files):
    modified = datetime.fromtimestamp(book_path.stat().st_mtime, timezone.utc)
    lines = [
        "# LCOE run log", "",
        f"- Run at: {datetime.now(timezone.utc):%Y-%m-%d %H:%M} UTC",
        f"- Data book: `{book_path}`",
        f"- Book last saved: {modified:%Y-%m-%d %H:%M} UTC; SHA-256 `{book_sha256}`",
        f"- WACC case: {WACC_CASE}; cases computed: {n_cases}", "",
        "## Checks", "", "| Check | Result | Detail |", "|---|---|---|",
        *[f"| {name} | {'PASS' if ok else 'FAIL'} | {detail} |" for name, ok, detail in checks], "",
        "## Constants read from the book", "", "| Constant | Value | Where and source |", "|---|---|---|",
    ]
    for name, src in const.sources.items():
        value = getattr(const, name)
        if isinstance(value, dict):
            value = ", ".join(f"{y}: {v:g}" for y, v in value.items())
        lines.append(f"| {name} | {value} | {src} |")
    lines += ["", "## Files", "", *[f"- {f.name}" for f in files]]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
