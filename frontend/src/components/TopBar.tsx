"use client";

import { useState } from "react";
import type { PageId } from "@/types";
import type { PlatformConfig } from "@/types";
import { useTheme } from "./ThemeProvider";
import {
  Brain,
  LayoutDashboard,
  Sparkles,
  Shield,
  Database,
  ChevronRight,
  ChevronDown,
  Sun,
  Moon,
  Table2,
} from "lucide-react";

interface TopBarProps {
  currentPage: PageId;
  onNavigate: (page: PageId) => void;
  onDashboard: () => void;
  config: PlatformConfig | null;
  onSwitchProvider?: (provider: string) => void;
  onOpenDataViewer?: () => void;
}

const NAV_ITEMS: { id: PageId; label: string; icon: React.ReactNode }[] = [
  { id: "hero", label: "Home", icon: <Brain className="w-4 h-4" /> },
  { id: "features", label: "Features", icon: <Sparkles className="w-4 h-4" /> },
  { id: "security", label: "Security", icon: <Shield className="w-4 h-4" /> },
  {
    id: "dashboard",
    label: "Dashboard",
    icon: <LayoutDashboard className="w-4 h-4" />,
  },
];

const PROVIDER_LABELS: Record<string, { label: string; accent: string }> = {
  openai: { label: "OpenAI", accent: "text-emerald-300 bg-emerald-500/10 border-emerald-500/20" },
  anthropic: { label: "Anthropic", accent: "text-orange-300 bg-orange-500/10 border-orange-500/20" },
  gemini: { label: "Gemini", accent: "text-blue-300 bg-blue-500/10 border-blue-500/20" },
};

