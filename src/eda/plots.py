from __future__ import annotations

from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go


def _apply_layout(fig: go.Figure, title: str, yaxis_title: str) -> go.Figure:
    fig.update_layout(
        title=title,
        template="plotly_white",
        xaxis_title="Time" if "trend" in title.lower() else "",
        yaxis_title=yaxis_title,
        legend_title_text="",
        margin={"l": 40, "r": 30, "t": 70, "b": 40},
    )
    return fig


def revenue_trend_figure(trend: pd.DataFrame) -> go.Figure:
    fig = px.line(
        trend,
        x="month_start",
        y="revenue",
        markers=True,
        title="Revenue Trend Over Time",
        labels={"month_start": "Month", "revenue": "Revenue"},
    )
    return _apply_layout(fig, "Revenue Trend Over Time", "Revenue")


def quantity_trend_figure(trend: pd.DataFrame) -> go.Figure:
    fig = px.line(
        trend,
        x="month_start",
        y="quantity",
        markers=True,
        title="Quantity Trend Over Time",
        labels={"month_start": "Month", "quantity": "Quantity Sold"},
    )
    return _apply_layout(fig, "Quantity Trend Over Time", "Quantity Sold")


def category_performance_figure(top_categories: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        top_categories.sort_values("revenue", ascending=True),
        x="revenue",
        y="category",
        orientation="h",
        color="quantity",
        title="Top Categories by Revenue",
        labels={"revenue": "Revenue", "category": "Category", "quantity": "Quantity Sold"},
    )
    return _apply_layout(fig, "Top Categories by Revenue", "Category")


def subcategory_performance_figure(top_subcategories: pd.DataFrame) -> go.Figure:
    chart_df = top_subcategories.copy()
    chart_df["subcategory_label"] = chart_df["category"] + " | " + chart_df["sub_category"]
    fig = px.bar(
        chart_df.sort_values("revenue", ascending=True),
        x="revenue",
        y="subcategory_label",
        orientation="h",
        color="quantity",
        title="Top Subcategories by Revenue",
        labels={"revenue": "Revenue", "subcategory_label": "Category | Subcategory", "quantity": "Quantity Sold"},
    )
    return _apply_layout(fig, "Top Subcategories by Revenue", "Category | Subcategory")


def discount_impact_figure(discount_bucket_table: pd.DataFrame) -> go.Figure:
    fig = px.bar(
        discount_bucket_table,
        x="discount_bucket",
        y="revenue",
        color="quantity",
        title="Discount Behavior by Discount Bucket",
        labels={"discount_bucket": "Discount Bucket", "revenue": "Revenue", "quantity": "Quantity Sold"},
    )
    return _apply_layout(fig, "Discount Behavior by Discount Bucket", "Revenue")


def forecast_readiness_figure(forecast_readiness: pd.DataFrame) -> go.Figure:
    chart_df = forecast_readiness.copy()
    chart_df["series_label"] = chart_df["category"] + " | " + chart_df["sub_category"]
    fig = px.scatter(
        chart_df,
        x="weeks_observed",
        y="completeness_ratio",
        color="recommended_scope",
        size="total_revenue",
        hover_name="series_label",
        title="Forecast Readiness for Weekly Category/Subcategory Demand",
        labels={
            "weeks_observed": "Weeks Available",
            "completeness_ratio": "Weekly Completeness Ratio",
            "recommended_scope": "Forecasting Scope",
            "total_revenue": "Revenue",
        },
    )
    fig.add_hline(y=0.65, line_dash="dash", line_color="gray")
    fig.add_vline(x=26, line_dash="dash", line_color="gray")
    return _apply_layout(fig, "Forecast Readiness for Weekly Category/Subcategory Demand", "Weekly Completeness Ratio")


def save_figure_html(fig: go.Figure, output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fig.write_html(str(output_path), include_plotlyjs="cdn", full_html=True)
