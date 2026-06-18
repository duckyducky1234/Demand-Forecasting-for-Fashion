"use client";

import { Suspense, useMemo } from "react";

import { ChartCard } from "../../components/ChartCard";
import { DataTable } from "../../components/DataTable";
import { EmptyState } from "../../components/EmptyState";
import { ErrorState } from "../../components/ErrorState";
import { FilterBar } from "../../components/FilterBar";
import { LoadingState } from "../../components/LoadingState";
import { TrendLines } from "../../components/charts/TrendLines";
import { useDashboardData, useFilters, useLanguage } from "../../lib/api-hooks";
import { number, percent } from "../../lib/formatters";
import { t } from "../../lib/i18n";

const metricKeys = ["mae", "rmse", "smape", "wape", "mase", "bias"] as const;

function ForecastPageContent() {
  const language = useLanguage();
  const [filters, setFilters] = useFilters({ limit: "20" });

  const { data: summary, loading: summaryLoading, error: summaryError } = useDashboardData(
    ["forecast-summary"],
    (api) => api.getForecastSummary()
  );
  const { data: nextWeek, loading: nextWeekLoading, error: nextWeekError } = useDashboardData(
    ["forecast-next-week", filters.category, filters.sub_category, filters.limit],
    (api) =>
      api.getNextWeekForecast({
        category: filters.category,
        sub_category: filters.sub_category,
        limit: filters.limit ? Number(filters.limit) : 20
      })
  );
  const { data: backtest, loading: backtestLoading, error: backtestError } = useDashboardData(
    ["forecast-backtest", filters.category, filters.sub_category, filters.start_date, filters.end_date, filters.limit],
    (api) =>
      api.getForecastBacktest({
        category: filters.category,
        sub_category: filters.sub_category,
        start_date: filters.start_date,
        end_date: filters.end_date,
        limit: filters.limit ? Number(filters.limit) : 160
      })
  );
  const { data: attention, loading: attentionLoading, error: attentionError } = useDashboardData(
    ["forecast-attention", filters.category, filters.sub_category, filters.limit],
    (api) =>
      api.getDemandAttention({
        category: filters.category,
        sub_category: filters.sub_category,
        limit: filters.limit ? Number(filters.limit) : 20
      })
  );

  const chartData = useMemo(() => {
    const records = backtest?.records ?? [];
    const byWeek = new Map<string, { week_start: string; actual_quantity: number; forecast_quantity: number }>();
    records.forEach((item: any) => {
      const week = String(item.week_start);
      const current = byWeek.get(week) ?? { week_start: week, actual_quantity: 0, forecast_quantity: 0 };
      current.actual_quantity += Number(item.actual_quantity ?? 0);
      current.forecast_quantity += Number(item.forecast_quantity ?? 0);
      byWeek.set(week, current);
    });
    return Array.from(byWeek.values()).sort((a, b) => a.week_start.localeCompare(b.week_start));
  }, [backtest]);

  const selectedBaselineMetrics = summary?.baseline_metrics?.[summary.selected_model]?.overall_metrics ?? null;
  const selectedMlMetrics = summary?.ml_metrics?.hist_gradient_boosting?.overall_metrics ?? null;

  return (
    <main className="space-y-8">
      <section className="flex flex-col gap-3">
        <p className="text-xs font-semibold uppercase tracking-[0.3em] text-brand-ocean">{t(language, "pages.forecast.badge")}</p>
        <div className="flex flex-col gap-2 lg:flex-row lg:items-end lg:justify-between">
          <div className="space-y-2">
            <h1 className="text-3xl font-semibold tracking-tight text-slate-950">{t(language, "pages.forecast.title")}</h1>
            <p className="max-w-3xl text-sm leading-7 text-slate-600">{t(language, "pages.forecast.subtitle")}</p>
          </div>
        </div>
      </section>

      <FilterBar value={filters} onChange={setFilters} language={language} allowDate />

      <section className="grid gap-6 xl:grid-cols-[1.15fr_1fr]">
        <ChartCard title={t(language, "forecast.modelSummary")} description={summary?.selected_model_reason}>
          {summaryLoading ? (
            <LoadingState label={t(language, "states.loading")} compact />
          ) : summaryError ? (
            <ErrorState message={summaryError} compact />
          ) : summary ? (
            <div className="space-y-4 text-sm text-slate-700">
              <div className="rounded-3xl bg-brand-cream p-5">
                <p className="text-xs uppercase tracking-[0.25em] text-slate-500">{t(language, "forecast.selectedModel")}</p>
                <p className="mt-2 text-2xl font-semibold text-slate-950">{summary.selected_model}</p>
                <p className="mt-2 text-sm leading-6 text-slate-600">{summary.selected_model_reason}</p>
              </div>
              <div className="grid gap-3 md:grid-cols-2">
                {metricKeys.map((metric) => (
                  <div key={metric} className="rounded-2xl border border-slate-200 bg-white px-4 py-3">
                    <p className="text-xs uppercase tracking-[0.2em] text-slate-500">{metric.toUpperCase()}</p>
                    <div className="mt-2 grid gap-2 sm:grid-cols-2">
                      <div>
                        <p className="text-xs text-slate-500">{t(language, "forecast.baseline")}</p>
                        <p className="font-semibold text-slate-900">
                          {selectedBaselineMetrics?.[metric] != null
                            ? metric === "bias"
                              ? number(selectedBaselineMetrics[metric], language)
                              : selectedBaselineMetrics[metric].toFixed(4)
                            : "-"}
                        </p>
                      </div>
                      <div>
                        <p className="text-xs text-slate-500">{t(language, "forecast.mlModel")}</p>
                        <p className="font-semibold text-slate-900">
                          {selectedMlMetrics?.[metric] != null
                            ? metric === "bias"
                              ? number(selectedMlMetrics[metric], language)
                              : selectedMlMetrics[metric].toFixed(4)
                            : "-"}
                        </p>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "warnings.title")} description={t(language, "warnings.planningSignal")}>
          <div className="space-y-3 rounded-3xl border border-amber-200 bg-amber-50 p-5 text-sm text-amber-900">
            <p>{t(language, "warnings.planningSignal")}</p>
            <p>{t(language, "warnings.negativeLineTotal")}</p>
            <p>{t(language, "warnings.forecastScope")}</p>
          </div>
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-[1.4fr_1fr]">
        <ChartCard title={t(language, "charts.actualVsForecast")} description={summary?.test_period ? `${summary.test_period.start_date} - ${summary.test_period.end_date}` : undefined}>
          {backtestLoading ? (
            <LoadingState label={t(language, "states.loadingChart")} compact />
          ) : backtestError ? (
            <ErrorState message={backtestError} compact />
          ) : chartData.length ? (
            <TrendLines
              data={chartData}
              lines={[
                { key: "actual_quantity", color: "#0f766e", name: t(language, "forecast.actualQuantity") },
                { key: "forecast_quantity", color: "#c27a1f", name: t(language, "forecast.forecastQuantity") }
              ]}
              xKey="week_start"
            />
          ) : (
            <EmptyState message={t(language, "states.noTrendData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "forecast.attentionPreview")} description={t(language, "warnings.planningSignal")}>
          {attentionLoading ? (
            <LoadingState label={t(language, "states.loadingTable")} compact />
          ) : attentionError ? (
            <ErrorState message={attentionError} compact />
          ) : (attention?.records ?? []).length ? (
            <DataTable
              rows={(attention?.records ?? []).slice(0, 8)}
              columns={[
                { key: "category", header: t(language, "filters.category") },
                { key: "sub_category", header: t(language, "filters.subCategory") },
                { key: "attention_label", header: t(language, "forecast.attentionLabel") },
                { key: "attention_score", header: t(language, "forecast.attentionScore"), render: (value) => number(Number(value), language) }
              ]}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <ChartCard
          title={t(language, "forecast.nextWeekTable")}
          description={String(nextWeek?.records?.[0]?.forecast_week_start ?? "") || undefined}
        >
          {nextWeekLoading ? (
            <LoadingState label={t(language, "states.loadingTable")} compact />
          ) : nextWeekError ? (
            <ErrorState message={nextWeekError} compact />
          ) : (nextWeek?.records ?? []).length ? (
            <DataTable
              rows={nextWeek?.records ?? []}
              columns={[
                { key: "category", header: t(language, "filters.category") },
                { key: "sub_category", header: t(language, "filters.subCategory") },
                { key: "forecast_quantity", header: t(language, "forecast.forecastQuantity"), render: (value) => number(Number(value), language) },
                { key: "recent_avg_quantity", header: t(language, "forecast.recentAverage"), render: (value) => number(Number(value), language) },
                { key: "recent_growth_signal", header: t(language, "forecast.recentGrowthSignal"), render: (value) => percent(Number(value), language) },
                { key: "reliability_label", header: t(language, "forecast.reliability") }
              ]}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "forecast.backtestTable")} description={t(language, "forecast.backtestDescription")}>
          {backtestLoading ? (
            <LoadingState label={t(language, "states.loadingTable")} compact />
          ) : backtestError ? (
            <ErrorState message={backtestError} compact />
          ) : (backtest?.records ?? []).length ? (
            <DataTable
              rows={(backtest?.records ?? []).slice(0, 20)}
              columns={[
                { key: "week_start", header: t(language, "forecast.weekStart") },
                { key: "category", header: t(language, "filters.category") },
                { key: "sub_category", header: t(language, "filters.subCategory") },
                { key: "actual_quantity", header: t(language, "forecast.actualQuantity"), render: (value) => number(Number(value), language) },
                { key: "forecast_quantity", header: t(language, "forecast.forecastQuantity"), render: (value) => number(Number(value), language) },
                { key: "absolute_error", header: t(language, "forecast.absoluteError"), render: (value) => number(Number(value), language) },
                { key: "percentage_error", header: t(language, "forecast.percentageError"), render: (value) => percent(Number(value), language) }
              ]}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>
      </section>
    </main>
  );
}

export default function ForecastPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading dashboard..." />}>
      <ForecastPageContent />
    </Suspense>
  );
}
