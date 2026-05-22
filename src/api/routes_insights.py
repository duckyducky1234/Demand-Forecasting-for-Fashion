from __future__ import annotations

from fastapi import APIRouter, Query

from src.api.dependencies import (
    ArtifactMissingError,
    REPORTS_TABLES_DIR,
    build_error_response,
    build_success_response,
    dataframe_to_records,
    filter_by_category,
    limit_records,
    safe_read_csv,
    safe_read_json,
)

router = APIRouter(prefix="/api", tags=["insights"])


def _business_insights_path():
    return REPORTS_TABLES_DIR / "business_insights.json"


def _english_attention_columns(df):
    result = df.copy()
    if "suggested_action" not in result.columns and "suggested_action_en" in result.columns:
        result["suggested_action"] = result["suggested_action_en"]
    return result.drop(columns=[column for column in ("suggested_action_en",) if column in result.columns])


@router.get("/discounts/lift")
def get_discount_lift(
    category: str | None = None,
    sub_category: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        category_df = safe_read_csv(str(REPORTS_TABLES_DIR / "discount_lift_by_category.csv"))
        subcategory_df = safe_read_csv(str(REPORTS_TABLES_DIR / "discount_lift_by_subcategory.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    if sub_category:
        records_df = filter_by_category(subcategory_df, category=category, sub_category=sub_category)
    else:
        records_df = filter_by_category(subcategory_df if category else category_df, category=category, sub_category=sub_category)
    records_df = limit_records(records_df.sort_values("lift_quantity_pct", ascending=False), limit)
    return build_success_response(
        data={
            "warning": "Discount lift is descriptive association, not causality.",
            "records": dataframe_to_records(records_df),
            "count": int(len(records_df)),
        },
        source="discount_lift_by_category.csv, discount_lift_by_subcategory.csv",
    )


@router.get("/prices/summary")
def get_price_summary(
    category: str | None = None,
    sub_category: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        category_df = safe_read_csv(str(REPORTS_TABLES_DIR / "price_summary_by_category.csv"))
        subcategory_df = safe_read_csv(str(REPORTS_TABLES_DIR / "price_summary_by_subcategory.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    if sub_category:
        records_df = filter_by_category(subcategory_df, category=category, sub_category=sub_category)
    else:
        records_df = filter_by_category(subcategory_df if category else category_df, category=category, sub_category=sub_category)
    records_df = limit_records(records_df.sort_values("revenue", ascending=False), limit)
    return build_success_response(
        data={"records": dataframe_to_records(records_df), "count": int(len(records_df))},
        source="price_summary_by_category.csv, price_summary_by_subcategory.csv",
    )


@router.get("/insights/business-summary")
def get_business_summary():
    try:
        payload = safe_read_json(str(_business_insights_path()))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    section = payload.get("summary", payload.get("en", {}))
    metadata = payload.get("metadata", {})
    return build_success_response(
        data={
            "summary": section,
            "metadata": metadata,
        },
        source=_business_insights_path().name,
        language="en",
    )


@router.get("/attention/demand")
def get_demand_attention(
    category: str | None = None,
    sub_category: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        attention = safe_read_csv(str(REPORTS_TABLES_DIR / "demand_attention_list.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    attention = filter_by_category(attention, category=category, sub_category=sub_category)
    attention = attention.sort_values(["attention_score", "forecast_quantity"], ascending=[False, False])
    attention = _english_attention_columns(attention)
    attention = limit_records(attention, limit)
    return build_success_response(
        data={
            "planning_note": "This is a Demand Attention List for planning signals, not an inventory recommendation.",
            "records": dataframe_to_records(attention),
            "count": int(len(attention)),
        },
        source="demand_attention_list.csv",
    )
