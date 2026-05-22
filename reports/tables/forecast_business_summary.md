# Forecast Business Summary

The selected M6 model is `seasonal_naive_52` and its type is `baseline`. Selection reason: Selected seasonal_naive_52 because the ML model did not clearly beat the best baseline under the M6 selection rule.

Test summary:
- sMAPE: 0.1675
- WAPE: 0.1572
- MASE: 0.7409
- Bias: -65.54 (underforecast risk)

Best-performing category/subcategory series:
- children | baby (0-12 months): MAE 161.12, total actual 26,645, total forecast 25,434
- children | pajamas: MAE 164.33, total actual 26,797, total forecast 26,021
- children | coats: MAE 166.38, total actual 32,303, total forecast 30,864
- children | sweaters: MAE 214.21, total actual 35,104, total forecast 32,293
- masculine | accessories: MAE 228.62, total actual 40,286, total forecast 38,637

Worst-performing category/subcategory series:
- masculine | t-shirts and polos: MAE 731.67, total actual 85,547, total forecast 86,567
- masculine | shirts: MAE 701.79, total actual 84,618, total forecast 86,469
- feminine | shirts and blouses: MAE 686.71, total actual 84,286, total forecast 86,139
- feminine | dresses and jumpsuits: MAE 656.17, total actual 83,888, total forecast 85,916
- children | girl and boy (1-5 years, 6-14 years): MAE 601.79, total actual 33,744, total forecast 43,027

Limitation: this forecast is weekly demand at category/subcategory level, not an exact stock recommendation. Negative `line_total` transactions were excluded from demand forecasting because they likely represent returns, refunds, or accounting corrections.
