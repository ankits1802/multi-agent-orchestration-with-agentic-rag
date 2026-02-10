"use client";

import { ReactNode } from "react";
import clsx from "clsx";

interface GlassCardProps {
  children: ReactNode;
  className?: string;
  hover?: boolean;
  accent?: "blue" | "purple" | "green" | "orange" | "none";
  padding?: "sm" | "md" | "lg";
}

export function GlassCard({
  children,
  className = "",
  hover = false,
  accent = "none",
  padding = "md",
}: GlassCardProps) {
  const accentClass = {
    blue: "kpi-blue",
    purple: "kpi-purple",
    green: "kpi-green",
    orange: "kpi-orange",
    none: "",
  }[accent];

  const paddingClass = {
    sm: "p-3",
    md: "p-5",
    lg: "p-6",
  }[padding];

  return (
    <div
      className={clsx(
        hover ? "glass-card-hover" : "glass-card",
        accentClass,
        paddingClass,
        className
      )}
    >
      {children}
    </div>
  );
}
