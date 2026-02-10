"use client";

import {
  Brain,
  ArrowRight,
  BarChart3,
  MessageSquare,
  AlertTriangle,
  FileText,
  Zap,
  Search,
  Bot,
  Globe,
  TrendingUp,
  Shield,
} from "lucide-react";

interface HeroPageProps {
  onGetStarted: () => void;
  onNavigateToTab?: (tab: "chat" | "analytics" | "anomalies" | "report") => void;
}

const STATS = [
  { label: "Agent Pipeline", value: "9 Agents", icon: Bot },
  { label: "Search Engine", value: "Hybrid", icon: Search },
  { label: "LLM Providers", value: "3 Models", icon: Globe },
  { label: "Response Time", value: "<2s Avg", icon: Zap },
];

const CAPABILITIES = [
  {
    title: "Conversational Q&A",
    desc: "Ask natural language questions about your sales data with multi-turn memory and grounded answers.",
    icon: MessageSquare,
    color: "from-blue-500 to-cyan-500",
    glow: "shadow-blue-500/20",
    hoverGlow: "rgba(59,130,246,0.35)",
    tab: "chat" as const,
  },
  {
    title: "Analytics Engine",
    desc: "KPIs, aggregations, growth analysis, and interactive charts computed in real-time.",
    icon: BarChart3,
    color: "from-purple-500 to-pink-500",
    glow: "shadow-purple-500/20",
    hoverGlow: "rgba(139,92,246,0.35)",
    tab: "analytics" as const,
  },
  {
    title: "Anomaly Detection",
    desc: "Statistical Z-score and percentage-change methods to surface unusual patterns automatically.",
    icon: AlertTriangle,
    color: "from-orange-500 to-red-500",
    glow: "shadow-orange-500/20",
    hoverGlow: "rgba(249,115,22,0.35)",
    tab: "anomalies" as const,
  },
  {
    title: "Executive Reports",
    desc: "AI-generated daily, weekly, or monthly summaries with KPI highlights and concerns.",
    icon: FileText,
    color: "from-emerald-500 to-teal-500",
    glow: "shadow-emerald-500/20",
    hoverGlow: "rgba(16,185,129,0.35)",
    tab: "report" as const,
  },
];

