"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, AlertCircle, AlertTriangle, Info } from "lucide-react";
import { GlassCard } from "./GlassCard";
import { useAnomalies } from "@/hooks/useApi";
import type { Anomaly } from "@/types";

const SEVERITY_CONFIG = {
  critical: {
    badge: "badge-critical",
    icon: <AlertCircle className="w-4 h-4 text-red-400" />,
    color: "text-red-400",
    bgGlow: "shadow-[0_0_15px_rgba(239,68,68,0.1)]",
  },
  high: {
    badge: "badge-high",
    icon: <AlertTriangle className="w-4 h-4 text-orange-400" />,
    color: "text-orange-400",
    bgGlow: "shadow-[0_0_15px_rgba(245,158,11,0.1)]",
  },
  medium: {
    badge: "badge-medium",
    icon: <Info className="w-4 h-4 text-blue-400" />,
    color: "text-blue-400",
    bgGlow: "",
  },
  low: {
    badge: "badge-low",
    icon: <CheckCircle2 className="w-4 h-4 text-green-400" />,
    color: "text-green-400",
    bgGlow: "",
  },
};

export function AnomalyTab() {
  const { anomalyData, loading, error, detectAnomalies } = useAnomalies();
  const [zThreshold, setZThreshold] = useState(2.0);
  const [pctThreshold, setPctThreshold] = useState(25);
  const [filterSeverity, setFilterSeverity] = useState<string>("all");

  useEffect(() => {
    detectAnomalies(zThreshold, pctThreshold);
  }, []);

  const handleDetect = () => {
    detectAnomalies(zThreshold, pctThreshold);
  };

  const filteredAnomalies =
    anomalyData?.anomalies.filter(
      (a) => filterSeverity === "all" || a.severity === filterSeverity
    ) ?? [];

  return (
    <div className="space-y-6">
      {/* Controls */}
      <div className="flex flex-wrap items-end gap-4">
        <GlassCard padding="sm" className="flex items-center gap-4">
          <div>
            <label className="block text-[10px] text-slate-500 mb-1 uppercase tracking-wider">
              Z-Score Threshold
            </label>
            <input
              type="number"
              value={zThreshold}
              onChange={(e) => setZThreshold(parseFloat(e.target.value))}
              step={0.5}
              min={0.5}
              max={5}
              className="glass-input !w-24 !py-2 text-sm"
            />
          </div>
          <div>
            <label className="block text-[10px] text-slate-500 mb-1 uppercase tracking-wider">
              % Change Threshold
            </label>
            <input
              type="number"
              value={pctThreshold}
              onChange={(e) => setPctThreshold(parseInt(e.target.value))}
              step={5}
              min={5}
              max={100}
              className="glass-input !w-24 !py-2 text-sm"
            />
          </div>
          <button
            onClick={handleDetect}
            disabled={loading}
            className="btn-primary text-sm mt-4"
          >
            {loading ? "Detecting..." : "Run Detection"}
          </button>
        </GlassCard>

        {/* Severity summary */}
        {anomalyData && (
          <div className="flex gap-2">
            {["all", "critical", "high", "medium", "low"].map((sev) => {
              const count =
                sev === "all"
                  ? anomalyData.total
                  : anomalyData.by_severity[sev] ?? 0;
              return (
                <button
                  key={sev}
                  onClick={() => setFilterSeverity(sev)}
                  className={`px-3 py-1.5 rounded-lg text-xs font-medium transition-all ${
                    filterSeverity === sev
                      ? "bg-white/10 text-white border border-white/20"
                      : "text-slate-400 hover:text-white hover:bg-white/5"
                  }`}
                >
                  {sev === "all" ? "All" : sev.charAt(0).toUpperCase() + sev.slice(1)}{" "}
                  ({count})
                </button>
              );
            })}
          </div>
        )}
      </div>

      {error && (
        <GlassCard>
          <p className="text-red-400 text-sm">Error: {error}</p>
        </GlassCard>
      )}

      {/* Anomaly Cards */}
      {filteredAnomalies.length === 0 && !loading && (
        <GlassCard className="text-center py-12">
          <div className="flex justify-center mb-4">
            <CheckCircle2 className="w-10 h-10 text-green-400" />
          </div>
          <p className="text-slate-300 font-medium">No anomalies detected</p>
          <p className="text-slate-500 text-sm mt-1">
            Try adjusting the thresholds to detect more patterns.
          </p>
        </GlassCard>
      )}

      <div className="space-y-3">
        {filteredAnomalies.map((anomaly, i) => (
          <AnomalyCard key={i} anomaly={anomaly} />
        ))}
      </div>
    </div>
  );
}

function AnomalyCard({ anomaly }: { anomaly: Anomaly }) {
  const config = SEVERITY_CONFIG[anomaly.severity] || SEVERITY_CONFIG.low;
  const [expanded, setExpanded] = useState(false);

  return (
    <GlassCard
      hover
      padding="md"
      className={`cursor-pointer ${config.bgGlow}`}
    >
      <div onClick={() => setExpanded(!expanded)}>
        <div className="flex items-start justify-between gap-4">
          <div className="flex-1">
            <div className="flex items-center gap-2 mb-2">
              <span className={config.badge}>{anomaly.severity}</span>
              <span className="text-xs text-slate-500">
                {anomaly.type.replace(/_/g, " ")}
              </span>
              <span className="text-xs text-slate-600">•</span>
              <span className="text-xs text-slate-500">{anomaly.period}</span>
            </div>

            <p className="text-sm text-slate-200 leading-relaxed">
              {anomaly.explanation}
            </p>
          </div>

          {/* Change indicator */}
          <div className="text-right shrink-0">
            {anomaly.change_pct != null && (
              <p
                className={`text-lg font-bold ${
                  anomaly.change_pct < 0 ? "text-red-400" : "text-green-400"
                }`}
              >
                {anomaly.change_pct > 0 ? "+" : ""}
                {anomaly.change_pct.toFixed(1)}%
              </p>
            )}
            {anomaly.z_score != null && anomaly.change_pct == null && (
              <p className="text-lg font-bold text-blue-400">
                Z: {anomaly.z_score.toFixed(2)}
              </p>
            )}
            <p className="text-[10px] text-slate-500">{anomaly.dimension}</p>
          </div>
        </div>

        {expanded && (
          <div className="mt-3 pt-3 border-t border-white/5 grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
            <div>
              <span className="text-slate-500">Metric</span>
              <p className="text-slate-300 font-medium">{anomaly.metric}</p>
            </div>
            <div>
              <span className="text-slate-500">Value</span>
              <p className="text-slate-300 font-medium">
                ${anomaly.value.toLocaleString()}
              </p>
            </div>
            {anomaly.previous_value !== undefined && (
              <div>
                <span className="text-slate-500">Previous</span>
                <p className="text-slate-300 font-medium">
                  ${anomaly.previous_value.toLocaleString()}
                </p>
              </div>
            )}
            {anomaly.z_score !== undefined && (
              <div>
                <span className="text-slate-500">Z-Score</span>
                <p className="text-slate-300 font-medium">
                  {anomaly.z_score.toFixed(2)}
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </GlassCard>
  );
}
