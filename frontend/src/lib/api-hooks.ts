"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { usePathname, useRouter, useSearchParams } from "next/navigation";

import { createApiClient } from "./api";
import type { Language } from "./types";

const FILTER_KEYS = ["category", "sub_category", "start_date", "end_date", "limit"] as const;

export function useApiClient() {
  return useMemo(() => createApiClient(), []);
}

export function useLanguage(): Language {
  return "en";
}

export function useFilters(defaults: Record<string, string> = {}) {
  const router = useRouter();
  const pathname = usePathname();
  const searchParams = useSearchParams();

  const filters = useMemo(() => {
    const merged: Record<string, string> = { ...defaults };
    searchParams.forEach((value, key) => {
      merged[key] = value;
    });
    return merged;
  }, [defaults, searchParams]);

  const setFilters = useCallback(
    (nextValues: Record<string, string | undefined>) => {
      const next = new URLSearchParams(searchParams.toString());
      FILTER_KEYS.forEach((key) => next.delete(key));
      Object.entries(nextValues).forEach(([key, value]) => {
        if (value) {
          next.set(key, value);
        }
      });
      const query = next.toString();
      router.replace(query ? `${pathname}?${query}` : pathname, { scroll: false });
    },
    [pathname, router, searchParams]
  );

  return [filters, setFilters] as const;
}

export function useDashboardData<T>(
  keyParts: unknown[],
  fetcher: (api: ReturnType<typeof createApiClient>) => Promise<T>
) {
  const api = useApiClient();
  const cacheKey = JSON.stringify(keyParts);
  const [data, setData] = useState<T | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let cancelled = false;
    setLoading(true);
    setError(null);
    fetcher(api)
      .then((result) => {
        if (!cancelled) {
          setData(result);
        }
      })
      .catch((fetchError) => {
        if (!cancelled) {
          setError(fetchError instanceof Error ? fetchError.message : "Unknown error");
        }
      })
      .finally(() => {
        if (!cancelled) {
          setLoading(false);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [api, cacheKey]);

  return { data, loading, error };
}
