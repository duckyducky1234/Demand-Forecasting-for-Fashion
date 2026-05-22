from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

from src.eda.plots import (
    category_performance_figure,
    discount_impact_figure,
    forecast_readiness_figure,
    quantity_trend_figure,
    revenue_trend_figure,
    save_figure_html,
    subcategory_performance_figure,
)
from src.eda.summarize import (
    DEFAULT_MARTS_DIR,
    REPORTS_TABLES_DIR,
    assert_no_pii_columns,
    build_discount_behavior,
    build_eda_summary_payload,
    build_forecast_readiness,
    build_top_categories,
    build_top_colors,
    build_top_sizes,
    build_top_stores,
    build_top_subcategories,
    build_trend_table,
    load_marts,
)

ROOT_DIR = Path(__file__).resolve().parents[2]
REPORTS_DIR = ROOT_DIR / "reports"
REPORTS_FIGURES_DIR = REPORTS_DIR / "figures"
REPORTS_HTML_DIR = REPORTS_DIR / "html"


def _markdown_table(df: pd.DataFrame) -> str:
    if df.empty:
        return "_No data available_"
    return df.to_markdown(index=False)


def _write_table(df: pd.DataFrame, path: Path) -> None:
    assert_no_pii_columns(df, str(path))
    path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(path, index=False)


def _write_json(payload: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")


def _build_report_html(
    summary: dict[str, Any],
    trend: pd.DataFrame,
    top_categories: pd.DataFrame,
    top_subcategories: pd.DataFrame,
    top_colors: pd.DataFrame,
    top_sizes: pd.DataFrame,
    top_stores: pd.DataFrame,
    forecast_readiness: pd.DataFrame,
) -> str:
    revenue_fig_html = revenue_trend_figure(trend).to_html(include_plotlyjs="cdn", full_html=False)
    quantity_fig_html = quantity_trend_figure(trend).to_html(include_plotlyjs=False, full_html=False)
    category_fig_html = category_performance_figure(top_categories).to_html(include_plotlyjs=False, full_html=False)
    subcategory_fig_html = subcategory_performance_figure(top_subcategories).to_html(include_plotlyjs=False, full_html=False)
    discount_fig_html = discount_impact_figure(
        pd.DataFrame(summary["discount_behavior"]["bucket_table"])
    ).to_html(include_plotlyjs=False, full_html=False)
    readiness_fig_html = forecast_readiness_figure(forecast_readiness).to_html(include_plotlyjs=False, full_html=False)

    overview = summary["dataset_overview"]
    price_overview = summary["price_overview"]
    forecast_summary = summary["forecast_readiness_summary"]

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>EDA Report</title>
  <style>
    body {{
      font-family: Arial, sans-serif;
      margin: 24px auto;
      max-width: 1200px;
      color: #1f2933;
      background: #f7fafc;
      line-height: 1.5;
    }}
    section {{
      background: white;
      border-radius: 12px;
      padding: 20px;
      margin-bottom: 20px;
      box-shadow: 0 6px 24px rgba(15, 23, 42, 0.08);
    }}
    h1, h2 {{
      color: #102a43;
    }}
    .grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 12px;
    }}
    .card {{
      background: #eef6ff;
      border-radius: 10px;
      padding: 14px;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      margin-top: 12px;
    }}
    th, td {{
      border-bottom: 1px solid #d9e2ec;
      padding: 8px;
      text-align: left;
    }}
    .note {{
      color: #486581;
      font-size: 0.95rem;
    }}
    pre {{
      white-space: pre-wrap;
      background: #f8fafc;
      padding: 12px;
      border-radius: 8px;
    }}
  </style>
</head>
<body>
  <section>
    <h1>Competition-Ready EDA Report</h1>
    <p class="note">Built from validated marts only. Customer PII is not exposed.</p>
    <div class="grid">
      <div class="card"><strong>Total Revenue</strong><br />{overview['total_revenue']:,.2f}</div>
      <div class="card"><strong>Total Quantity Sold</strong><br />{overview['total_quantity_sold']:,.0f}</div>
      <div class="card"><strong>Total Orders</strong><br />{overview['total_orders_transactions']:,}</div>
      <div class="card"><strong>Date Range</strong><br />{overview['date_range']['min_date']} to {overview['date_range']['max_date']}</div>
      <div class="card"><strong>Categories</strong><br />{overview['number_of_categories']}</div>
      <div class="card"><strong>Subcategories</strong><br />{overview['number_of_subcategories']}</div>
      <div class="card"><strong>Stores</strong><br />{overview['number_of_stores']}</div>
      <div class="card"><strong>Gross Margin Estimate</strong><br />{overview['gross_margin_estimate']:,.2f}</div>
    </div>
  </section>

  <section>
    <h2>Revenue and Quantity Trends</h2>
    {revenue_fig_html}
    {quantity_fig_html}
  </section>

  <section>
    <h2>Category and Subcategory Performance</h2>
    {category_fig_html}
    {subcategory_fig_html}
    <h3>Top Categories</h3>
    {top_categories.to_html(index=False)}
    <h3>Top Subcategories</h3>
    {top_subcategories.to_html(index=False)}
  </section>

  <section>
    <h2>Color, Size, and Store Performance</h2>
    <h3>Top Colors</h3>
    {top_colors.to_html(index=False)}
    <h3>Top Sizes</h3>
    {top_sizes.to_html(index=False)}
    <h3>Top Stores</h3>
    {top_stores.to_html(index=False)}
  </section>

  <section>
    <h2>Discount, Price, and Margin Overview</h2>
    {discount_fig_html}
    <div class="grid">
      <div class="card"><strong>Discounted Line Share</strong><br />{summary['discount_behavior']['discounted_line_share']:.2%}</div>
      <div class="card"><strong>Discounted Revenue Share</strong><br />{summary['discount_behavior']['discounted_revenue_share']:.2%}</div>
      <div class="card"><strong>Average Unit Price</strong><br />{price_overview['avg_unit_price']:,.2f}</div>
      <div class="card"><strong>Median Unit Price</strong><br />{price_overview['median_unit_price']:,.2f}</div>
      <div class="card"><strong>P90 Unit Price</strong><br />{price_overview['p90_unit_price']:,.2f}</div>
      <div class="card"><strong>Gross Margin Total</strong><br />{price_overview['gross_margin_total']:,.2f}</div>
    </div>
  </section>

  <section>
    <h2>Forecast Readiness</h2>
    {readiness_fig_html}
    <p class="note">
      {forecast_summary['ready_series_count']} series are ready for M6 weekly forecasting and
      {forecast_summary['sparse_series_count']} are currently too sparse.
    </p>
    {forecast_readiness.head(25).to_html(index=False)}
  </section>

  <section>
    <h2>Business Insight Summary</h2>
    <pre>{summary['business_summary']}</pre>
  </section>
