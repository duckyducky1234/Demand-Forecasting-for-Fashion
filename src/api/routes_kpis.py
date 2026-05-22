from __future__ import annotations

from fastapi import APIRouter

from src.api.dependencies import (
    ArtifactMissingError,
    MARTS_DIR,
    REPORTS_TABLES_DIR,
    build_error_response,
    build_success_response,
    safe_read_json,
    safe_read_parquet,
)

router = APIRouter(prefix="/api", tags=["kpis"])


@router.get("/kpis")
def get_kpis():
    try:
        kpis = safe_read_parquet(str(MARTS_DIR / "dashboard_kpis.parquet"))
        summary = safe_read_json(str(REPORTS_TABLES_DIR / "eda_summary.json"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    row = kpis.iloc[0].to_dict()
    data = {
        "total_revenue": row.get("revenue"),
        "total_quantity": row.get("quantity"),
        "total_orders": row.get("orders"),
        "average_order_value": row.get("avg_order_value"),
        "discount_rate": row.get("discount_rate"),
        "gross_margin_estimate": row.get("gross_margin_estimate"),
        "top_category": row.get("top_category"),
        "top_subcategory": row.get("top_sub_category"),
        "date_range": summary.get("dataset_overview", {}).get("date_range"),
    }
    return build_success_response(data=data, source="dashboard_kpis.parquet, eda_summary.json")
