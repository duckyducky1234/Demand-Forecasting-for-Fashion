import type { ApiError, ApiSuccess, ChatRequest, ChatResponse, FilterParams, KpiData, TableRecord } from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

function buildUrl(path: string, params?: Record<string, string | number | undefined>) {
  const url = new URL(path, API_BASE_URL);
  if (params) {
    Object.entries(params).forEach(([key, value]) => {
      if (value !== undefined && value !== "") {
        url.searchParams.set(key, String(value));
      }
    });
  }
  return url.toString();
}

import { z } from "zod";
import * as schemas from "./schemas";

async function request<T>(
  path: string,
  params?: Record<string, string | number | undefined>,
  init?: RequestInit,
  schema?: z.ZodType<T>
): Promise<T> {
  const response = await fetch(buildUrl(path, params), {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {})
    },
    cache: "no-store"
  });
  const payload = (await response.json()) as ApiSuccess<T> | ApiError;
  if (!response.ok || payload.status === "error") {
    const message = "message" in payload ? payload.message : "Request failed.";
    throw new Error(message);
  }
  
  // Extreme Standard: Validate schema if provided
  if (schema) {
    try {
      return schema.parse(payload.data);
    } catch (err) {
      console.error(`Zod validation failed for ${path}:`, err);
      // Fail gracefully or throw, extreme standards demand strictness
      throw new Error("Invalid API response format from server.");
    }
  }
  return payload.data;
}

export type ApiClient = ReturnType<typeof createApiClient>;

export function createApiClient() {
  return {
    getHealth: () => request("/health", undefined, undefined, schemas.HealthStatusSchema),
    getKpis: () => request("/api/kpis", undefined, undefined, schemas.KpiDataSchema),
    getCategoryPerformance: (params: FilterParams) => request("/api/categories/performance", params, undefined, schemas.PaginatedResponseSchema),
    getCategoryTrend: (params: FilterParams) => request("/api/categories/trend", params, undefined, schemas.PaginatedResponseSchema),
    getDiscountLift: (params: FilterParams) => request("/api/discounts/lift", params, undefined, schemas.PaginatedResponseSchema),
    getPriceSummary: (params: FilterParams) => request("/api/prices/summary", params, undefined, schemas.PaginatedResponseSchema),
    getForecastSummary: () => request<any>("/api/forecast/summary"),
    getNextWeekForecast: (params: FilterParams) => request<any>("/api/forecast/next-week", params, undefined, schemas.PaginatedResponseSchema),
    getForecastBacktest: (params: FilterParams) => request<any>("/api/forecast/backtest", params, undefined, schemas.PaginatedResponseSchema),
    getBusinessSummary: () => request<any>("/api/insights/business-summary", undefined, undefined, schemas.BusinessSummarySchema),
    getDemandAttention: (params: FilterParams) => request("/api/attention/demand", params, undefined, schemas.PaginatedResponseSchema),
    postChat: (message: string) => {
      const body: ChatRequest = { message };
      return request("/api/chat", undefined, {
        method: "POST",
        body: JSON.stringify(body)
      }, schemas.ChatResponseSchema);
    }
  };
}
