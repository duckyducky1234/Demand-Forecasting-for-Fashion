import math
import pandas as pd
from hypothesis import given, strategies as st
from tests.test_validate import make_contract
from src.data.validate import validate_table_dataframe

@given(
    st.lists(st.floats(allow_nan=False, allow_infinity=False), min_size=1, max_size=50),
    st.lists(st.floats(min_value=0.01, max_value=10000.0, allow_nan=False, allow_infinity=False), min_size=1, max_size=50),
)
def test_fuzz_validate_table_dataframe(quantities: list[float], prices: list[float]) -> None:
    # Truncate lists to the same length
    min_len = min(len(quantities), len(prices))
    quantities = quantities[:min_len]
    prices = prices[:min_len]
    
    df = pd.DataFrame({
        "invoice_id": [f"A{i}" for i in range(min_len)],
        "line": list(range(min_len)),
        "quantity": quantities,
        "unit_price": prices,
        "date": ["2024-01-01"] * min_len,
    })
    
    contract = make_contract()
    result = validate_table_dataframe(df, contract)
    issue_codes = {issue["code"] for issue in result["issues"]}
    
    # We expect negative quantities to raise 'non_positive_values'
    if any(q <= 0 for q in quantities):
        assert "non_positive_values" in issue_codes
        
    # We expect negative prices to raise 'negative_values'
    if any(p < 0 for p in prices):
        assert "negative_values" in issue_codes
        
    # If all are positive and valid, there should be no issues for quantity/price
    if all(q > 0 for q in quantities) and all(p >= 0 for p in prices):
        assert "non_positive_values" not in issue_codes
        assert "negative_values" not in issue_codes
