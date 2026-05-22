"use client";

import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

type BarRankingChartProps = {
  data: Array<{ label: string; value: number }>;
};

export function BarRankingChart({ data }: BarRankingChartProps) {
  return (
    <div className="h-[340px] w-full">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ top: 12, right: 20, left: 20, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
          <XAxis type="number" tick={{ fontSize: 12 }} stroke="#64748b" />
          <YAxis dataKey="label" type="category" width={180} tick={{ fontSize: 12 }} stroke="#64748b" />
          <Tooltip />
          <Bar dataKey="value" fill="#0f766e" radius={[0, 10, 10, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
