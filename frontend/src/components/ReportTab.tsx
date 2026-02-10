"use client";

import { useState } from "react";
import {
  Download,
  DollarSign,
  TrendingUp,
  Package,
  Star,
  AlertTriangle,
  CheckCircle,
  Link,
  Clock,
  FileText,
} from "lucide-react";
import { GlassCard } from "./GlassCard";
import { KPICard } from "./KPICard";
import { MarkdownRenderer } from "./MarkdownRenderer";
import { useReport } from "@/hooks/useApi";

function formatCurrency(value: number): string {
  if (value >= 1_000_000) return `$${(value / 1_000_000).toFixed(2)}M`;
  if (value >= 1_000) return `$${(value / 1_000).toFixed(1)}K`;
  return `$${value.toFixed(0)}`;
}

export function ReportTab() {
  const { report, loading, error, generateReport, quickReport } = useReport();
  const [period, setPeriod] = useState("monthly");

  const handleGenerate = async (useLLM: boolean) => {
    if (useLLM) {
      await generateReport(period);
    } else {
      await quickReport();
    }
  };

  const handleDownload = () => {
    if (!report) return;
    const blob = new Blob([report.report], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `sales_report_${report.period}_${new Date().toISOString().split("T")[0]}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex flex-wrap items-end gap-4">
        <GlassCard padding="sm" className="flex items-center gap-4">
          <div>
            <label className="block text-[10px] text-slate-500 mb-1 uppercase tracking-wider">
              Report Period
            </label>
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="glass-input !w-40 !py-2 text-sm"
            >
              <option value="daily">Daily</option>
              <option value="weekly">Weekly</option>
              <option value="monthly">Monthly</option>
            </select>
          </div>

          <button
            onClick={() => handleGenerate(false)}
            disabled={loading}
            className="btn-secondary text-sm mt-4"
          >
            {loading ? "Generating..." : "Quick Report (No LLM)"}
          </button>

          <button
            onClick={() => handleGenerate(true)}
            disabled={loading}
            className="btn-primary text-sm mt-4"
          >
            {loading ? "Generating..." : "AI-Generated Report"}
          </button>

          {report && (
            <button onClick={handleDownload} className="btn-secondary text-sm mt-4 flex items-center gap-1.5">
              <Download className="w-4 h-4" /> Download
            </button>
          )}
        </GlassCard>
      </div>

      {error && (
        <GlassCard>
          <p className="text-red-400 text-sm">Error: {error}</p>
        </GlassCard>
      )}

      {loading && !report && (
        <div className="flex items-center justify-center h-64">
          <div className="spinner mr-3" />
          <span className="text-slate-400">Generating report...</span>
        </div>
      )}

      {report && (
        <>
          {/* KPI Summary */}
          {report.kpis && (
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
              <KPICard
                title="Total Revenue"
                value={formatCurrency(report.kpis.total_revenue)}
                change={report.kpis.growth_rate}
                accent="blue"
                icon={<DollarSign className="w-6 h-6 text-blue-400" />}
              />
              <KPICard
                title="Total Profit"
                value={formatCurrency(report.kpis.total_profit)}
                accent="green"
                icon={<TrendingUp className="w-6 h-6 text-green-400" />}
              />
              <KPICard
                title="Total Orders"
                value={report.kpis.total_orders.toLocaleString()}
                accent="purple"
                icon={<Package className="w-6 h-6 text-purple-400" />}
              />
              <KPICard
                title="Top Product"
                value={report.kpis.top_product}
                accent="orange"
                icon={<Star className="w-6 h-6 text-orange-400" />}
              />
              <KPICard
                title="Anomalies"
                value={report.anomaly_count.toString()}
                accent="orange"
                icon={<AlertTriangle className="w-6 h-6 text-orange-400" />}
              />
            </div>
          )}

          {/* Highlights & Concerns */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {report.highlights.length > 0 && (
              <GlassCard accent="green">
                <h3 className="text-sm font-semibold text-green-400 mb-3 flex items-center gap-1.5">
                  <CheckCircle className="w-4 h-4" /> Highlights
                </h3>
                <ul className="space-y-2">
                  {report.highlights.map((h, i) => (
                    <li
                      key={i}
                      className="text-sm text-slate-300 flex items-start gap-2"
                    >
                      <span className="text-green-400 shrink-0 mt-0.5">•</span>
                      {h}
                    </li>
                  ))}
                </ul>
              </GlassCard>
            )}

            {report.concerns.length > 0 && (
              <GlassCard accent="orange">
                <h3 className="text-sm font-semibold text-orange-400 mb-3 flex items-center gap-1.5">
                  <AlertTriangle className="w-4 h-4" /> Concerns
                </h3>
                <ul className="space-y-2">
                  {report.concerns.map((c, i) => (
                    <li
                      key={i}
                      className="text-sm text-slate-300 flex items-start gap-2"
                    >
                      <span className="text-orange-400 shrink-0 mt-0.5">•</span>
                      {c}
                    </li>
                  ))}
                </ul>
              </GlassCard>
            )}
          </div>

          {/* Full Report */}
          <GlassCard>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-slate-300">
                Full Report
              </h3>
              {report.metadata && (
                <div className="flex gap-3 text-[10px] text-slate-500">
                  {report.metadata.provider && (
                    <span className="flex items-center gap-1"><Link className="w-3 h-3" /> {report.metadata.provider}</span>
                  )}
                  {report.metadata.estimated_cost_usd !== undefined && (
                    <span className="flex items-center gap-1"><DollarSign className="w-3 h-3" /> ${report.metadata.estimated_cost_usd.toFixed(4)}</span>
                  )}
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {new Date(report.metadata.generated_at).toLocaleString()}</span>
                </div>
              )}
            </div>

            <div className="text-sm text-slate-300 leading-relaxed">
              <MarkdownRenderer content={report.report} />
            </div>
          </GlassCard>
        </>
      )}

      {/* Empty state */}
      {!report && !loading && (
        <GlassCard className="text-center py-16">
          <div className="flex justify-center mb-4">
            <FileText className="w-10 h-10 text-slate-500" />
          </div>
          <p className="text-slate-300 font-medium text-lg">
            Generate an Executive Report
          </p>
          <p className="text-slate-500 text-sm mt-2 max-w-md mx-auto">
            Click one of the buttons above to generate a comprehensive sales
            performance report. Choose "Quick Report" for instant analytics or
            "AI-Generated" for a detailed narrative with insights.
          </p>
        </GlassCard>
      )}
    </div>
  );
}
