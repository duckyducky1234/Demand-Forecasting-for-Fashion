from __future__ import annotations

import json

import pandas as pd

from src.data.build_marts import (
    aggregate_category_demand,
    build_chatbot_safe_metrics,
    build_dashboard_kpis,
    build_fact_transactions_enriched,
    reconcile_marts,
)


def make_inputs() -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    transactions = pd.DataFrame(
        {
            "invoice_id": ["inv-1", "inv-1", "inv-2"],
            "line": [1, 2, 1],
            "date": pd.to_datetime(["2024-01-01", "2024-01-01", "2024-01-08"]),
            "store_id": [1, 1, 2],
            "product_id": [10, 11, 10],
            "employee_id": [100, 100, 101],
            "customer_id": [1000, 1000, 1001],
            "size": ["m", "l", "m"],
            "unit_price": [10.0, 20.0, 10.0],
            "quantity": [2, 1, 3],
            "discount": [0.0, 0.1, 0.0],
            "line_total": [20.0, 18.0, 30.0],
            "currency": ["usd", "usd", "usd"],
            "currency_symbol": ["$", "$", "$"],
            "sku": ["sku-1", "sku-2", "sku-1"],
            "transaction_type": ["sale", "sale", "sale"],
            "payment_method": ["card", "card", "cash"],
            "invoice_total": [38.0, 38.0, 30.0],
            "year": [2024, 2024, 2024],
            "month": [1, 1, 1],
            "day": [1, 1, 8],
            "weekday": [0, 0, 0],
            "hour": [10, 10, 12],
        }
    )
    products = pd.DataFrame(
        {
            "product_id": [10, 11],
            "category": ["tops", "tops"],
            "sub_category": ["tshirt", "shirt"],
            "description_en": ["Basic Tee", "Dress Shirt"],
            "color": ["blue", "white"],
            "sizes": ["m", "l"],
            "production_cost": [4.0, 8.0],
        }
    )
    stores = pd.DataFrame(
        {
            "store_id": [1, 2],
            "country": ["us", "ca"],
            "city": ["new york", "toronto"],
            "store_name": ["store a", "store b"],
            "latitude": [40.0, 43.0],
            "longitude": [-73.0, -79.0],
        }
    )
    return transactions, products, stores


def test_build_fact_transactions_enriched_excludes_customer_pii() -> None:
    transactions, products, stores = make_inputs()
    fact = build_fact_transactions_enriched(transactions, products, stores)
    assert "customer_id" not in fact.columns
    assert len(fact) == len(transactions)
    assert {"category", "sub_category", "country", "gross_margin_estimate", "week_start"} <= set(fact.columns)


def test_aggregate_category_demand_reconciles_to_fact() -> None:
    transactions, products, stores = make_inputs()
    fact = build_fact_transactions_enriched(transactions, products, stores)
    weekly = aggregate_category_demand(fact, "week_start")
    assert float(weekly["quantity"].sum()) == float(fact["quantity"].sum())
    assert float(weekly["revenue"].sum()) == float(fact["line_total"].sum())
    assert {"avg_unit_price", "avg_discount", "discount_rate", "gross_margin_estimate"} <= set(weekly.columns)


def test_build_dashboard_kpis_returns_expected_metrics() -> None:
    transactions, products, stores = make_inputs()
    fact = build_fact_transactions_enriched(transactions, products, stores)
    kpis = build_dashboard_kpis(fact)
    assert len(kpis) == 1
    assert kpis.iloc[0]["orders"] == 2
    assert kpis.iloc[0]["revenue"] == 68.0
    assert kpis.iloc[0]["top_category"] == "tops"


def test_build_chatbot_safe_metrics_is_aggregated_only() -> None:
    transactions, products, stores = make_inputs()
    fact = build_fact_transactions_enriched(transactions, products, stores)
    weekly = aggregate_category_demand(fact, "week_start")
    monthly = aggregate_category_demand(fact, "month_start")
    kpis = build_dashboard_kpis(fact)
    metrics = build_chatbot_safe_metrics(fact, weekly, monthly, kpis)
    serialized = json.dumps(metrics)
    assert "email" not in serialized
    assert "telephone" not in serialized
    assert metrics["overview"]["revenue"] == 68.0


def test_reconcile_marts_flags_matching_totals() -> None:
    transactions, products, stores = make_inputs()
    fact = build_fact_transactions_enriched(transactions, products, stores)
    weekly = aggregate_category_demand(fact, "week_start")
    reconciliation = reconcile_marts(transactions, fact, weekly)
    assert reconciliation["enriched_transaction_row_count_matches_processed"] is True
    assert reconciliation["total_quantity_matches_processed"] is True
    assert reconciliation["total_revenue_matches_processed"] is True
    assert reconciliation["weekly_quantity_matches_enriched_fact"] is True
    assert reconciliation["weekly_revenue_matches_enriched_fact"] is True
    assert reconciliation["no_customer_pii_in_marts"] is True
