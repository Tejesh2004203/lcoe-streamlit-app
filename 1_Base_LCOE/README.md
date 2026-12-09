# 1_Base_LCOE: global LCOE model

Levelised cost of electricity (IEA/NEA 2020 method, with SSP-linked WACC after Hatton et al. 2026) for every country x technology x SSP x policy x year built.

```
1_Base_LCOE/
  1_Data_Inputs/     Data_1_image.xlsx (the one input book; every calculated cell is a live formula back to its SRC_ tabs) and README_DATA_1_IMAGE.md (how it was built and checked)
  2_Model/           the Python model (run.py is the entry point)
  3_Data_Outputs/    lcoe_results.csv / .xlsx, example_check.csv, run_log.md
```

## Run it

```
pip install -r 1_Base_LCOE/2_Model/requirements.txt     # once
python 1_Base_LCOE/2_Model/run.py                        # reads 1_Data_Inputs/Data_1_image.xlsx, writes 3_Data_Outputs/
python 1_Base_LCOE/2_Model/run.py "path/to/Data_1_image.xlsx"   # or point it at another copy of the book
```

If the book is edited in Excel, save it after it has calculated: Python reads stored values, not formulas. If any of the five checks fails, no results are written.

## Results table

`3_Data_Outputs/lcoe_results.csv`: 71,600 rows = 186 countries x 5 technologies (Solar PV, Onshore wind, Offshore wind, Hydropower, Gas CCGT; offshore wind exists in 151 countries only) x SSP1-5 x Strong/Weak policy x build years 2026, 2030, 2035, 2040, 2050, 2060, 2075, 2100. WACC case: CENTRAL. `run_log.md` records the book's SHA-256, the constants used with their sources, and the check results.

## Files in 2_Model, one job each

| File | Job |
|---|---|
| `config.py` | What to run (years, technologies, SSPs, policies, WACC case), paths, and which book tab feeds which input |
| `load_inputs.py` | Read the book's tabs into tidy tables (key columns + year + value) |
| `settings.py` | Read single constants (hours, MBtu/MWh, LHV/HHV, emission factor, deflator, inflation) with their sources |
| `assemble.py` | Line up every input for every case; real discount rate; carbon price to base-year USD |
| `lcoe.py` | The LCOE formula, summed year by year |
| `checks.py` | Five checks (complete inputs, case counts, definitions, closed-form vs year-by-year sums, worked example) |
| `write_outputs.py` | Results CSV, Excel, worked-example comparison, run log |
| `run.py` | Runs the steps in order |
| `npv.py`, `run_npv_example.py` | Starting point for the NPV/IRR investment tool (an input tariff must be supplied; example only) |

## Not in this repository

The raw source files behind `Data_1_image.xlsx` (IRENA, IEA, NREL ATB, IPCC AR6 database, IGU, Ember, ESMAP, FRED, CBO) are large (the IPCC file alone is about 870 MB) and stay local. Each SRC_ tab of the book says which source its numbers come from, and `README_DATA_1_IMAGE.md` lists them.
