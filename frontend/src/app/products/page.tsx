"use client";

import { Suspense, useMemo } from "react";

import { ChartCard } from "../../components/ChartCard";
import { DataTable } from "../../components/DataTable";
import { EmptyState } from "../../components/EmptyState";
import { ErrorState } from "../../components/ErrorState";
import { FilterBar, type FilterState } from "../../components/FilterBar";
import { LoadingState } from "../../components/LoadingState";
import { BarRankingChart } from "../../components/charts/BarRankingChart";
import { TrendLines } from "../../components/charts/TrendLines";
import { useDashboardData, useFilters, useLanguage } from "../../lib/api-hooks";
import { currency, number, percent } from "../../lib/formatters";
import { t } from "../../lib/i18n";

const PRODUCT_DEFAULT_FILTERS = { limit: "20" };

function ProductsPageContent() {
  const language = useLanguage();
  const [filters, setFilters] = useFilters(PRODUCT_DEFAULT_FILTERS);

  const performanceState = useDashboardData(
    ["products-performance", JSON.stringify(filters)],
    (api) => api.getCategoryPerformance({ ...filters })
  );
  const trendState = useDashboardData(
    ["products-trend", JSON.stringify(filters)],
    (api) => api.getCategoryTrend({ ...filters })
  );
  const priceState = useDashboardData(
    ["products-price", JSON.stringify(filters)],
    (api) => api.getPriceSummary({ ...filters })
  );

  const categoryOptions = useMemo(() => {
    const set = new Set<string>();
    (performanceState.data?.records ?? []).forEach((item) => set.add(String(item.category)));
    return Array.from(set).sort();
  }, [performanceState.data]);

  const subCategoryOptions = useMemo(() => {
    const set = new Set<string>();
    (performanceState.data?.records ?? []).forEach((item) => set.add(String(item.sub_category)));
    return Array.from(set).sort();
  }, [performanceState.data]);

  const trendSeries = useMemo(() => trendState.data?.records ?? [], [trendState.data]);
  const priceRows = priceState.data?.records ?? [];
  const performanceRows = performanceState.data?.records ?? [];

  return (
    <main className="space-y-8">
      <section className="space-y-3">
        <p className="text-xs uppercase tracking-[0.3em] text-brand-ocean">{t(language, "pages.products.badge")}</p>
        <h1 className="text-4xl font-semibold tracking-tight text-slate-950">{t(language, "pages.products.title")}</h1>
        <p className="max-w-3xl text-sm leading-7 text-slate-600">{t(language, "pages.products.subtitle")}</p>
      </section>

      <FilterBar
        value={filters}
        onChange={setFilters}
        language={language}
        defaultValue={PRODUCT_DEFAULT_FILTERS}
        categories={categoryOptions}
        subCategories={subCategoryOptions}
        allowDate
      />

      <section className="grid gap-6 xl:grid-cols-[1.2fr_1fr]">
        <ChartCard title={t(language, "products.ranking")} description={t(language, "products.rankingDesc")}>
          {performanceState.loading ? (
            <LoadingState label={t(language, "states.loadingTable")} compact />
          ) : performanceState.error ? (
            <ErrorState message={performanceState.error} compact />
          ) : performanceRows.length ? (
            <BarRankingChart
              data={performanceRows.slice(0, 10).map((item) => ({
                label: `${item.category} / ${item.sub_category}`,
                value: Number(item.quantity ?? 0)
              }))}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "products.trendChart")} description={t(language, "products.trendDesc")}>
          {trendState.loading ? (
            <LoadingState label={t(language, "states.loadingChart")} compact />
          ) : trendState.error ? (
            <ErrorState message={trendState.error} compact />
          ) : trendSeries.length ? (
            <TrendLines
              data={trendSeries}
              lines={[
                { key: "quantity", color: "#d97706", name: t(language, "kpis.totalQuantity") },
                { key: "revenue", color: "#0f766e", name: t(language, "kpis.totalRevenue") }
              ]}
              xKey="week_start"
            />
          ) : (
            <EmptyState message={t(language, "states.noTrendData")} compact />
          )}
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.3fr_1fr]">
        <ChartCard title={t(language, "products.performanceTable")} description={t(language, "warnings.categoryOnly")}>
          <DataTable
            rows={performanceRows}
            columns={[
              { key: "category", header: t(language, "filters.category") },
              { key: "sub_category", header: t(language, "filters.subCategory") },
              { key: "trend_label", header: t(language, "products.trendLabel") },
              { key: "revenue", header: t(language, "kpis.totalRevenue"), render: (value) => currency(Number(value), language) },
              { key: "quantity", header: t(language, "kpis.totalQuantity"), render: (value) => number(Number(value), language) },
              { key: "gross_margin_rate_estimate", header: t(language, "insights.marginRate"), render: (value) => percent(Number(value), language) }
            ]}
            emptyMessage={t(language, "states.noTableData")}
          />
        </ChartCard>

        <ChartCard title={t(language, "products.priceMargin")} description={t(language, "insights.priceSummaryDesc")}>
          <DataTable
            rows={priceRows}
            columns={[
              { key: "sub_category", header: t(language, "filters.subCategory") },
              { key: "avg_unit_price", header: t(language, "insights.avgPrice"), render: (value) => currency(Number(value), language) },
              { key: "gross_margin_rate_estimate", header: t(language, "insights.marginRate"), render: (value) => percent(Number(value), language) },
              { key: "price_tier_label", header: t(language, "insights.priceTier") }
            ]}
            emptyMessage={t(language, "states.noTableData")}
          />
        </ChartCard>
      </section>
    </main>
  );
}

export default function ProductsPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading dashboard..." />}>
      <ProductsPageContent />
    </Suspense>
  );
}
