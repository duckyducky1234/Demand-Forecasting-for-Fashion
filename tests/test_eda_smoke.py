from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from src.eda.report import generate_eda_report
from src.eda.summarize import (
    build_dataset_overview,
    build_eda_summary_payload,
    build_forecast_readiness,
    build_top_categories,
)


def make_fact_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "invoice_id": ["inv-1", "inv-2", "inv-3", "inv-4", "inv-5"],
            "line": [1, 1, 1, 1, 1],
            "date": pd.to_datetime(
                ["2024-01-01", "2024-01-08", "2024-01-15", "2024-01-22", "2024-01-29"]
            ),
            "week_start": pd.to_datetime(
                ["2024-01-01", "2024-01-08", "2024-01-15", "2024-01-22", "2024-01-29"]
            ),
            "month_start": pd.to_datetime(["2024-01-01"] * 5),
            "store_id": [1, 1, 2, 2, 3],
            "country": ["vn", "vn", "vn", "us", "us"],
            "city": ["hanoi", "hanoi", "hcm", "new york", "seattle"],
            "store_name": ["store a", "store a", "store b", "store c", "store d"],
            "latitude": [0.0] * 5,
            "longitude": [0.0] * 5,
            "product_id": [10, 10, 11, 12, 13],
            "category": ["tops", "tops", "tops", "bottoms", "bottoms"],
            "sub_category": ["tee", "tee", "shirt", "jeans", "jeans"],
            "description_en": ["tee", "tee", "shirt", "jeans", "jeans"],
            "product_color": ["blue", "blue", "white", "black", "black"],
            "product_sizes": ["m", "m", "l", "s", "m"],
            "color": ["blue", "blue", "white", "black", "black"],
            "employee_id": [1, 1, 2, 2, 3],
            "size": ["m", "m", "l", "s", "m"],
            "unit_price": [10.0, 12.0, 20.0, 25.0, 25.0],
            "quantity": [2, 1, 3, 1, 2],
            "discount": [0.0, 0.1, 0.2, 0.0, 0.3],
            "gross_revenue": [20.0, 12.0, 60.0, 25.0, 50.0],
            "discount_amount": [0.0, 1.2, 12.0, 0.0, 15.0],
            "line_total": [20.0, 10.8, 48.0, 25.0, 35.0],
            "gross_margin_estimate": [10.0, 4.8, 18.0, 9.0, 12.0],
            "currency": ["usd"] * 5,
            "currency_symbol": ["$"] * 5,
            "sku": ["a", "b", "c", "d", "e"],
            "transaction_type": ["sale"] * 5,
            "payment_method": ["cash", "card", "cash", "card", "cash"],
            "invoice_total": [20.0, 10.8, 48.0, 25.0, 35.0],
            "year": [2024] * 5,
            "month": [1] * 5,
            "day": [1, 8, 15, 22, 29],
            "weekday": [0] * 5,
            "hour": [10] * 5,
        }
    )


def make_weekly_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "week_start": pd.to_datetime(
                [
                    "2024-01-01",
                    "2024-01-08",
                    "2024-01-15",
                    "2024-01-22",
                    "2024-01-29",
                    "2024-02-05",
                ]
            ),
            "category": ["tops", "tops", "tops", "bottoms", "bottoms", "tops"],
            "sub_category": ["tee", "tee", "shirt", "jeans", "jeans", "tee"],
            "quantity": [2, 1, 3, 1, 2, 4],
            "revenue": [20.0, 10.8, 48.0, 25.0, 35.0, 40.0],
            "avg_unit_price": [10.0, 10.8, 16.0, 25.0, 17.5, 10.0],
            "avg_discount": [0.0, 0.1, 0.2, 0.0, 0.3, 0.0],
            "discount_rate": [0.0, 0.1, 0.2, 0.0, 0.3, 0.0],
            "transaction_count": [1, 1, 1, 1, 1, 1],
            "unique_stores": [1, 1, 1, 1, 1, 1],
            "unique_products": [1, 1, 1, 1, 1, 1],
            "gross_margin_estimate": [10.0, 4.8, 18.0, 9.0, 12.0, 20.0],
        }
    )


def make_monthly_frame() -> pd.DataFrame:
    return pd.DataFrame(
        {
            "month_start": pd.to_datetime(["2024-01-01", "2024-02-01"]),
            "category": ["tops", "bottoms"],
            "sub_category": ["tee", "jeans"],
            "quantity": [6, 3],
            "revenue": [78.8, 60.0],
            "avg_unit_price": [13.13, 20.0],
            "avg_discount": [0.1, 0.15],
            "discount_rate": [0.1, 0.12],
            "transaction_count": [4, 2],
            "unique_stores": [2, 2],
            "unique_products": [2, 2],
            "gross_margin_estimate": [32.8, 21.0],
        }
    )


