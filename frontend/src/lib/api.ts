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

async function request<T>(
  path: string,
  params?: Record<string, string | number | undefined>,
  init?: RequestInit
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
  return payload.data;
}

export type ApiClient = ReturnType<typeof createApiClient>;

export function createApiClient() {
  return {
    getHealth: () => request<{ api_status: string; artifacts: Record<string, boolean> }>("/health"),
    getKpis: () => request<KpiData>("/api/kpis"),
    getCategoryPerformance: (params: FilterParams) => request<{ records: TableRecord[]; count: number }>("/api/categories/performance", params),
    getCategoryTrend: (params: FilterParams) => request<{ records: TableRecord[]; count: number }>("/api/categories/trend", params),
    getDiscountLift: (params: FilterParams) => request<{ warning: string; records: TableRecord[]; count: number }>("/api/discounts/lift", params),
    getPriceSummary: (params: FilterParams) => request<{ records: TableRecord[]; count: number }>("/api/prices/summary", params),
    getForecastSummary: () => request<Record<string, any>>("/api/forecast/summary"),
    getNextWeekForecast: (params: FilterParams) => request<{ records: TableRecord[]; count: number }>("/api/forecast/next-week", params),
    getForecastBacktest: (params: FilterParams) => request<{ records: TableRecord[]; count: number }>("/api/forecast/backtest", params),
    getBusinessSummary: () => request<{ summary: Record<string, any>; metadata: Record<string, any> }>("/api/insights/business-summary"),
    getDemandAttention: (params: FilterParams) => request<{ planning_note: string; records: TableRecord[]; count: number }>("/api/attention/demand", params),
    postChat: (message: string) => {
      const body: ChatRequest = { message };
      return request<ChatResponse>("/api/chat", undefined, {
        method: "POST",
        body: JSON.stringify(body)
      });
    }
  };
}
