export type Language = "en";

export type ApiSuccess<T> = {
  status: "success";
  language: Language;
  generated_at: string;
  source: string;
  data: T;
};

export type ApiResponse<T> = ApiSuccess<T> | ApiError;

export type ApiError = {
  status: "error";
  message: string;
  source: string;
};

export type FilterParams = {
  category?: string;
  sub_category?: string;
  start_date?: string;
  end_date?: string;
  aggregate?: "weekly_total";
  limit?: string | number;
};

export type KpiData = {
  total_revenue: number;
  total_quantity: number;
  total_orders: number;
  average_order_value: number;
  discount_rate: number;
  gross_margin_estimate: number;
  top_category: string;
  top_subcategory: string;
  date_range?: { min_date: string; max_date: string; weeks: number; months: number };
};

export type TableRecord = Record<string, string | number | boolean | null | undefined>;

export type ChatRequest = {
  message: string;
};

export type ChatResponse = {
  answer: string;
  sources: string[];
  warnings: string[];
};