def make_kpis_frame() -> pd.DataFrame:
    return pd.DataFrame(
        [
            {
                "revenue": 138.8,
                "quantity": 9.0,
                "orders": 5,
                "avg_order_value": 27.76,
                "discount_rate": 0.12,
                "top_category": "tops",
                "top_sub_category": "tee",
                "gross_margin_estimate": 53.8,
            }
        ]
    )


def test_eda_modules_import_and_basic_summary() -> None:
    fact = make_fact_frame()
    weekly = make_weekly_frame()
    monthly = make_monthly_frame()
    kpis = make_kpis_frame()

    overview = build_dataset_overview(fact, weekly, monthly, kpis)
    top_categories = build_top_categories(fact)
    payload = build_eda_summary_payload(fact, weekly, monthly, kpis)

    assert overview["total_revenue"] == 138.8
    assert overview["number_of_categories"] == 2
    assert not top_categories.empty
    assert "business_summary" in payload


def test_forecast_readiness_flags_enough_history_vs_sparse() -> None:
    weekly = pd.DataFrame(
        {
            "week_start": list(pd.date_range("2024-01-01", periods=30, freq="W-MON"))
            + list(pd.date_range("2024-01-01", periods=10, freq="2W-MON")),
            "category": ["tops"] * 30 + ["bottoms"] * 10,
            "sub_category": ["tee"] * 30 + ["jeans"] * 10,
            "quantity": [5] * 40,
            "revenue": [50.0] * 40,
            "avg_unit_price": [10.0] * 40,
            "avg_discount": [0.0] * 40,
            "discount_rate": [0.0] * 40,
            "transaction_count": [1] * 40,
            "unique_stores": [1] * 40,
            "unique_products": [1] * 40,
            "gross_margin_estimate": [20.0] * 40,
        }
    )

    readiness = build_forecast_readiness(weekly)
    ready_row = readiness.loc[(readiness["category"] == "tops") & (readiness["sub_category"] == "tee")].iloc[0]
    sparse_row = readiness.loc[(readiness["category"] == "bottoms") & (readiness["sub_category"] == "jeans")].iloc[0]

    assert bool(ready_row["enough_history"]) is True
    assert bool(sparse_row["sparse_series"]) is True
    assert sparse_row["weeks_observed"] < 26


def test_generate_eda_report_does_not_expose_pii(tmp_path: Path) -> None:
    marts_dir = tmp_path / "marts"
    reports_tables_dir = tmp_path / "reports" / "tables"
    reports_figures_dir = tmp_path / "reports" / "figures"
    reports_html_dir = tmp_path / "reports" / "html"
    marts_dir.mkdir(parents=True, exist_ok=True)

    fact = make_fact_frame()
    weekly = make_weekly_frame()
    monthly = make_monthly_frame()
    kpis = make_kpis_frame()

    fact.to_parquet(marts_dir / "fact_transactions_enriched.parquet", index=False)
    weekly.to_parquet(marts_dir / "weekly_category_demand.parquet", index=False)
    monthly.to_parquet(marts_dir / "monthly_category_demand.parquet", index=False)
    kpis.to_parquet(marts_dir / "dashboard_kpis.parquet", index=False)
    (marts_dir / "chatbot_safe_metrics.json").write_text(
        json.dumps({"overview": {"revenue": 138.8}, "top_categories_by_revenue": []}),
        encoding="utf-8",
    )

    outputs = generate_eda_report(
        marts_dir=marts_dir,
        reports_tables_dir=reports_tables_dir,
        reports_figures_dir=reports_figures_dir,
        reports_html_dir=reports_html_dir,
    )

    structured_paths = [
        outputs["eda_summary"],
        outputs["top_categories"],
        outputs["top_subcategories"],
        outputs["top_colors"],
        outputs["top_sizes"],
        outputs["top_stores"],
        outputs["forecast_readiness"],
        outputs["business_summary"],
    ]
    report_html = Path(outputs["eda_report_html"]).read_text(encoding="utf-8", errors="ignore")

    forbidden_structured_markers = [
        '"name":',
        '"email":',
        '"telephone":',
        '"date_of_birth":',
        ",name,",
        ",email,",
        ",telephone,",
        ",date_of_birth,",
    ]
    forbidden_report_markers = ['"email":', '"telephone":', '"date_of_birth":', ">email<", ">telephone<", ">date_of_birth<"]

    for path_str in structured_paths:
        content = Path(path_str).read_text(encoding="utf-8", errors="ignore")
        for marker in forbidden_structured_markers:
            assert marker not in content

    for marker in forbidden_report_markers:
        assert marker not in report_html
