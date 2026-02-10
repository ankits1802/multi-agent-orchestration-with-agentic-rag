"use client";

import { useEffect } from "react";
import {
  DollarSign,
  TrendingUp,
  Package,
  Tag,
  BarChart3 as BarChartIcon,
} from "lucide-react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  Cell,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  AreaChart,
  Area,
} from "recharts";
import { GlassCard } from "./GlassCard";
import { KPICard } from "./KPICard";
import { useAnalytics } from "@/hooks/useApi";

const COLORS = [
  "#3B82F6",
  "#8B5CF6",
  "#06B6D4",
  "#10B981",
  "#F59E0B",
  "#EC4899",
  "#EF4444",
  "#6366F1",
];

function formatCurrency(value: number): string {
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(1)}K`;
  return `$${value.toFixed(0)}`;
}

export function AnalyticsTab() {
  const { analytics, loading, error, fetchAnalytics } = useAnalytics();

  useEffect(() => {
    fetchAnalytics();
  }, [fetchAnalytics]);

  if (loading && !analytics) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="spinner mr-3" />
        <span className="text-slate-400">Loading analytics...</span>
      </div>
    );
  }

  if (error) {
    return (
      <GlassCard>
        <p className="text-red-400 text-sm">Error: {error}</p>
        <button onClick={() => fetchAnalytics()} className="btn-primary mt-3 text-sm">
          Retry
        </button>
      </GlassCard>
    );
  }

  if (!analytics) return null;

  const { kpis, charts } = analytics;

  return (
    <div className="space-y-6">
      {/* KPI Cards */}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
        <KPICard
          title="Total Revenue"
          value={formatCurrency(kpis.total_revenue)}
          change={kpis.growth_rate}
          accent="blue"
          icon={<DollarSign className="w-6 h-6 text-blue-400" />}
        />
        <KPICard
          title="Total Profit"
          value={formatCurrency(kpis.total_profit)}
          accent="green"
          icon={<TrendingUp className="w-6 h-6 text-green-400" />}
          subtitle={`${kpis.profit_margin.toFixed(1)}% margin`}
        />
        <KPICard
          title="Total Orders"
          value={kpis.total_orders.toLocaleString()}
          accent="purple"
          icon={<Package className="w-6 h-6 text-purple-400" />}
        />
        <KPICard
          title="Avg Order Value"
          value={formatCurrency(kpis.avg_order_value)}
          accent="orange"
          icon={<Tag className="w-6 h-6 text-orange-400" />}
        />
        <KPICard
          title="Units Sold"
          value={kpis.total_units.toLocaleString()}
          accent="blue"
          icon={<BarChartIcon className="w-6 h-6 text-blue-400" />}
          subtitle={`Top: ${kpis.top_product}`}
        />
      </div>

      {/* Revenue Over Time */}
      <GlassCard>
        <h3 className="text-sm font-semibold text-slate-300 mb-4">
          Revenue Over Time
        </h3>
        <ResponsiveContainer width="100%" height={320}>
          <AreaChart data={charts.revenue_by_month}>
            <defs>
              <linearGradient id="revenueGrad" x1="0" y1="0" x2="0" y2="1">
                <stop offset="5%" stopColor="#3B82F6" stopOpacity={0.3} />
                <stop offset="95%" stopColor="#3B82F6" stopOpacity={0} />
              </linearGradient>
            </defs>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
            <XAxis
              dataKey="period"
              tick={{ fontSize: 11, fill: "#64748b" }}
              axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
            />
            <YAxis
              tickFormatter={(v) => formatCurrency(v)}
              tick={{ fontSize: 11, fill: "#64748b" }}
              axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
            />
            <Tooltip
              formatter={(value: number) => [formatCurrency(value), "Revenue"]}
              contentStyle={{
                background: "rgba(15,15,46,0.95)",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 12,
              }}
            />
            <Area
              type="monotone"
              dataKey="total"
              stroke="#3B82F6"
              fill="url(#revenueGrad)"
              strokeWidth={2}
            />
          </AreaChart>
        </ResponsiveContainer>
      </GlassCard>

      {/* Charts row: Category + Region */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Revenue by Category */}
        <GlassCard>
          <h3 className="text-sm font-semibold text-slate-300 mb-4">
            Revenue by Category
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={charts.revenue_by_category} layout="vertical">
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis
                type="number"
                tickFormatter={(v) => formatCurrency(v)}
                tick={{ fontSize: 10, fill: "#64748b" }}
                axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
              />
              <YAxis
                type="category"
                dataKey="name"
                tick={{ fontSize: 11, fill: "#94a3b8" }}
                axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
                width={110}
              />
              <Tooltip
                formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                contentStyle={{
                  background: "rgba(15,15,46,0.95)",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 12,
                }}
              />
              <Bar dataKey="total" radius={[0, 6, 6, 0]}>
                {charts.revenue_by_category.map((_, index) => (
                  <Cell
                    key={index}
                    fill={COLORS[index % COLORS.length]}
                    fillOpacity={0.8}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </GlassCard>

        {/* Revenue by Region — Pie */}
        <GlassCard>
          <h3 className="text-sm font-semibold text-slate-300 mb-4">
            Revenue by Region
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <PieChart>
              <Pie
                data={charts.revenue_by_region}
                cx="50%"
                cy="50%"
                outerRadius={100}
                innerRadius={50}
                dataKey="total"
                nameKey="name"
                label={({ name, percentage }) =>
                  `${name} (${percentage}%)`
                }
                labelLine={{ stroke: "rgba(255,255,255,0.2)" }}
              >
                {charts.revenue_by_region.map((_, index) => (
                  <Cell
                    key={index}
                    fill={COLORS[index % COLORS.length]}
                    fillOpacity={0.85}
                    stroke="rgba(0,0,0,0.3)"
                    strokeWidth={2}
                  />
                ))}
              </Pie>
              <Tooltip
                formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                contentStyle={{
                  background: "rgba(15,15,46,0.95)",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 12,
                }}
              />
            </PieChart>
          </ResponsiveContainer>
        </GlassCard>
      </div>

      {/* MoM Growth chart */}
      <GlassCard>
        <h3 className="text-sm font-semibold text-slate-300 mb-4">
          Month-over-Month Growth (%)
        </h3>
        <ResponsiveContainer width="100%" height={260}>
          <BarChart data={charts.mom_growth}>
            <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
            <XAxis
              dataKey="period"
              tick={{ fontSize: 11, fill: "#64748b" }}
              axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
            />
            <YAxis
              tickFormatter={(v) => `${v}%`}
              tick={{ fontSize: 11, fill: "#64748b" }}
              axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
            />
            <Tooltip
              formatter={(value: number) => [`${value.toFixed(1)}%`, "Growth"]}
              contentStyle={{
                background: "rgba(15,15,46,0.95)",
                border: "1px solid rgba(255,255,255,0.1)",
                borderRadius: 12,
              }}
            />
            <Bar dataKey="growth" radius={[6, 6, 0, 0]}>
              {charts.mom_growth.map((item, index) => (
                <Cell
                  key={index}
                  fill={
                    (item.growth ?? 0) >= 0
                      ? "rgba(16,185,129,0.7)"
                      : "rgba(239,68,68,0.7)"
                  }
                />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </GlassCard>

      {/* Top & Bottom Products */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <GlassCard>
          <h3 className="text-sm font-semibold text-slate-300 mb-4">
            Top 10 Products by Revenue
          </h3>
          <div className="space-y-2">
            {charts.top_products.map((item, i) => (
              <div
                key={i}
                className="flex items-center justify-between py-2 px-3 rounded-lg hover:bg-white/5 transition-colors"
              >
                <div className="flex items-center gap-3">
                  <span className="text-xs font-bold text-slate-500 w-5">
                    #{i + 1}
                  </span>
                  <span className="text-sm text-slate-200">{item.name}</span>
                </div>
                <div className="flex items-center gap-4">
                  <span className="text-sm font-medium text-white">
                    {formatCurrency(item.total)}
                  </span>
                  <span className="text-xs text-slate-500">
                    {item.percentage}%
                  </span>
                </div>
              </div>
            ))}
          </div>
        </GlassCard>

        {/* Revenue by Channel */}
        <GlassCard>
          <h3 className="text-sm font-semibold text-slate-300 mb-4">
            Revenue by Channel
          </h3>
          <ResponsiveContainer width="100%" height={280}>
            <BarChart data={charts.revenue_by_channel}>
              <CartesianGrid strokeDasharray="3 3" stroke="rgba(255,255,255,0.05)" />
              <XAxis
                dataKey="name"
                tick={{ fontSize: 11, fill: "#94a3b8" }}
                axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
              />
              <YAxis
                tickFormatter={(v) => formatCurrency(v)}
                tick={{ fontSize: 10, fill: "#64748b" }}
                axisLine={{ stroke: "rgba(255,255,255,0.1)" }}
              />
              <Tooltip
                formatter={(value: number) => [formatCurrency(value), "Revenue"]}
                contentStyle={{
                  background: "rgba(15,15,46,0.95)",
                  border: "1px solid rgba(255,255,255,0.1)",
                  borderRadius: 12,
                }}
              />
              <Bar dataKey="total" radius={[6, 6, 0, 0]}>
                {charts.revenue_by_channel.map((_, index) => (
                  <Cell
                    key={index}
                    fill={COLORS[index % COLORS.length]}
                    fillOpacity={0.8}
                  />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </GlassCard>
      </div>
    </div>
  );
}
