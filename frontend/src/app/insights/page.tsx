"use client";

import { Suspense } from "react";

import { ChartCard } from "../../components/ChartCard";
import { DataTable } from "../../components/DataTable";
import { EmptyState } from "../../components/EmptyState";
import { ErrorState } from "../../components/ErrorState";
import { FilterBar } from "../../components/FilterBar";
import { LoadingState } from "../../components/LoadingState";
import { BarRankingChart } from "../../components/charts/BarRankingChart";
import { useDashboardData, useFilters, useLanguage } from "../../lib/api-hooks";
import { currency, percent } from "../../lib/formatters";
import { t } from "../../lib/i18n";

const INSIGHTS_DEFAULT_FILTERS = { limit: "15" };

function InsightsPageContent() {
  const language = useLanguage();
  const [filters, setFilters] = useFilters(INSIGHTS_DEFAULT_FILTERS);

  const discountState = useDashboardData(
    ["discounts-page", JSON.stringify(filters)],
    (api) => api.getDiscountLift({ ...filters })
  );
  const priceState = useDashboardData(
    ["prices-page", JSON.stringify(filters)],
    (api) => api.getPriceSummary({ ...filters })
  );
  const summaryState = useDashboardData(
    ["business-summary-page"],
    (api) => api.getBusinessSummary()
  );

  const discountRows = discountState.data?.records ?? [];
  const priceRows = priceState.data?.records ?? [];
  const summary = summaryState.data?.summary;

  return (
    <main className="space-y-8">
      <section className="space-y-3">
        <p className="text-xs uppercase tracking-[0.3em] text-brand-ocean">{t(language, "pages.insights.badge")}</p>
        <h1 className="text-4xl font-semibold tracking-tight text-slate-950">{t(language, "pages.insights.title")}</h1>
        <p className="max-w-3xl text-sm leading-7 text-slate-600">{t(language, "pages.insights.subtitle")}</p>
      </section>

      <FilterBar value={filters} onChange={setFilters} language={language} defaultValue={INSIGHTS_DEFAULT_FILTERS} />

      <section className="grid gap-6 xl:grid-cols-[1fr_1.1fr]">
        <ChartCard title={t(language, "insights.discountLift")} description={discountState.data?.warning}>
          {discountState.loading ? (
            <LoadingState label={t(language, "states.loadingChart")} compact />
          ) : discountState.error ? (
            <ErrorState message={discountState.error} compact />
          ) : discountRows.length ? (
            <BarRankingChart
              data={discountRows.map((item) => ({
                label: item.sub_category ? `${item.category} / ${item.sub_category}` : String(item.category),
                value: Number(item.lift_quantity_pct ?? 0)
              }))}
            />
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "insights.priceMargin")} description={t(language, "warnings.discountCausality")}>
          <DataTable
            rows={priceRows}
            columns={[
              { key: "category", header: t(language, "filters.category") },
              { key: "sub_category", header: t(language, "filters.subCategory") },
              { key: "avg_unit_price", header: t(language, "insights.avgPrice"), render: (value) => currency(Number(value), language) },
              { key: "gross_margin_rate_estimate", header: t(language, "insights.marginRate"), render: (value) => percent(Number(value), language) },
              { key: "price_tier_label", header: t(language, "insights.priceTier") }
            ]}
            emptyMessage={t(language, "states.noTableData")}
          />
        </ChartCard>
      </section>

      <section className="grid gap-6 xl:grid-cols-2">
        <ChartCard title={t(language, "insights.businessCards")} description={t(language, "insights.businessCardsDesc")}>
          {summaryState.loading ? (
            <LoadingState label={t(language, "states.loading")} compact />
          ) : summaryState.error ? (
            <ErrorState message={summaryState.error} compact />
          ) : summary ? (
            <div className="space-y-4">
              {(["growth_summary", "discount_summary", "price_margin_summary", "forecast_summary"] as const).map((sectionKey) => (
                <div key={sectionKey} className="rounded-2xl border border-slate-200 bg-white px-4 py-4">
                  <p className="text-sm font-semibold text-slate-900">{t(language, `insights.${sectionKey}`)}</p>
                  <ul className="mt-3 space-y-2 text-sm text-slate-700">
                    {(summary[sectionKey] ?? []).slice(0, 4).map((line: string) => (
                      <li key={line}>• {line}</li>
                    ))}
                  </ul>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState message={t(language, "states.noTableData")} compact />
          )}
        </ChartCard>

        <ChartCard title={t(language, "warnings.title")} description={t(language, "warnings.discountCausality")}>
          {summary ? (
            <div className="space-y-3 text-sm leading-7 text-slate-700">
              {(summary.warnings ?? []).map((warning: string) => (
                <p key={warning}>{warning}</p>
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

export default function InsightsPage() {
  return (
    <Suspense fallback={<LoadingState label="Loading dashboard..." />}>
      <InsightsPageContent />
    </Suspense>
  );
}
