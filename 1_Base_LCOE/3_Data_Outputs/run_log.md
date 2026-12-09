# LCOE run log

- Run at: 2026-11-03 20:47 UTC
- Data book: `1_Base_LCOE/1_Data_Inputs/Data_1_image.xlsx`
- Book last saved: 2026-11-02 21:46 UTC; SHA-256 `12d5f3137da20c4f060ba26f2fb4ac8ddbe54a5a379ed88bcfedf5c5c1fccaa3`
- WACC case: CENTRAL; cases computed: 71600

## Checks

| Check | Result | Detail |
|---|---|---|
| Every case has every input | PASS | none missing |
| Case count, no duplicates, not-applicable cases empty | PASS | 71600 cases + 2800 not applicable (countries per technology {'Offshore wind': 35}) = 74400 expected; 0 duplicates; not-applicable rows with a build cost: 0 |
| Inputs within their definitions | PASS | all within |
| Closed-form sums equal year-by-year sums | PASS | max relative difference 2.2e-15 |
| EXAMPLE_LCOE matches | PASS | IND 2050 Strong: 70 values, max relative difference 4.9e-15 |

## Constants read from the book

| Constant | Value | Where and source |
|---|---|---|
| base_year | 2026 | SETTINGS: Base price year for all costs | Project choice  |
| hours_per_year | 8760 | SETTINGS: Hours per year | Definition |
| mbtu_per_mwh | 3.412 | SETTINGS: MBtu per MWh | Unit conversion |
| lhv_hhv | 0.9 | SRC_RULES: Gas LHV / HHV ratio | IEA WEO 2025 cost dataset, Notes sheet: 'The difference between lower and higher heating value, based on IEA conventions, is 5% for coal and 10% for gas' (LHV = 0.9 x HHV) |
| emission_factor | 0.20196 | EMISSION_FACTOR: Gas CCGT | IPCC (2006) Guidelines Vol. 2 Ch. 2 Table 2.2 |
| carbon_dollar_year | 2018 | CARBON_PRICE unit row: 'USD/tCO2, 2018 USD' |
| inflation | 2026: 2, 2030: 2, 2035: 2, 2040: 2, 2050: 2, 2060: 2, 2075: 2, 2100: 2 | INFLATION: Main | CBO Long-Term Budget Outlook 2026 (PCE 2.0%, 2026-2056); Fed 2% goal |
| deflator | 2010: 89.632, 2011: 91.481, 2012: 93.185, 2013: 94.771, 2014: 96.421, 2015: 97.316, 2016: 98.241, 2017: 100, 2018: 102.291, 2019: 103.979, 2020: 105.377, 2021: 110.159, 2022: 118.026, 2023: 122.451, 2024: 125.587, 2025: 128.893, 2026: 132.425 | USD_DEFLATOR | BEA via FRED: A191RD3A086NBEA (annual), GDPDEF (2026) |

## Files

- lcoe_results.csv
- lcoe_results.xlsx
- example_check.csv
- run_log.md