</body>
</html>
"""


def generate_eda_report(
    marts_dir: Path = DEFAULT_MARTS_DIR,
    reports_tables_dir: Path = REPORTS_TABLES_DIR,
    reports_figures_dir: Path = REPORTS_FIGURES_DIR,
    reports_html_dir: Path = REPORTS_HTML_DIR,
) -> dict[str, str]:
    marts = load_marts(marts_dir)
    fact = marts["fact"]
    weekly = marts["weekly"]
    monthly = marts["monthly"]
    kpis = marts["kpis"]

    trend = build_trend_table(monthly)
    top_categories = build_top_categories(fact)
    top_subcategories = build_top_subcategories(fact)
    top_colors = build_top_colors(fact)
    top_sizes = build_top_sizes(fact)
    top_stores = build_top_stores(fact)
    discount_behavior = build_discount_behavior(fact)
    forecast_readiness = build_forecast_readiness(weekly)

    summary = build_eda_summary_payload(fact, weekly, monthly, kpis)

    summary_path = reports_tables_dir / "eda_summary.json"
    top_categories_path = reports_tables_dir / "top_categories.csv"
    top_subcategories_path = reports_tables_dir / "top_subcategories.csv"
    top_colors_path = reports_tables_dir / "top_colors.csv"
    top_sizes_path = reports_tables_dir / "top_sizes.csv"
    top_stores_path = reports_tables_dir / "top_stores.csv"
    forecast_readiness_path = reports_tables_dir / "forecast_readiness.csv"
    business_summary_path = reports_tables_dir / "business_summary.md"

    _write_json(summary, summary_path)
    _write_table(top_categories, top_categories_path)
    _write_table(top_subcategories, top_subcategories_path)
    _write_table(top_colors, top_colors_path)
    _write_table(top_sizes, top_sizes_path)
    _write_table(top_stores, top_stores_path)
    _write_table(forecast_readiness, forecast_readiness_path)
    business_summary_path.parent.mkdir(parents=True, exist_ok=True)
    business_summary_path.write_text(summary["business_summary"], encoding="utf-8")

    revenue_trend_path = reports_figures_dir / "revenue_trend.html"
    quantity_trend_path = reports_figures_dir / "quantity_trend.html"
    category_performance_path = reports_figures_dir / "category_performance.html"
    subcategory_performance_path = reports_figures_dir / "subcategory_performance.html"
    discount_impact_path = reports_figures_dir / "discount_impact.html"
    forecast_readiness_fig_path = reports_figures_dir / "forecast_readiness.html"

    save_figure_html(revenue_trend_figure(trend), revenue_trend_path)
    save_figure_html(quantity_trend_figure(trend), quantity_trend_path)
    save_figure_html(category_performance_figure(top_categories), category_performance_path)
    save_figure_html(subcategory_performance_figure(top_subcategories), subcategory_performance_path)
    save_figure_html(discount_impact_figure(discount_behavior["bucket_table"]), discount_impact_path)
    save_figure_html(forecast_readiness_figure(forecast_readiness), forecast_readiness_fig_path)

    html_report_path = reports_html_dir / "eda_report.html"
    html_report_path.parent.mkdir(parents=True, exist_ok=True)
    html_report_path.write_text(
        _build_report_html(
            summary=summary,
            trend=trend,
            top_categories=top_categories,
            top_subcategories=top_subcategories,
            top_colors=top_colors,
            top_sizes=top_sizes,
            top_stores=top_stores,
            forecast_readiness=forecast_readiness,
        ),
        encoding="utf-8",
    )

    return {
        "eda_summary": str(summary_path),
        "top_categories": str(top_categories_path),
        "top_subcategories": str(top_subcategories_path),
        "top_colors": str(top_colors_path),
        "top_sizes": str(top_sizes_path),
        "top_stores": str(top_stores_path),
        "forecast_readiness": str(forecast_readiness_path),
        "business_summary": str(business_summary_path),
        "revenue_trend": str(revenue_trend_path),
        "quantity_trend": str(quantity_trend_path),
        "category_performance": str(category_performance_path),
        "subcategory_performance": str(subcategory_performance_path),
        "discount_impact": str(discount_impact_path),
        "forecast_readiness_figure": str(forecast_readiness_fig_path),
        "eda_report_html": str(html_report_path),
    }


def main() -> None:
    output = generate_eda_report()
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
