from __future__ import annotations

import json
import logging
from pathlib import Path
from typing import Any

import pandas as pd

LOGGER = logging.getLogger(__name__)

ROOT_DIR = Path(__file__).resolve().parents[2]
PROCESSED_DIR = ROOT_DIR / "data" / "processed"
MARTS_DIR = ROOT_DIR / "data" / "marts"

CUSTOMER_PII_COLUMNS = {"name", "email", "telephone", "date_of_birth"}
FLOAT_TOLERANCE = 1e-6


def _week_start(series: pd.Series) -> pd.Series:
    normalized = pd.to_datetime(series).dt.normalize()
    return normalized - pd.to_timedelta(normalized.dt.weekday, unit="D")


def _month_start(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series).dt.to_period("M").dt.to_timestamp()


def _assert_no_pii_columns(df: pd.DataFrame, mart_name: str) -> None:
    found = sorted(CUSTOMER_PII_COLUMNS.intersection(df.columns))
    if found:
        raise ValueError(f"{mart_name} contains forbidden PII columns: {found}")


def build_fact_transactions_enriched(
    transactions: pd.DataFrame,
    products: pd.DataFrame,
    stores: pd.DataFrame,
) -> pd.DataFrame:
    product_lookup = products[
        [
            "product_id",
            "category",
            "sub_category",
            "description_en",
            "color",
            "sizes",
            "production_cost",
        ]
    ].rename(columns={"color": "product_color", "sizes": "product_sizes"})
    store_columns = [
        "store_id",
        "country",
        "city",
        "store_name",
        "latitude",
        "longitude",
    ]
    fact = transactions.merge(product_lookup, how="left", on="product_id", validate="many_to_one")
    fact = fact.merge(stores[store_columns], how="left", on="store_id", validate="many_to_one")
    if "customer_id" in fact.columns:
        fact = fact.drop(columns=["customer_id"])

    fact["week_start"] = _week_start(fact["date"])
    fact["month_start"] = _month_start(fact["date"])
    fact["gross_revenue"] = fact["unit_price"] * fact["quantity"]
    fact["discount_amount"] = fact["gross_revenue"] - fact["line_total"]
    fact["gross_margin_estimate"] = fact["line_total"] - (fact["production_cost"].fillna(0) * fact["quantity"])

    if "color" not in fact.columns:
        fact["color"] = pd.Series(pd.NA, index=fact.index, dtype="string")

    ordered_columns = [
        "invoice_id",
        "line",
        "date",
        "week_start",
        "month_start",
        "store_id",
        "country",
        "city",
        "store_name",
        "latitude",
        "longitude",
        "product_id",
        "category",
        "sub_category",
        "description_en",
        "product_color",
        "product_sizes",
        "color",
        "employee_id",
        "size",
        "unit_price",
        "quantity",
        "discount",
        "gross_revenue",
        "discount_amount",
        "line_total",
        "gross_margin_estimate",
        "currency",
        "currency_symbol",
        "sku",
        "transaction_type",
        "payment_method",
        "invoice_total",
        "year",
        "month",
        "day",
        "weekday",
        "hour",
    ]
    fact = fact[ordered_columns]
    _assert_no_pii_columns(fact, "fact_transactions_enriched")
    return fact