export function TopBar({
  currentPage,
  onNavigate,
  onDashboard,
  config,
  onSwitchProvider,
  onOpenDataViewer,
}: TopBarProps) {
  const { theme, toggleTheme } = useTheme();
  const [showProviderMenu, setShowProviderMenu] = useState(false);

  const activeProvider = config?.active_provider ?? "openai";
  const providerStyle = PROVIDER_LABELS[activeProvider] ?? PROVIDER_LABELS.openai;

  return (
    <header className="sticky top-0 z-50 border-b backdrop-blur-xl"
      style={{
        borderColor: "var(--glass-border)",
        background: theme === "dark" ? "rgba(10,10,26,0.80)" : "rgba(255,255,255,0.85)",
      }}
    >
      <div className="max-w-7xl mx-auto px-6 py-3 flex items-center justify-between">
        {/* Logo */}
        <button
          onClick={() => onNavigate("hero")}
          className="flex items-center gap-3 group"
        >
          <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center shadow-lg shadow-blue-500/20 group-hover:shadow-blue-500/40 transition-shadow">
            <Brain className="w-5 h-5 text-white" />
          </div>
          <div className="hidden sm:block">
            <h1 className="text-sm font-semibold tracking-tight leading-tight" style={{ color: "var(--text-primary)" }}>
              Sales Intelligence
            </h1>
            <p className="text-[10px] leading-tight" style={{ color: "var(--text-muted)" }}>
              Multi-Agent AI Platform
            </p>
          </div>
        </button>

        {/* Primary Navigation */}
        <nav className="flex items-center gap-1">
          {NAV_ITEMS.map((item) => {
            const isActive = currentPage === item.id;
            return (
              <button
                key={item.id}
                onClick={() =>
                  item.id === "dashboard" ? onDashboard() : onNavigate(item.id)
                }
                className={`flex items-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-medium transition-all duration-200 ${
                  isActive
                    ? "border shadow-sm"
                    : "hover:bg-black/5 dark:hover:bg-white/5"
                }`}
                style={{
                  color: isActive ? "var(--text-primary)" : "var(--text-secondary)",
                  background: isActive ? "var(--glass-bg)" : undefined,
                  borderColor: isActive ? "var(--glass-border)" : "transparent",
                }}
              >
                {item.icon}
                <span className="hidden md:inline">{item.label}</span>
              </button>
            );
          })}
        </nav>

        {/* Right Side: Controls */}
        <div className="flex items-center gap-2">
          {/* Data Viewer Button */}
          {config?.data_loaded && onOpenDataViewer && (
            <button
              onClick={onOpenDataViewer}
              className="flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs hover:bg-black/5 dark:hover:bg-white/5 transition-all"
              style={{ color: "var(--text-secondary)" }}
              title="View loaded CSV data"
            >
              <Table2 className="w-3.5 h-3.5" />
              <span className="hidden lg:inline">Data</span>
            </button>
          )}

          {/* Theme Toggle */}
          <button
            onClick={toggleTheme}
            className="p-2 rounded-lg hover:bg-black/5 dark:hover:bg-white/5 transition-all"
            style={{ color: "var(--text-secondary)" }}
            title={`Switch to ${theme === "dark" ? "light" : "dark"} mode`}
          >
            {theme === "dark" ? (
              <Sun className="w-4 h-4" />
            ) : (
              <Moon className="w-4 h-4" />
            )}
          </button>

          {/* Data Status */}
          {config && (
            <div className="flex items-center gap-1.5 text-xs">
              <Database className="w-3 h-3" style={{ color: "var(--text-muted)" }} />
              <div
                className={`w-1.5 h-1.5 rounded-full ${
                  config.data_loaded
                    ? "bg-emerald-400 shadow-[0_0_6px_rgba(16,185,129,0.6)]"
                    : "bg-red-400"
                }`}
              />
              <span className="hidden lg:inline" style={{ color: "var(--text-muted)" }}>
                {config.data_loaded ? "Live" : "Offline"}
              </span>
            </div>
          )}

          {/* Model Switcher Dropdown */}
          {config && config.available_providers.length > 0 && (
            <div className="relative">
              <button
                onClick={() => setShowProviderMenu(!showProviderMenu)}
                className={`flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium border transition-all ${providerStyle.accent}`}
              >
                <div className="w-1.5 h-1.5 rounded-full bg-current" />
                <span>{providerStyle.label}</span>
                <ChevronDown className={`w-3 h-3 transition-transform ${showProviderMenu ? "rotate-180" : ""}`} />
              </button>

              {showProviderMenu && (
                <>
                  <div
                    className="fixed inset-0 z-40"
                    onClick={() => setShowProviderMenu(false)}
                  />
                  <div className="absolute right-0 top-full mt-1 z-50 w-48 glass-card p-1.5 border shadow-xl" style={{ borderColor: "var(--glass-border)" }}>
                    {config.available_providers.map((provider) => {
                      const style = PROVIDER_LABELS[provider] ?? PROVIDER_LABELS.openai;
                      const isActive = provider === activeProvider;
                      const model = config.models?.[provider] ?? "";
                      return (
                        <button
                          key={provider}
                          onClick={() => {
                            onSwitchProvider?.(provider);
                            setShowProviderMenu(false);
                          }}
                          className={`w-full flex items-center justify-between px-3 py-2 rounded-lg text-xs transition-all ${
                            isActive
                              ? "bg-blue-500/10"
                              : "hover:bg-black/5 dark:hover:bg-white/5"
                          }`}
                          style={{ color: isActive ? "var(--text-primary)" : "var(--text-secondary)" }}
                        >
                          <div className="flex items-center gap-2">
                            <div
                              className={`w-2 h-2 rounded-full ${
                                isActive ? "bg-emerald-400" : "bg-slate-400 dark:bg-slate-600"
                              }`}
                            />
                            <span className="font-medium">{style.label}</span>
                          </div>
                          <span className="text-[10px] truncate max-w-[80px]" style={{ color: "var(--text-muted)" }}>
                            {model}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                </>
              )}
            </div>
          )}

          {currentPage !== "dashboard" && (
            <button
              onClick={onDashboard}
              className="flex items-center gap-1 px-3 py-1.5 rounded-lg text-xs font-medium bg-gradient-to-r from-blue-500 to-purple-600 text-white hover:shadow-lg hover:shadow-blue-500/25 transition-all"
            >
              Open App
              <ChevronRight className="w-3 h-3" />
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
