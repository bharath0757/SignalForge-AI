"use client";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { Research } from "@/lib/contracts";
export default function PriceChart({ prices }: { prices: Research["prices"] }) {
  return (
    <div
      className="chart"
      role="img"
      aria-label="Historical company and benchmark performance, rebased to 100. Exact observations are available in the table below."
    >
      <ResponsiveContainer width="100%" height="100%" minWidth={0}>
        <LineChart
          data={prices}
          margin={{ top: 16, right: 16, left: -16, bottom: 0 }}
          accessibilityLayer
        >
          <CartesianGrid stroke="#e2e8f0" vertical={false} />
          <XAxis
            dataKey="date"
            tickFormatter={(s) =>
              new Date(s).toLocaleDateString("en-IN", {
                month: "short",
                year: "2-digit",
                timeZone: "UTC",
              })
            }
            minTickGap={60}
            tick={{ fontSize: 12, fill: "#526179" }}
            axisLine={false}
            tickLine={false}
          />
          <YAxis
            domain={["auto", "auto"]}
            tick={{ fontSize: 12, fill: "#526179" }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            formatter={(v) => (typeof v === "number" ? v.toFixed(2) : v)}
          />
          <Line
            name="Company"
            dataKey="company"
            stroke="#1d4ed8"
            strokeWidth={2.5}
            dot={false}
            isAnimationActive={false}
          />
          <Line
            name="Benchmark"
            dataKey="benchmark"
            stroke="#64748b"
            strokeDasharray="5 5"
            dot={false}
            strokeWidth={1.5}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
