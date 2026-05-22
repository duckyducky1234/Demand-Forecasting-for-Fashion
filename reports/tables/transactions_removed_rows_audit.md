# Transactions Removed Rows Audit

- Raw transaction row count: 6416827
- Current processed transaction row count: 6077200
- Expected processed transaction row count: 6077200
- Total removed rows: 339627
- Rows with multiple reasons: 798
- Explains current processed row count: True
- Recommendation: `regenerate_to_processed_v2`

## Removed Rows By Reason

- duplicate_within_file: 798
- duplicate_across_chunks: 0
- missing_invoice_id: 0
- missing_customer_id: 0
- missing_product_id: 0
- missing_store_id: 0
- invalid_date: 0
- quantity_zero_or_negative: 0
- unit_price_negative: 0
- line_total_negative: 339627

## Key Counts

- duplicate_within_file: 798
- duplicate_across_chunks: 0
- missing_invoice_id: 0
- missing_customer_id: 0
- missing_product_id: 0
- missing_store_id: 0

## Invalid Counts

- invalid_date: 0
- invalid_date_rows_in_removed_sample: 0
- quantity_parse_failed: 0
- unit_price_parse_failed: 0
- line_total_parse_failed: 0
- quantity_zero_or_negative: 0
- unit_price_negative: 0
- line_total_negative: 339627

## Sample Output

- Sample file: `C:\Users\Admin\Documents\Study\Intro to Data Science and AI\Demand-Forecasting-for-Fashion\reports\tables\transactions_removed_rows_sample.csv`
- Sample rows written: 1000
