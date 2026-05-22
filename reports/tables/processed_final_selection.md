# Processed Final Selection

- Selected decision: `replace_with_candidate`
- Final processed directory: `C:\Users\Admin\Documents\Study\Intro to Data Science and AI\Demand-Forecasting-for-Fashion\data\processed`
- Ready for M2 re-validation: True
- Candidate directory retained: False
- Legacy processed_v2 exists: False
- Final `data/processed` exists: True

## Why

- Reason: Candidate matches the audited row-removal expectation, preserves all business totals, and is produced by the safer refactored cleaner without destructive report deletion.

## Remaining Risks

- M2 validation should be rerun on the final `data/processed` selection before downstream work resumes.
- Negative `line_total` rows remain excluded from forecasting-ready transactions and are only retained via lightweight audit outputs.
