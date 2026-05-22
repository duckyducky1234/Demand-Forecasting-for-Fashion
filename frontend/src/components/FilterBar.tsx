"use client";

import { useEffect, useState } from "react";

import { t } from "../lib/i18n";
import type { Language } from "../lib/types";

export type FilterState = {
  category?: string;
  sub_category?: string;
  start_date?: string;
  end_date?: string;
  limit?: string;
};

type FilterBarProps = {
  value: FilterState;
  onChange: (next: FilterState) => void;
  language: Language;
  defaultValue?: FilterState;
  categories?: string[];
  subCategories?: string[];
  allowDate?: boolean;
};

export function FilterBar({
  value,
  onChange,
  language,
  defaultValue,
  categories = [],
  subCategories = [],
  allowDate = false
}: FilterBarProps) {
  const [draft, setDraft] = useState<FilterState>(value);

  useEffect(() => {
    setDraft(value);
  }, [value]);

  return (
    <section className="rounded-[24px] border border-white/60 bg-white/90 p-4 shadow-soft">
      <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-5">
        <label className="space-y-2 text-sm">
          <span className="text-slate-600">{t(language, "filters.category")}</span>
          <input
            list="category-options"
            value={draft.category ?? ""}
            onChange={(event) => setDraft((current) => ({ ...current, category: event.target.value }))}
            className="w-full rounded-2xl border border-slate-200 px-3 py-2 outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
            placeholder={t(language, "filters.any")}
          />
          <datalist id="category-options">
            {categories.map((option) => (
              <option key={option} value={option} />
            ))}
          </datalist>
        </label>

        <label className="space-y-2 text-sm">
          <span className="text-slate-600">{t(language, "filters.subCategory")}</span>
          <input
            list="subcategory-options"
            value={draft.sub_category ?? ""}
            onChange={(event) => setDraft((current) => ({ ...current, sub_category: event.target.value }))}
            className="w-full rounded-2xl border border-slate-200 px-3 py-2 outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
            placeholder={t(language, "filters.any")}
          />
          <datalist id="subcategory-options">
            {subCategories.map((option) => (
              <option key={option} value={option} />
            ))}
          </datalist>
        </label>

        {allowDate ? (
          <>
            <label className="space-y-2 text-sm">
              <span className="text-slate-600">{t(language, "filters.startDate")}</span>
              <input
                type="date"
                value={draft.start_date ?? ""}
                onChange={(event) => setDraft((current) => ({ ...current, start_date: event.target.value }))}
                className="w-full rounded-2xl border border-slate-200 px-3 py-2 outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
              />
            </label>
            <label className="space-y-2 text-sm">
              <span className="text-slate-600">{t(language, "filters.endDate")}</span>
              <input
                type="date"
                value={draft.end_date ?? ""}
                onChange={(event) => setDraft((current) => ({ ...current, end_date: event.target.value }))}
                className="w-full rounded-2xl border border-slate-200 px-3 py-2 outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
              />
            </label>
          </>
        ) : null}

        <label className="space-y-2 text-sm">
          <span className="text-slate-600">{t(language, "filters.limit")}</span>
          <input
            type="number"
            min={1}
            value={draft.limit ?? ""}
            onChange={(event) => setDraft((current) => ({ ...current, limit: event.target.value }))}
            className="w-full rounded-2xl border border-slate-200 px-3 py-2 outline-none transition focus:border-brand-ocean focus:ring-4 focus:ring-brand-ocean/10"
          />
        </label>
      </div>

      <div className="mt-4 flex flex-wrap gap-3">
        <button
          type="button"
          onClick={() => onChange(draft)}
          className="rounded-full bg-brand-ocean px-4 py-2 text-sm font-medium text-white transition hover:bg-brand-ocean-dark"
        >
          {t(language, "filters.apply")}
        </button>
        <button
          type="button"
          onClick={() => {
            const reset = defaultValue ?? { limit: "20" };
            setDraft(reset);
            onChange(reset);
          }}
          className="rounded-full bg-slate-100 px-4 py-2 text-sm font-medium text-slate-700 transition hover:bg-slate-200"
        >
          {t(language, "filters.reset")}
        </button>
      </div>
    </section>
  );
}
