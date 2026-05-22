"use client";

import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis
} from "recharts";

type TrendLine = {
  key: string;
  color: string;
  name: string;
};

type TrendLinesProps<T extends Record<string, unknown>> = {
  data: T[];
  lines: TrendLine[];
  xKey: string;
  xTickFormatter?: (value: string | number) => string;
  yTickFormatter?: (value: number) => string;
  tooltipFormatter?: (value: unknown, name: string) => [string, string];
};

export function TrendLines<T extends Record<string, unknown>>({
  data,
  lines,
  xKey,
  xTickFormatter,
  yTickFormatter,
  tooltipFormatter
}: TrendLinesProps<T>) {
  return (
    <div className="h-[340px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 12, right: 24, left: 8, bottom: 28 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis
            dataKey={xKey}
            tick={{ fontSize: 12 }}
            stroke="#64748b"
            minTickGap={22}
            tickFormatter={xTickFormatter}
            angle={-30}
            textAnchor="end"
          />
          <YAxis tick={{ fontSize: 12 }} stroke="#64748b" tickFormatter={yTickFormatter} width={72} />
          <Tooltip formatter={tooltipFormatter} labelFormatter={xTickFormatter} />
          <Legend />
          {lines.map((line) => (
            <Line
              key={line.key}
              type="monotone"
              dataKey={line.key}
              stroke={line.color}
              strokeWidth={2.5}
              dot={false}
              name={line.name}
            />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
