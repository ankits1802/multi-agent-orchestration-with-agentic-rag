"use client";

import { type ReactNode } from "react";
import {
  MessageSquare,
  BarChart3,
  Search,
  FileText,
} from "lucide-react";
import type { TabId } from "@/types";

interface NavigationProps {
  activeTab: TabId;
  onTabChange: (tab: TabId) => void;
}

const TABS: { id: TabId; label: string; icon: ReactNode }[] = [
  { id: "chat", label: "Chat Assistant", icon: <MessageSquare className="w-4 h-4" /> },
  { id: "analytics", label: "Analytics Dashboard", icon: <BarChart3 className="w-4 h-4" /> },
  { id: "anomalies", label: "Anomaly Alerts", icon: <Search className="w-4 h-4" /> },
  { id: "report", label: "Executive Report", icon: <FileText className="w-4 h-4" /> },
];

export function Navigation({ activeTab, onTabChange }: NavigationProps) {
  return (
    <nav className="border-b backdrop-blur-sm" style={{ borderColor: "var(--glass-border)", background: "var(--glass-bg)" }}>
      <div className="max-w-7xl mx-auto px-6">
        <div className="flex items-center gap-1.5 py-2">
          {TABS.map((tab) => (
            <button
              key={tab.id}
              onClick={() => onTabChange(tab.id)}
              className={`flex items-center gap-2 px-5 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 whitespace-nowrap ${
                activeTab === tab.id
                  ? "bg-blue-500/15 border border-blue-500/30 shadow-[0_0_20px_rgba(59,130,246,0.1)]"
                  : "hover:bg-black/5 dark:hover:bg-white/5"
              }`}
              style={{
                color: activeTab === tab.id ? "var(--text-primary)" : "var(--text-secondary)",
              }}
            >
              {tab.icon}
              {tab.label}
            </button>
          ))}
        </div>
      </div>
    </nav>
  );
}
