"use client";

import { AlertTriangle, Boxes, BrainCircuit, PackageSearch, TrendingUp, Wallet } from "lucide-react";
import { Suspense, useMemo } from "react";

import { ChartCard } from "../components/ChartCard";
import { EmptyState } from "../components/EmptyState";
import { ErrorState } from "../components/ErrorState";
import { KpiCard } from "../components/KpiCard";
import { LoadingState } from "../components/LoadingState";
import { BarRankingChart } from "../components/charts/BarRankingChart";
import { TrendLines } from "../components/charts/TrendLines";
import { useDashboardData, useLanguage } from "../lib/api-hooks";
import { currency, number, percent } from "../lib/formatters";
import { t } from "../lib/i18n";

function monthLabel(value: string | number) {
  return String(value).slice(0, 7);
}

function compactNumber(value: number) {
  return new Intl.NumberFormat("en-US", {
    notation: "compact",
    maximumFractionDigits: 1
  }).format(value);
}

function HomePageContent() {
  const language = useLanguage();

  const { data: kpis, loading: kpisLoading, error: kpisError } = useDashboardData(
    ["kpis"],
    (api) => api.getKpis()
  );
  const { data: trend, loading: trendLoading, error: trendError } = useDashboardData(
    ["trend"],
    (api) => api.getCategoryTrend({ aggregate: "weekly_total", limit: 104 })
  );
  const { data: performance, loading: performanceLoading, error: performanceError } = useDashboardData(
    ["performance"],
    (api) => api.getCategoryPerformance({ limit: 8 })
  );
  const { data: forecastSummary, loading: forecastLoading, error: forecastError } = useDashboardData(
    ["forecast-summary"],
    (api) => api.getForecastSummary()
  );
  const { data: attention, loading: attentionLoading, error: attentionError } = useDashboardData(
    ["attention"],
    (api) => api.getDemandAttention({ limit: 6 })
  );

  const trendSeries = useMemo(() => {
    const records = trend?.records ?? [];
    const byMonth = new Map<string, { month: string; quantity: number; revenue: number }>();
    records.forEach((item) => {
      const month = monthLabel(String(item.week_start));
      const current = byMonth.get(month) ?? { month, quantity: 0, revenue: 0 };
      current.quantity += Number(item.quantity ?? 0);
      current.revenue += Number(item.revenue ?? 0);
      byMonth.set(month, current);
    });
    return Array.from(byMonth.values()).sort((a, b) => a.month.localeCompare(b.month));
  }, [trend]);

  const ranking = performance?.records ?? [];
  const attentionRows = attention?.records ?? [];

  return (
    <main className="space-y-8">
      <section className="rounded-[28px] bg-gradient-to-br from-brand-ink via-brand-ink to-brand-ocean px-6 py-8 text-white shadow-soft">
        <p className="text-xs uppercase tracking-[0.35em] text-white/70">{t(language, "pages.overview.badge")}</p>
        <div className="mt-4 flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl space-y-3">
            <h1 className="text-4xl font-semibold tracking-tight">{t(language, "pages.overview.title")}</h1>
            <p className="max-w-2xl text-sm leading-7 text-white/80">{t(language, "pages.overview.subtitle")}</p>
          </div>
          <div className="rounded-2xl border border-white/15 bg-white/10 px-4 py-3 text-sm text-white/80 backdrop-blur">
            <div className="flex items-center gap-2">
              <AlertTriangle className="h-4 w-4" />
              <span>{t(language, "warnings.forecastScope")}</span>
            </div>
          </div>
        </div>
      </section>

      {kpisLoading ? <LoadingState label={t(language, "states.loading")} /> : null}
      {kpisError ? <ErrorState message={kpisError} /> : null}
      {kpis ? (
        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          <KpiCard title={t(language, "kpis.totalRevenue")} value={currency(kpis.total_revenue, language)} icon={Wallet} />
          <KpiCard title={t(language, "kpis.totalQuantity")} value={number(kpis.total_quantity, language)} icon={Boxes} />
          <KpiCard title={t(language, "kpis.totalOrders")} value={number(kpis.total_orders, language)} icon={PackageSearch} />
          <KpiCard title={t(language, "kpis.averageOrderValue")} value={currency(kpis.average_order_value, language)} icon={Wallet} />
          <KpiCard title={t(language, "kpis.discountRate")} value={percent(kpis.discount_rate, language)} icon={TrendingUp} />
          <KpiCard title={t(language, "kpis.grossMargin")} value={currency(kpis.gross_margin_estimate, language)} icon={BrainCircuit} subtitle={`${kpis.top_category} / ${kpis.top_subcategory}`} />
        </section>
      ) : null}

      <section className="grid gap-6 xl:grid-cols-2">
        <ChartCard
          title={t(language, "charts.revenueTrend")}
          description={kpis?.date_range ? `${kpis.date_range.min_date} - ${kpis.date_range.max_date}` : undefined}
        >
          {trendLoading ? (
            <LoadingState label={t(language, "states.loadingChart")} compact />
          ) : trendError ? (
            <ErrorState message={trendError} compact />
          ) : trendSeries.length ? (
            <TrendLines
              data={trendSeries}
              lines={[
                { key: "revenue", color: "#0f766e", name: t(language, "kpis.totalRevenue") }
              ]}
              xKey="month"
              yTickFormatter={compactNumber}
              tooltipFormatter={(value, name) => [currency(Number(value), language), name]}
            />
          ) : (
            <EmptyState message={t(language, "states.noTrendData")} compact />
          )}
        </ChartCard>

        <ChartCard
          title={t(language, "charts.quantityTrend")}
          description={kpis?.date_range ? `${kpis.date_range.min_date} - ${kpis.date_range.max_date}` : undefined}
        >
          {trendLoading ? (
            <LoadingState label={t(language, "states.loadingChart")} compact />
          ) : trendError ? (
            <ErrorState message={trendError} compact />
          ) : trendSeries.length ? (
            <TrendLines
              data={trendSeries}
              lines={[
                { key: "quantity", color: "#d97706", name: t(language, "kpis.totalQuantity") }
              ]}
              xKey="month"
              yTickFormatter={compactNumber}
              tooltipFormatter={(value, name) => [number(Number(value), language), name]}
            />
          ) : (
            <EmptyState message={t(language, "states.noTrendData")} compact />
          )}
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1fr]">
        <ChartCard title={t(language, "charts.topPerformance")} description={t(language, "pages.products.subtitle")}>
          {performanceLoading ? (
            <LoadingState label={t(language, "states.loadingTable")} compact />
          ) : performanceError ? (
            <ErrorState message={performanceError} compact />
          ) : ranking.length ? (
            <BarRankingChart
              data={ranking.map((item) => ({
                label: `${item.category} / ${item.sub_category}`,
                value: Number(item.revenue ?? 0)
              }))}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1fr_1fr]">
        <ChartCard title={t(language, "forecast.modelSummary")} description={forecastSummary?.selected_model_reason}>
          {forecastLoading ? (
            <LoadingState label={t(language, "states.loading")} compact />
          ) : forecastError ? (
            <ErrorState message={forecastError} compact />
          ) : forecastSummary ? (
            <div className="space-y-3 text-sm text-slate-700">
              <p>
                <span className="font-semibold text-slate-900">{forecastSummary.selected_model}</span>
                {" · "}
                {forecastSummary.selected_model_type}
              </p>
              <div className="grid gap-3 sm:grid-cols-3">
                <div className="rounded-2xl bg-brand-cream px-4 py-3">
                  <p className="text-xs uppercase tracking-[0.2em] text-slate-500">sMAPE</p>
                  <p className="mt-1 text-lg font-semibold text-slate-900">{forecastSummary.baseline_metrics?.seasonal_naive_52?.overall_metrics?.smape?.toFixed?.(4) ?? "-"}</p>
                </div>
                <div className="rounded-2xl bg-brand-cream px-4 py-3">
                  <p className="text-xs uppercase tracking-[0.2em] text-slate-500">WAPE</p>
                  <p className="mt-1 text-lg font-semibold text-slate-900">{forecastSummary.baseline_metrics?.seasonal_naive_52?.overall_metrics?.wape?.toFixed?.(4) ?? "-"}</p>
                </div>
                <div className="rounded-2xl bg-brand-cream px-4 py-3">
                  <p className="text-xs uppercase tracking-[0.2em] text-slate-500">MASE</p>
                  <p className="mt-1 text-lg font-semibold text-slate-900">{forecastSummary.baseline_metrics?.seasonal_naive_52?.overall_metrics?.mase?.toFixed?.(4) ?? "-"}</p>
                </div>
              </div>
            </div>
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "forecast.attentionPreview")} description={t(language, "warnings.planningSignal")}>
          {attentionLoading ? (
            <LoadingState label={t(language, "states.loading")} compact />
          ) : attentionError ? (
            <ErrorState message={attentionError} compact />
          ) : attentionRows.length ? (
            <div className="space-y-3">
              {attentionRows.slice(0, 5).map((item) => (
                <div key={`${item.category}-${item.sub_category}`} className="rounded-2xl border border-slate-200 bg-white px-4 py-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <p className="font-medium text-slate-900">{item.category} / {item.sub_category}</p>
                      <p className="mt-1 text-sm text-slate-600">
                        {t(language, "forecast.forecastQuantity")}: {number(Number(item.forecast_quantity), language)}
                      </p>
                    </div>
                    <span className="rounded-full bg-brand-ocean/10 px-3 py-1 text-xs font-medium text-brand-ocean">{item.attention_label}</span>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>
      </section>
    </main>
  );
}

export default function HomePage() {
  return (
    <Suspense fallback={<LoadingState label="Loading dashboard..." />}>
      <HomePageContent />
    </Suspense>
  );
}
