"use client";

import { useState, useEffect } from "react";
import { Navigation } from "@/components/Navigation";
import { ChatTab } from "@/components/ChatTab";
import { AnalyticsTab } from "@/components/AnalyticsTab";
import { AnomalyTab } from "@/components/AnomalyTab";
import { ReportTab } from "@/components/ReportTab";
import { HeroPage } from "@/components/HeroPage";
import { FeaturesPage } from "@/components/FeaturesPage";
import { SecurityPage } from "@/components/SecurityPage";
import { TopBar } from "@/components/TopBar";
import { ThemeProvider } from "@/components/ThemeProvider";
import { DataPreviewModal } from "@/components/DataPreviewModal";
import { useConfig } from "@/hooks/useApi";
import type { TabId, PageId } from "@/types";

export default function Home() {
  const [currentPage, setCurrentPage] = useState<PageId>("hero");
  const [activeTab, setActiveTab] = useState<TabId>("chat");
  const [showDataViewer, setShowDataViewer] = useState(false);
  const { config, fetchConfig, setProvider } = useConfig();

  useEffect(() => {
    fetchConfig();
  }, [fetchConfig]);

  const goToDashboard = (tab?: TabId) => {
    setCurrentPage("dashboard");
    if (tab) setActiveTab(tab);
  };

  const handleSwitchProvider = async (provider: string) => {
    try {
      await setProvider(provider);
    } catch {
      // Config will refresh on next fetch
    }
  };

  // Hero / Features / Security pages
  if (currentPage !== "dashboard") {
    return (
      <ThemeProvider>
        <main className="relative z-10 min-h-screen flex flex-col">
          <TopBar
            currentPage={currentPage}
            onNavigate={setCurrentPage}
            onDashboard={() => goToDashboard()}
            config={config}
            onSwitchProvider={handleSwitchProvider}
            onOpenDataViewer={() => setShowDataViewer(true)}
          />
          {currentPage === "hero" && (
            <HeroPage
              onGetStarted={() => goToDashboard("chat")}
              onNavigateToTab={(tab) => goToDashboard(tab)}
            />
          )}
          {currentPage === "features" && (
            <FeaturesPage onTryIt={() => goToDashboard("chat")} />
          )}
          {currentPage === "security" && <SecurityPage />}
          {showDataViewer && (
            <DataPreviewModal onClose={() => setShowDataViewer(false)} />
          )}
        </main>
      </ThemeProvider>
    );
  }

  // Dashboard pages
  return (
    <ThemeProvider>
      <main className="relative z-10 min-h-screen flex flex-col">
        <TopBar
          currentPage={currentPage}
          onNavigate={setCurrentPage}
          onDashboard={() => goToDashboard()}
          config={config}
          onSwitchProvider={handleSwitchProvider}
          onOpenDataViewer={() => setShowDataViewer(true)}
        />

        {/* Tab Navigation */}
        <Navigation activeTab={activeTab} onTabChange={setActiveTab} />

        {/* Tab Content */}
        <div className="flex-1 max-w-7xl w-full mx-auto px-6 py-6">
          {activeTab === "chat" && <ChatTab />}
          {activeTab === "analytics" && <AnalyticsTab />}
          {activeTab === "anomalies" && <AnomalyTab />}
          {activeTab === "report" && <ReportTab />}
        </div>

        {showDataViewer && (
          <DataPreviewModal onClose={() => setShowDataViewer(false)} />
        )}
      </main>
    </ThemeProvider>
  );
}