export function HeroPage({ onGetStarted, onNavigateToTab }: HeroPageProps) {
  return (
    <div className="flex-1 overflow-y-auto">
      {/* Hero Section */}
      <section className="relative px-6 pt-20 pb-28 overflow-hidden">
        {/* Animated background orbs */}
        <div className="absolute top-20 left-[10%] w-72 h-72 bg-blue-500/10 rounded-full blur-[100px] animate-float" />
        <div className="absolute bottom-10 right-[15%] w-96 h-96 bg-purple-500/10 rounded-full blur-[120px] animate-float" style={{ animationDelay: "2s" }} />
        <div className="absolute top-40 right-[30%] w-48 h-48 bg-cyan-500/8 rounded-full blur-[80px] animate-float" style={{ animationDelay: "4s" }} />

        <div className="relative max-w-5xl mx-auto text-center">
          {/* Badge */}
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs text-slate-400 mb-8">
            <Zap className="w-3 h-3 text-yellow-400" />
            Powered by Multi-Agent Orchestration + Agentic RAG
          </div>

          {/* Heading */}
          <h1 className="text-5xl md:text-7xl font-bold tracking-tight leading-[1.1] mb-6">
            <span className="text-white">Sales Intelligence</span>
            <br />
            <span className="bg-gradient-to-r from-blue-400 via-purple-400 to-cyan-400 bg-clip-text text-transparent">
              Reimagined with AI
            </span>
          </h1>

          {/* Subtitle */}
          <p className="text-lg md:text-xl text-slate-400 max-w-2xl mx-auto mb-10 leading-relaxed">
            A multi-agent platform that transforms raw sales data into
            actionable intelligence through conversational AI, real-time
            analytics, anomaly detection, and executive reporting.
          </p>

          {/* CTA Buttons */}
          <div className="flex items-center justify-center gap-4">
            <button
              onClick={onGetStarted}
              className="group flex items-center gap-2 px-8 py-3.5 rounded-xl text-sm font-semibold bg-gradient-to-r from-blue-500 to-purple-600 text-white hover:shadow-xl hover:shadow-blue-500/25 transition-all duration-300 hover:-translate-y-0.5"
            >
              Launch Dashboard
              <ArrowRight className="w-4 h-4 group-hover:translate-x-1 transition-transform" />
            </button>
            <a
              href="#capabilities"
              className="px-8 py-3.5 rounded-xl text-sm font-semibold text-slate-300 border border-white/15 hover:bg-white/5 hover:border-white/25 transition-all"
            >
              Explore Features
            </a>
          </div>
        </div>
      </section>

      {/* Stats Bar */}
      <section className="px-6 -mt-10 relative z-10">
        <div className="max-w-4xl mx-auto">
          <div className="glass-card p-1 grid grid-cols-2 md:grid-cols-4 divide-x divide-white/5">
            {STATS.map((stat) => (
              <div key={stat.label} className="px-6 py-5 text-center">
                <stat.icon className="w-5 h-5 text-blue-400 mx-auto mb-2" />
                <p className="text-lg font-bold text-white">{stat.value}</p>
                <p className="text-[11px] text-slate-500 mt-0.5">{stat.label}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Capabilities */}
      <section id="capabilities" className="px-6 py-24">
        <div className="max-w-6xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl font-bold text-white mb-4">
              Four Pillars of Intelligence
            </h2>
            <p className="text-slate-400 max-w-xl mx-auto">
              Each capability is powered by a specialized AI agent that
              collaborates within an orchestrated pipeline.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {CAPABILITIES.map((cap) => (
              <button
                key={cap.title}
                onClick={() => onNavigateToTab?.(cap.tab)}
                className="relative glass-card p-7 group cursor-pointer text-left transition-all duration-300 hover:-translate-y-1 overflow-hidden"
                style={{ isolation: "isolate" }}
              >
                {/* Backlit gradient glow on hover */}
                <div
                  className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500 -z-10"
                  style={{
                    background: `radial-gradient(600px circle at 50% 100%, ${cap.hoverGlow}, transparent 60%)`,
                  }}
                />
                <div
                  className="absolute -inset-px rounded-2xl opacity-0 group-hover:opacity-100 transition-opacity duration-500 -z-10"
                  style={{
                    background: `linear-gradient(135deg, ${cap.hoverGlow}, transparent 50%)`,
                    filter: "blur(1px)",
                  }}
                />
                <div
                  className={`w-12 h-12 rounded-xl bg-gradient-to-br ${cap.color} flex items-center justify-center mb-5 shadow-lg ${cap.glow} group-hover:scale-110 group-hover:shadow-xl transition-all duration-300`}
                >
                  <cap.icon className="w-6 h-6 text-white" />
                </div>
                <h3 className="text-lg font-semibold text-white mb-2 group-hover:text-white/95">
                  {cap.title}
                </h3>
                <p className="text-sm text-slate-400 leading-relaxed group-hover:text-slate-300 transition-colors">
                  {cap.desc}
                </p>
                <div className="mt-4 flex items-center gap-1 text-xs text-slate-500 group-hover:text-white/70 transition-colors">
                  <span>Open</span>
                  <ArrowRight className="w-3 h-3 group-hover:translate-x-1 transition-transform" />
                </div>
              </button>
            ))}
          </div>
        </div>
      </section>

      {/* Architecture Preview */}
      <section className="px-6 pb-24">
        <div className="max-w-5xl mx-auto">
          <div className="glass-card p-8 md:p-12">
            <div className="flex items-center gap-3 mb-8">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-blue-500/20 to-purple-500/20 border border-white/10 flex items-center justify-center">
                <Brain className="w-5 h-5 text-blue-400" />
              </div>
              <div>
                <h3 className="text-lg font-semibold text-white">
                  Multi-Agent Architecture
                </h3>
                <p className="text-xs text-slate-500">
                  DAG-based orchestrator with parallel execution
                </p>
              </div>
            </div>

            {/* Pipeline visualization */}
            <div className="flex flex-col md:flex-row items-center gap-4 md:gap-0 justify-between">
              {[
                { name: "Coordinator", desc: "Intent + Route", icon: Brain, color: "blue" },
                { name: "Retrieval", desc: "BM25 + FAISS", icon: Search, color: "cyan" },
                { name: "Analytics", desc: "KPIs + Growth", icon: TrendingUp, color: "purple" },
                { name: "Anomaly", desc: "Z-score + %Chg", icon: AlertTriangle, color: "orange" },
                { name: "Summary", desc: "LLM Synthesis", icon: FileText, color: "emerald" },
              ].map((agent, i, arr) => (
                <div key={agent.name} className="flex items-center gap-3 md:gap-0">
                  <div className="flex flex-col items-center text-center w-28">
                    <div
                      className={`w-11 h-11 rounded-xl bg-${agent.color}-500/15 border border-${agent.color}-500/25 flex items-center justify-center mb-2`}
                    >
                      <agent.icon className={`w-5 h-5 text-${agent.color}-400`} />
                    </div>
                    <p className="text-xs font-medium text-white">{agent.name}</p>
                    <p className="text-[10px] text-slate-500">{agent.desc}</p>
                  </div>
                  {i < arr.length - 1 && (
                    <ArrowRight className="w-4 h-4 text-slate-600 hidden md:block mx-2 shrink-0" />
                  )}
                </div>
              ))}
            </div>

            {/* Tech badges */}
            <div className="mt-8 pt-6 border-t border-white/5 flex flex-wrap gap-2">
              {[
                "BM25", "FAISS", "Sentence Transformers", "OpenAI", "Claude",
                "Gemini", "FastAPI", "Next.js", "TypeScript", "Agentic RAG",
              ].map((tech) => (
                <span
                  key={tech}
                  className="px-3 py-1 rounded-full bg-white/5 border border-white/8 text-[11px] text-slate-400"
                >
                  {tech}
                </span>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* Footer */}
      <footer className="border-t border-white/5 px-6 py-8">
        <div className="max-w-5xl mx-auto flex items-center justify-between text-xs text-slate-600">
          <div className="flex items-center gap-2">
            <Brain className="w-4 h-4" />
            <span>Sales Intelligence Platform</span>
          </div>
          <div className="flex items-center gap-1">
            <Shield className="w-3 h-3" />
            <span>Blend360 AI Engineer Assessment</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
