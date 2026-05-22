# Data Validation Report

- Overall status: `safe_for_m4_with_warnings`
- Generated at: `2026-05-12T09:23:03.750512+00:00`

## Summary

- Pass tables: 2
- Warn tables: 4
- Fail tables: 0

## Historical Cleaning Context

- Historical transaction rows removed: 339627
- Historical raw transaction rows: 6416827
- Historical processed transaction rows: 6077200

## customers

- Status: `warn`
- Raw rows: 1643306
- Processed rows: 1643306
- Row count difference: 0
- Cleaning report match: True
- PII columns: name, email, telephone, date_of_birth (forbidden for marts, api_responses, dashboard, chatbot)
- Placeholder "unknown": job_title=584185 (high)
- Issues:
  - [warning] placeholder_values: Placeholder value "unknown" found in processed data.

## discounts

- Status: `warn`
- Raw rows: 181
- Processed rows: 181
- Row count difference: 0
- Cleaning report match: True
- Placeholder "all": category=10 (medium), sub_category=10 (medium)
- Issues:
  - [warning] placeholder_values: Placeholder value "all" found in processed data.

## employees

- Status: `pass`
- Raw rows: 404
- Processed rows: 404
- Row count difference: 0
- Cleaning report match: True

## products

- Status: `warn`
- Raw rows: 17940
- Processed rows: 17940
- Row count difference: 0
- Cleaning report match: True
- Placeholder "unknown": color=12445 (high), sizes=2070 (high)
- Issues:
  - [warning] placeholder_values: Placeholder value "unknown" found in processed data.

## stores

- Status: `pass`
- Raw rows: 35
- Processed rows: 35
- Row count difference: 0
- Cleaning report match: True

## transactions

- Status: `warn`
- Raw rows: 6416827
- Processed rows: 6077200
- Row count difference: 339627
- Cleaning report match: True
- Placeholder "unknown": color=4120186 (high), size=391102 (medium)
- Issues:
  - [warning] placeholder_values: Placeholder value "unknown" found in processed data.
