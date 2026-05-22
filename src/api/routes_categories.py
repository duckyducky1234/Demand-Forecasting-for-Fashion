from __future__ import annotations

from fastapi import APIRouter, Query

from src.api.dependencies import (
    ArtifactMissingError,
    MARTS_DIR,
    REPORTS_TABLES_DIR,
    build_error_response,
    build_success_response,
    dataframe_to_records,
    filter_by_category,
    filter_by_date,
    limit_records,
    safe_read_csv,
    safe_read_parquet,
)

router = APIRouter(prefix="/api/categories", tags=["categories"])


@router.get("/performance")
def get_category_performance(
    category: str | None = None,
    sub_category: str | None = None,
    limit: int | None = Query(None, ge=1),
):
    try:
        growth = safe_read_csv(str(REPORTS_TABLES_DIR / "category_growth.csv"))
        price = safe_read_csv(str(REPORTS_TABLES_DIR / "price_summary_by_subcategory.csv"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    merged = growth.merge(
        price[
            [
                "category",
                "sub_category",
                "revenue",
                "quantity",
                "avg_unit_price",
                "gross_margin_estimate",
                "gross_margin_rate_estimate",
                "price_tier_label",
                "avg_discount",
                "discount_rate",
            ]
        ],
        on=["category", "sub_category"],
        how="left",
    )
    merged = filter_by_category(merged, category=category, sub_category=sub_category)
    merged = merged.sort_values(["revenue", "quantity"], ascending=[False, False])
    merged = limit_records(merged, limit)
    return build_success_response(
        data={"records": dataframe_to_records(merged), "count": int(len(merged))},
        source="category_growth.csv, price_summary_by_subcategory.csv",
    )


@router.get("/trend")
def get_category_trend(
    category: str | None = None,
    sub_category: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    aggregate: str | None = Query(None, pattern="^weekly_total$"),
    limit: int | None = Query(None, ge=1),
):
    try:
        weekly = safe_read_parquet(str(MARTS_DIR / "weekly_category_demand.parquet"))
    except ArtifactMissingError as exc:
        return build_error_response(source=exc.source, message=exc.hint)

    weekly = filter_by_category(weekly, category=category, sub_category=sub_category)
    weekly = filter_by_date(weekly, date_col="week_start", start_date=start_date, end_date=end_date)
    if aggregate == "weekly_total":
        weekly = (
            weekly.groupby("week_start", as_index=False)
            .agg(
                quantity=("quantity", "sum"),
                revenue=("revenue", "sum"),
                transaction_count=("transaction_count", "sum"),
                unique_stores=("unique_stores", "max"),
                unique_products=("unique_products", "sum"),
                gross_margin_estimate=("gross_margin_estimate", "sum"),
            )
            .sort_values("week_start")
        )
    else:
        weekly = weekly.sort_values(["week_start", "category", "sub_category"])
    if limit is not None and aggregate == "weekly_total":
        weekly = weekly.tail(limit).copy()
    weekly = limit_records(weekly, limit)
    return build_success_response(
        data={"records": dataframe_to_records(weekly), "count": int(len(weekly))},
        source="weekly_category_demand.parquet",
    )
