# Negative Line Total Business Audit

- Interpretation: negative `line_total` rows are treated as negative-revenue transactions such as returns, refunds, or corrections unless future business rules refine this.
- Raw negative-line-total row count: 339627
- Raw negative-line-total total quantity: 373947.0
- Raw negative-line-total total line_total: -43315647.63000004
- Forecasting-ready `data/processed/transactions.parquet` excludes these rows to preserve the audited cleaning behavior.
- Summary CSV: `C:\Users\Admin\Documents\Study\Intro to Data Science and AI\Demand-Forecasting-for-Fashion\reports\tables\negative_line_total_summary.csv`
