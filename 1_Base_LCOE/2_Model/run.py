"""Run the LCOE model: load -> assemble -> LCOE -> checks -> write.

    python 1_Base_LCOE/2_Model/run.py                    # uses 1_Data_Inputs/Data_1_image.xlsx
    python 1_Base_LCOE/2_Model/run.py path/to/book.xlsx

The book must be saved after calculating (Excel: open, let it calculate, save), because
Python reads stored cell values, not formulas.
"""
import sys
from pathlib import Path

import checks
import write_outputs as out
from assemble import assemble
from config import DATA_BOOK, OUTPUT_DIR
from lcoe import lcoe
from load_inputs import load
from settings import load_constants


def main(book_path=DATA_BOOK):
    book_path = Path(book_path).resolve()
    book, tables, book_sha256 = load(book_path)
    const = load_constants(book)
    cases, not_applicable = assemble(tables, const)
    result = lcoe(cases, const)

    example_check, example_table = checks.worked_example(book, cases, result)
    book.close()
    results = [
        checks.complete(cases),
        checks.counts(cases, not_applicable, tables["countries"]["Code"].nunique()),
        checks.definitions(cases),
        checks.closed_form(cases, result, const),
        example_check,
    ]
    passed = all(ok for _, ok, _ in results)

    OUTPUT_DIR.mkdir(exist_ok=True)
    log = OUTPUT_DIR / "run_log.md"
    files = []
    if passed:
        table = out.results_table(cases, result)
        files = [OUTPUT_DIR / "lcoe_results.csv", OUTPUT_DIR / "lcoe_results.xlsx", OUTPUT_DIR / "example_check.csv"]
        table.to_csv(files[0], index=False)
        out.write_excel(table, const.base_year, files[1])
        example_table.to_csv(files[2], index=False)
    out.write_log(log, book_path, book_sha256, const, results, len(cases), files + [log])

    for name, ok, detail in results:
        print(f"{'PASS' if ok else 'FAIL'}  {name}: {detail}")
    if not passed:
        sys.exit(f"A check failed: no results written. See {log}")
    print(f"Wrote {len(cases)} LCOEs to {OUTPUT_DIR}")


if __name__ == "__main__":
    main(*sys.argv[1:2])
