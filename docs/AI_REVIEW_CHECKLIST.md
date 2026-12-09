# AI attribution checklist (code files), audited 2026-11-29

Imperial AI policy: AI-generated code must be attributed, and you must be able to show your own review/changes. A header saying "Reviewed/modified by: <name>" is only true once you have actually reviewed the file. Nothing below has been filled in on your behalf.

Standard header (suggested for every file):
```
# AI attribution: initial version generated with Claude (Anthropic), <date>. Model: <model>.
# Reviewed/modified by: <your name> (date: <date>). What I changed / checked: <...>.
# Used for: <purpose>. Transcript: ai_transcripts/<file>.
```

| File | Header now | Still to do |
|---|---|---|
| model/assemble.py, checks.py, config.py, lcoe.py, load_inputs.py, run.py, settings.py, write_outputs.py | **None** (AI_USE_LOG lists them as AI-generated) | Add header; review |
| model/npv.py, model/run_npv_example.py | Header, reviewer `<your name>`, transcript placeholder | Fill reviewer; save transcript |
| app/app.py, app/engine.py | Header, reviewer `<name>`, transcript placeholder | Fill reviewer; save transcript |
| app/pages/1_UK_curtailment_model.py (new) | Header, reviewer blank | Fill reviewer; save transcript |
| UK MODEL/2_Data_Modification/build_uk_inputs.py | Header, no reviewer/transcript line | Add lines; review |
| UK MODEL/3_M1/M1_adj_lcoe_margin.py | Header, no reviewer/transcript line | Add lines; review |
| UK MODEL/4_M2/M2_adj_lcoe_margin.py | Header, reviewer blank | Fill reviewer; review (merged file, 2026-11-29) |
| UK MODEL/5_Sensitivity_Post2050/post2050_all_scenarios.py | Header, no reviewer/transcript line; scenario parameters are Claude's suggestions | Add lines; confirm you accept the +/-5 pp and fade assumptions |
| extension/adj_lcoe_germany.py, lcoe_annual_germany.py, npv_germany.py | Header, reviewer `<your name>`, transcript placeholder | Fill reviewer; save transcript |
| extension/file1_germany.py | None (one line, `print('hello world')`) | Delete or ignore |
| Claude outputs/uk_adj_lcoe_margin.py | Header, placeholder | Superseded: archive |
| data/build_data1_image.py | Missing from folder (AI_USE_LOG says it built Data_1_image.xlsx) | Locate or note in the log |

Excel workbooks: the results workbooks carry a Notes sheet ("Generated with Claude (Anthropic)"). Check the step-by-step workbooks (M1/M2), Data_1_image.xlsx, SYSTEM_COST_INPUTS.xlsx and the Germany files have the same note on a visible sheet.

Other open items from AI_USE_LOG.md: export transcripts to `ai_transcripts/`; fill the "Sources suggested by AI" table (verify each source exists and says what is claimed); add log entries for M2b, post2050_all_scenarios, the two HTML pages, the 2026-11-28 folder clean-up, the M2 refactor and the Streamlit UK page; write the acknowledgement notice after the reference list.
