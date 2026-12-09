# AI attribution: initial version generated with Claude (Anthropic), 2026-11-07.
# Reviewed/modified by: <your name>. Used for: Python code support. Transcript: ai_transcripts/<file>.
"""One worked NPV: India, build year 2030, SSP1.

    python model/run_npv_example.py                                  # Solar PV, Strong policy
    python model/run_npv_example.py --tariff 30 --escalator 0.01     # your own tariff (real USD/MWh) and real growth

Reads 3_Data_Outputs/lcoe_results.csv (run 2_Model/run.py first). The tariff is an INPUT you must source (PPA/auction
data); the default below is only a placeholder so the code runs, it is not a finding.
"""
import argparse
from pathlib import Path

import pandas as pd

from npv import cash_flows, summary

p = argparse.ArgumentParser()
p.add_argument("--code", default="IND"); p.add_argument("--year", type=int, default=2030)
p.add_argument("--ssp", default="SSP1"); p.add_argument("--tech", default="Solar PV")
p.add_argument("--policy", default="Strong")
p.add_argument("--tariff", type=float, default=None, help="real USD/MWh in first operating year; default = LCOE (NPV 0)")
p.add_argument("--escalator", type=float, default=0.0, help="real tariff growth per operating year")
p.add_argument("--results", default=str(Path(__file__).resolve().parent.parent / "3_Data_Outputs" / "lcoe_results.csv"))
a = p.parse_args()

d = pd.read_csv(a.results)
row = d[(d.Code == a.code) & (d.Year == a.year) & (d.SSP == a.ssp) & (d.Technology == a.tech) & (d.Policy == a.policy)]
assert len(row) == 1, f"expected 1 case, found {len(row)}"
case = row.iloc[0]
tariff = case["lcoe_total"] if a.tariff is None else a.tariff

cf = cash_flows(case, tariff, a.escalator)
s = summary(case, cf)
pd.set_option("display.width", 200)
print(f"{a.code} {a.year} {a.ssp} {a.tech} {a.policy}: tariff {tariff:.2f} USD/MWh, real escalator {a.escalator:.1%}")
for k, v in s.items():
    print(f"  {k:22s} {v:12.4f}")
print(cf.head(5).round(3).to_string(index=False)); print("..."); print(cf.tail(4).round(3).to_string(index=False))
