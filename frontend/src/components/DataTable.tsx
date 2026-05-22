import type { ReactNode } from "react";

type Column<T> = {
  key: keyof T | string;
  header: string;
  render?: (value: unknown, row: T) => ReactNode;
};

type DataTableProps<T extends Record<string, unknown>> = {
  rows: T[];
  columns: Column<T>[];
  emptyMessage?: string;
};

export function DataTable<T extends Record<string, unknown>>({
  rows,
  columns,
  emptyMessage = "No data available."
}: DataTableProps<T>) {
  if (!rows.length) {
    return <div className="rounded-2xl bg-slate-50 px-4 py-6 text-sm text-slate-500">{emptyMessage}</div>;
  }

  return (
    <div className="overflow-x-auto">
      <table className="min-w-full text-left text-sm">
        <thead>
          <tr className="border-b border-slate-200 text-xs uppercase tracking-[0.2em] text-slate-500">
            {columns.map((column) => (
              <th key={String(column.key)} className="px-3 py-3 font-medium">
                {column.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, index) => (
            <tr key={index} className="border-b border-slate-100 align-top">
              {columns.map((column) => {
                const value = row[column.key as keyof T];
                return (
                  <td key={String(column.key)} className="px-3 py-3 text-slate-700">
                    {column.render ? column.render(value, row) : String(value ?? "-")}
                  </td>
                );
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
