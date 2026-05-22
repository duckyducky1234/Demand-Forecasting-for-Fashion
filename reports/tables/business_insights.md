# Business Insights

## Growth summary
- children | girl and boy (1-5 years, 6-14 years): week-over-week quantity growth 619.17%, trend volatile
- masculine | t-shirts and polos: week-over-week quantity growth 97.34%, trend volatile
- masculine | shirts: week-over-week quantity growth 94.44%, trend volatile
- feminine | dresses and jumpsuits: week-over-week quantity growth 92.17%, trend volatile
- feminine | shirts and blouses: week-over-week quantity growth 89.96%, trend volatile

## Declining summary
- children | pajamas: week-over-week quantity change -7.31%, trend growing
- feminine | lingerie and pajamas: week-over-week quantity change -7.04%, trend declining
- masculine | accessories: week-over-week quantity change -5.37%, trend declining
- feminine | sportswear: week-over-week quantity change -3.55%, trend stable
- feminine | accessories: week-over-week quantity change -3.37%, trend stable

## Discount behavior
- children: quantity lift 135.95%, interpretation positive_association
- masculine: quantity lift 18.23%, interpretation positive_association
- feminine: quantity lift 11.09%, interpretation mixed_association

## Price and margin
- masculine | sportswear: estimated gross margin rate 86.79%, price tier mixed
- masculine | suits and blazers: estimated gross margin rate 86.59%, price tier mixed
- masculine | t-shirts and polos: estimated gross margin rate 86.50%, price tier mixed
- masculine | coats and blazers: estimated gross margin rate 86.50%, price tier mixed
- children | baby (0-12 months): estimated gross margin rate 86.44%, price tier mixed

## Forecast planning signals
- feminine | coats and blazers: forecast 2,979, attention high_priority, reliability high
- children | girl and boy (1-5 years, 6-14 years): forecast 13,650, attention high_priority, reliability medium
- masculine | t-shirts and polos: forecast 9,286, attention high_priority, reliability medium
- feminine | shirts and blouses: forecast 9,017, attention high_priority, reliability medium
- feminine | dresses and jumpsuits: forecast 8,986, attention high_priority, reliability medium
- masculine | shirts: forecast 8,952, attention high_priority, reliability medium
- feminine | sweaters and knitwear: forecast 2,904, attention high_priority, reliability medium
- feminine | skirts and shorts: forecast 2,881, attention high_priority, reliability medium
- feminine | t-shirts and tops: forecast 2,855, attention high_priority, reliability medium
- masculine | sweaters and sweatshirts: forecast 2,829, attention high_priority, reliability medium

## Model note
- seasonal_naive_52 was selected because the ML model did not clearly beat the best baseline on sMAPE, WAPE, and MASE.

## Warnings
- Forecast output is weekly category/subcategory demand, not an exact SKU-level stock recommendation.
- Discount lift is descriptive association, not causal proof.
- Negative line_total transactions were excluded from demand forecasting because they likely represent returns, refunds, or corrections.
- Customer PII is not exposed in this analytics layer.
