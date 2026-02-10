"use client";

import { type ReactNode } from "react";
import { GlassCard } from "./GlassCard";

interface KPICardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  change?: number;
  accent?: "blue" | "purple" | "green" | "orange";
  icon?: ReactNode;
}

export function KPICard({
  title,
  value,
  subtitle,
  change,
  accent = "blue",
  icon,
}: KPICardProps) {
  const isPositive = change !== undefined && change >= 0;

  return (
    <GlassCard hover accent={accent} padding="md">
      <div className="flex items-start justify-between">
        <div className="space-y-1">
          <p className="text-xs font-medium text-slate-400 uppercase tracking-wider">
            {title}
          </p>
          <p className="text-2xl font-bold text-white">{value}</p>
          {subtitle && (
            <p className="text-xs text-slate-500">{subtitle}</p>
          )}
        </div>
        {icon && <div className="opacity-60">{icon}</div>}
      </div>

      {change !== undefined && (
        <div className="mt-3 flex items-center gap-1.5">
          <span
            className={`text-xs font-semibold ${
              isPositive ? "text-green-400" : "text-red-400"
            }`}
          >
            {isPositive ? "▲" : "▼"} {Math.abs(change).toFixed(1)}%
          </span>
          <span className="text-xs text-slate-500">vs prev period</span>
        </div>
      )}
    </GlassCard>
  );
}