def aggregate_category_demand(fact: pd.DataFrame, date_column: str) -> pd.DataFrame:
    grouped = (
        fact.groupby([date_column, "category", "sub_category"], dropna=False)
        .agg(
            quantity=("quantity", "sum"),
            revenue=("line_total", "sum"),
            gross_revenue=("gross_revenue", "sum"),
            discount=("discount", "mean"),
            discount_amount=("discount_amount", "sum"),
            transaction_count=("invoice_id", "nunique"),
            unique_stores=("store_id", "nunique"),
            unique_products=("product_id", "nunique"),
            gross_margin_estimate=("gross_margin_estimate", "sum"),
        )
        .reset_index()
    )
    grouped["avg_unit_price"] = grouped["revenue"] / grouped["quantity"]
    grouped["avg_discount"] = grouped["discount"].fillna(0.0)
    grouped["discount_rate"] = grouped["discount_amount"] / grouped["gross_revenue"].where(grouped["gross_revenue"] != 0, pd.NA)
    grouped["discount_rate"] = grouped["discount_rate"].fillna(0.0)
    grouped = grouped.drop(columns=["discount", "gross_revenue", "discount_amount"])
    ordered_columns = [
        date_column,
        "category",
        "sub_category",
        "quantity",
        "revenue",
        "avg_unit_price",
        "avg_discount",
        "discount_rate",
        "transaction_count",
        "unique_stores",
        "unique_products",
        "gross_margin_estimate",
    ]
    grouped = grouped[ordered_columns].sort_values([date_column, "category", "sub_category"]).reset_index(drop=True)
    _assert_no_pii_columns(grouped, f"{date_column}_category_demand")
    return grouped


def build_dashboard_kpis(fact: pd.DataFrame) -> pd.DataFrame:
    revenue = float(fact["line_total"].sum())
    quantity = float(fact["quantity"].sum())
    orders = int(fact["invoice_id"].nunique())
    gross_revenue = float(fact["gross_revenue"].sum())
    discount_rate = float((fact["discount_amount"].sum() / gross_revenue) if gross_revenue else 0.0)
    top_category = (
        fact.groupby("category", dropna=False)["line_total"].sum().sort_values(ascending=False).index[0]
        if not fact.empty
        else None
    )
    top_sub_category = (
        fact.groupby("sub_category", dropna=False)["line_total"].sum().sort_values(ascending=False).index[0]
        if not fact.empty
        else None
    )
    kpis = pd.DataFrame(
        [
            {
                "revenue": revenue,
                "quantity": quantity,
                "orders": orders,
                "avg_order_value": float(revenue / orders) if orders else 0.0,
                "discount_rate": discount_rate,
                "top_category": top_category,
                "top_sub_category": top_sub_category,
                "gross_margin_estimate": float(fact["gross_margin_estimate"].sum()),
            }
        ]
    )
    _assert_no_pii_columns(kpis, "dashboard_kpis")
    return kpis


