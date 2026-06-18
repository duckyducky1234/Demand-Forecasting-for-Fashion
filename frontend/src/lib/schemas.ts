import { z } from "zod";

// Basic Table Record fallback validation
export const TableRecordSchema = z.record(z.string(), z.any());

// Standard Paginated Response Pattern
export const PaginatedResponseSchema = z.object({
  records: z.array(TableRecordSchema),
  count: z.number().int().nonnegative(),
  warning: z.string().optional(),
  planning_note: z.string().optional(),
});

// Chat Response Schema
export const ChatResponseSchema = z.object({
  answer: z.string(),
  sources: z.array(z.string()),
  warnings: z.array(z.string()),
});

// Kpi Data Schema
export const KpiDataSchema = z.object({
  total_revenue: z.number().nullable().optional(),
  total_quantity: z.number().nullable().optional(),
  total_orders: z.number().nullable().optional(),
  average_order_value: z.number().nullable().optional(),
  discount_rate: z.number().nullable().optional(),
  gross_margin_estimate: z.number().nullable().optional(),
  top_category: z.string().nullable().optional(),
  top_subcategory: z.string().nullable().optional(),
  date_range: z.object({
    min_date: z.string(),
    max_date: z.string(),
    weeks: z.number(),
    months: z.number(),
  }).nullable().optional(),
  number_of_categories: z.number().nullable().optional(),
  number_of_subcategories: z.number().nullable().optional(),
});

// Business Summary
export const BusinessSummarySchema = z.object({
  summary: z.record(z.string(), z.any()),
  metadata: z.record(z.string(), z.any()),
});

// Health Status
export const HealthStatusSchema = z.object({
  api_status: z.string(),
  artifacts: z.record(z.string(), z.boolean()),
});

// Wrapper for standard FastAPI JSON response
export function createApiSuccessSchema<T extends z.ZodTypeAny>(dataSchema: T) {
  return z.object({
    status: z.literal("success"),
    language: z.string().optional(),
    source: z.string().optional(),
    generated_at: z.string().optional(),
    data: dataSchema,
  });
}
