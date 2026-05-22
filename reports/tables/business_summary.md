# Business Summary

This EDA is generated from validated marts, not from raw source files. Total revenue is 776,060,522.62, total quantity sold is 6,686,124, and total orders/transactions are 4,337,270. The data spans 2023-01-01 to 2025-03-18, covering 3 categories, 21 subcategories, and 35 stores.

Top categories by revenue:
- feminine: revenue 360,907,756.46, quantity 3,215,951
- masculine: revenue 346,253,122.03, quantity 2,644,708
- children: revenue 68,899,644.13, quantity 825,465

Top subcategories by revenue:
- masculine - suits and blazers: revenue 80,481,820.55, quantity 302,694
- feminine - suits and sets: revenue 68,264,836.40, quantity 299,872
- masculine - coats and blazers: revenue 57,750,454.47, quantity 318,392

Discount behavior shows that 29.44% of lines were discounted, while discounted lines contributed 18.58% of revenue. This is useful for commercial monitoring, but it should not be treated as proof that discounts directly caused stronger sales.

Average unit price is 132.48, median unit price is 51.00, and estimated gross margin is 660,173,086.19. Small shop owners and distributors should focus on category groups that combine steady revenue with healthy margin.

For M6, 26 category/subcategory series have enough weekly history for initial forecasting, while 0 remain too sparse or too incomplete. The first forecasting scope should prioritize series with stronger weekly coverage and meaningful revenue.

Note: negative `line_total` transactions were excluded from demand forecasting because they represent negative revenue transactions, likely returns, refunds, or accounting corrections. This report does not expose customer PII such as name, email, telephone, or exact date of birth.