def build_chatbot_safe_metrics(
    fact: pd.DataFrame,
    weekly: pd.DataFrame,
    monthly: pd.DataFrame,
    dashboard_kpis: pd.DataFrame,
) -> dict[str, Any]:
    top_categories = (
        fact.groupby("category", dropna=False)["line_total"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
        .rename(columns={"line_total": "revenue"})
    )
    top_sub_categories = (
        fact.groupby(["category", "sub_category"], dropna=False)["line_total"]
        .sum()
        .sort_values(ascending=False)
        .head(10)
        .reset_index()
        .rename(columns={"line_total": "revenue"})
    )
    result = {
        "overview": dashboard_kpis.iloc[0].to_dict(),
        "date_range": {
            "min_date": fact["date"].min().isoformat(),
            "max_date": fact["date"].max().isoformat(),
            "weeks": int(weekly["week_start"].nunique()),
            "months": int(monthly["month_start"].nunique()),
        },
        "top_categories_by_revenue": top_categories.to_dict(orient="records"),
        "top_sub_categories_by_revenue": top_sub_categories.to_dict(orient="records"),
        "weekly_records": int(len(weekly)),
        "monthly_records": int(len(monthly)),
    }
    serialized = json.dumps(result)
    if any(term in serialized for term in ['"email"', '"telephone"', '"date_of_birth"', '"name"']):
        raise ValueError("chatbot_safe_metrics contains forbidden customer PII fields.")
    return result


def reconcile_marts(
    processed_transactions: pd.DataFrame,
    fact: pd.DataFrame,
    weekly: pd.DataFrame,
) -> dict[str, Any]:
    fact_row_count_match = len(fact) == len(processed_transactions)
    quantity_match = abs(float(fact["quantity"].sum()) - float(processed_transactions["quantity"].sum())) <= FLOAT_TOLERANCE
    revenue_match = abs(float(fact["line_total"].sum()) - float(processed_transactions["line_total"].sum())) <= FLOAT_TOLERANCE
    weekly_quantity_match = abs(float(weekly["quantity"].sum()) - float(fact["quantity"].sum())) <= FLOAT_TOLERANCE
    weekly_revenue_match = abs(float(weekly["revenue"].sum()) - float(fact["line_total"].sum())) <= FLOAT_TOLERANCE
    no_pii_in_marts = not CUSTOMER_PII_COLUMNS.intersection(fact.columns).union(
        CUSTOMER_PII_COLUMNS.intersection(weekly.columns)
    )
    return {
        "enriched_transaction_row_count_matches_processed": fact_row_count_match,
        "total_quantity_matches_processed": quantity_match,
        "total_revenue_matches_processed": revenue_match,
        "weekly_quantity_matches_enriched_fact": weekly_quantity_match,
        "weekly_revenue_matches_enriched_fact": weekly_revenue_match,
        "no_customer_pii_in_marts": no_pii_in_marts,
    }


def load_processed_inputs(processed_dir: Path = PROCESSED_DIR) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    transactions = pd.read_parquet(processed_dir / "transactions.parquet")
    products = pd.read_parquet(processed_dir / "products.parquet")
    stores = pd.read_parquet(processed_dir / "stores.parquet")
    return transactions, products, stores


def write_outputs(
    marts_dir: Path,
    fact: pd.DataFrame,
    weekly: pd.DataFrame,
    monthly: pd.DataFrame,
    dashboard_kpis: pd.DataFrame,
    chatbot_safe_metrics: dict[str, Any],
) -> dict[str, str]:
    marts_dir.mkdir(parents=True, exist_ok=True)
    paths = {
        "fact_transactions_enriched": marts_dir / "fact_transactions_enriched.parquet",
        "weekly_category_demand": marts_dir / "weekly_category_demand.parquet",
        "monthly_category_demand": marts_dir / "monthly_category_demand.parquet",
        "dashboard_kpis": marts_dir / "dashboard_kpis.parquet",
        "chatbot_safe_metrics": marts_dir / "chatbot_safe_metrics.json",
    }
    fact.to_parquet(paths["fact_transactions_enriched"], index=False)
    weekly.to_parquet(paths["weekly_category_demand"], index=False)
    monthly.to_parquet(paths["monthly_category_demand"], index=False)
    dashboard_kpis.to_parquet(paths["dashboard_kpis"], index=False)
    paths["chatbot_safe_metrics"].write_text(json.dumps(chatbot_safe_metrics, indent=2), encoding="utf-8")
    return {key: str(value) for key, value in paths.items()}


def build_marts(
    processed_dir: Path = PROCESSED_DIR,
    marts_dir: Path = MARTS_DIR,
) -> dict[str, Any]:
    transactions, products, stores = load_processed_inputs(processed_dir)
    fact = build_fact_transactions_enriched(transactions, products, stores)
    weekly = aggregate_category_demand(fact, "week_start")
    monthly = aggregate_category_demand(fact, "month_start")
    dashboard_kpis = build_dashboard_kpis(fact)
    chatbot_safe_metrics = build_chatbot_safe_metrics(fact, weekly, monthly, dashboard_kpis)
    reconciliation = reconcile_marts(transactions, fact, weekly)
    output_paths = write_outputs(marts_dir, fact, weekly, monthly, dashboard_kpis, chatbot_safe_metrics)
    return {
        "output_paths": output_paths,
        "row_counts": {
            "fact_transactions_enriched": int(len(fact)),
            "weekly_category_demand": int(len(weekly)),
            "monthly_category_demand": int(len(monthly)),
            "dashboard_kpis": int(len(dashboard_kpis)),
        },
        "reconciliation": reconciliation,
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    result = build_marts()
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
