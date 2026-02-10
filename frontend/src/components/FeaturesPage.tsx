"use client";

import {
  Brain,
  Search,
  MessageSquare,
  BarChart3,
  AlertTriangle,
  FileText,
  Zap,
  Bot,
  Database,
  Layers,
  GitBranch,
  RefreshCw,
  ArrowRight,
  Globe,
  Cpu,
  Shield,
  Clock,
  Target,
  TrendingUp,
  Network,
} from "lucide-react";
import { GlassCard } from "./GlassCard";

interface FeaturesPageProps {
  onTryIt: () => void;
}

/* ------- Agent Cards Data ------- */
const AGENTS = [
  {
    name: "Coordinator Agent",
    desc: "Classifies user intent using LLM with rule-based fallback. Extracts structured parameters (metrics, dimensions, filters, time periods) and routes to the optimal specialist agent pipeline.",
    capabilities: [
      "Intent Classification (6 categories)",
      "Parameter Extraction (NL to structured)",
      "Dynamic Agent Routing",
      "Confidence Scoring",
    ],
    icon: Brain,
    gradient: "from-blue-500 to-indigo-600",
  },
  {
    name: "Retrieval Agent",
    desc: "Accesses the data layer through DataFrame filtering and hybrid search. Combines structured queries with semantic search for comprehensive data access.",
    capabilities: [
      "DataFrame Filtering (category, region, time)",
      "Hybrid BM25 + FAISS Search",
      "Data Summary Generation",
      "Time Period Resolution",
    ],
    icon: Search,
    gradient: "from-cyan-500 to-blue-600",
  },
  {
    name: "Analytics Agent",
    desc: "Performs deterministic computations: KPIs, aggregations, growth metrics (MoM/QoQ/YoY), top/bottom analysis, and period comparisons without LLM involvement for accuracy.",
    capabilities: [
      "KPI Computation (revenue, profit, AOV)",
      "Revenue by Dimension Aggregation",
      "Growth Analysis (MoM, QoQ, YoY)",
      "Period-over-Period Comparison",
    ],
    icon: BarChart3,
    gradient: "from-purple-500 to-pink-600",
  },
  {
    name: "Anomaly Agent",
    desc: "Detects unusual patterns using multiple statistical methods. Each anomaly includes severity rating, natural language explanation, and supporting metrics.",
    capabilities: [
      "Z-Score Monthly Outlier Detection",
      "Region/Category % Change Alerts",
      "Product-Level Outlier Flagging",
      "Channel Distribution Shift Detection",
    ],
    icon: AlertTriangle,
    gradient: "from-orange-500 to-red-600",
  },
  {
    name: "Summary Agent",
    desc: "Generates grounded natural language responses using LLM with anti-hallucination guardrails. Maintains multi-turn conversation memory for contextual follow-ups.",
    capabilities: [
      "Grounded NL Generation",
      "Multi-Turn Conversation Memory",
      "Anomaly Explanation Narratives",
      "Source Citation Integration",
    ],
    icon: MessageSquare,
    gradient: "from-emerald-500 to-teal-600",
  },
  {
    name: "Report Agent",
    desc: "Produces structured executive reports combining KPIs, trend analysis, anomaly highlights, and strategic recommendations. Supports daily, weekly, and monthly periods.",
    capabilities: [
      "AI-Generated Executive Reports",
      "Quick Reports (No LLM, Instant)",
      "Highlights & Concerns Extraction",
      "Markdown + Download Export",
    ],
    icon: FileText,
    gradient: "from-yellow-500 to-orange-600",
  },
];

/* ------- Technical Features ------- */
const TECH_FEATURES = [
  {
    title: "Hybrid Search Engine",
    desc: "Combines BM25 sparse keyword matching with FAISS dense semantic search, fused via Reciprocal Rank Fusion (RRF, k=60) for optimal retrieval.",
    icon: Search,
    details: ["BM25 Okapi Scoring", "FAISS Inner Product Index", "384-dim Embeddings", "RRF Fusion (configurable k)"],
  },
  {
    title: "Agentic RAG Pipeline",
    desc: "Goes beyond basic RAG with query analysis, multi-hop retrieval, context evaluation, and optional self-verification for complex queries.",
    icon: GitBranch,
    details: ["Query Decomposition", "Multi-Hop Retrieval", "Context Sufficiency Check", "Source Attribution"],
  },
  {
    title: "DAG Orchestrator",
    desc: "Directed Acyclic Graph execution engine that resolves agent dependencies, runs independent agents in parallel, and supports retries with backoff.",
    icon: Network,
    details: ["Topological Sort Execution", "Parallel Agent Groups", "Retry with Exp. Backoff", "Execution Trace Logging"],
  },
  {
    title: "Multi-LLM Support",
    desc: "Unified interface across OpenAI GPT-4o, Anthropic Claude 4.5, and Google Gemini 3 Pro with hot-swappable provider switching.",
    icon: Globe,
    details: ["OpenAI GPT-4o", "Claude 4.5 Sonnet", "Gemini 3 Pro", "Per-Query Cost Tracking"],
  },
  {
    title: "Query Cache",
    desc: "Thread-safe LRU cache with configurable TTL. Tracks hit rates, evictions, and estimated cost savings from cached responses.",
    icon: Zap,
    details: ["LRU Eviction Policy", "Configurable TTL", "Hit Rate Analytics", "Cost Savings Tracking"],
  },
  {
    title: "Data Ingestion",
    desc: "Automated pipeline: CSV upload, schema detection, column standardization, feature enrichment (time, profit margin), and text chunk generation for RAG indexing.",
    icon: Database,
    details: ["Auto Schema Detection", "Column Standardization", "Feature Enrichment", "Row + Aggregate Chunking"],
  },
];

/* ------- Component ------- */
export function FeaturesPage({ onTryIt }: FeaturesPageProps) {
  return (
    <div className="flex-1 overflow-y-auto">
      {/* Header */}
      <section className="px-6 pt-16 pb-12 text-center relative">
        <div className="absolute top-10 left-[20%] w-64 h-64 bg-purple-500/8 rounded-full blur-[100px]" />
        <div className="absolute top-20 right-[20%] w-48 h-48 bg-blue-500/8 rounded-full blur-[80px]" />

        <div className="relative">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs text-slate-400 mb-6">
            <Layers className="w-3 h-3 text-purple-400" />
            Platform Capabilities
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-4">
            Features & Architecture
          </h1>
          <p className="text-slate-400 max-w-2xl mx-auto text-lg">
            A deep dive into the six specialized AI agents, hybrid search
            engine, agentic RAG pipeline, and the technical infrastructure
            powering the platform.
          </p>
        </div>
      </section>

      {/* Agent Cards */}
      <section className="px-6 pb-20">
        <div className="max-w-6xl mx-auto">
          <div className="flex items-center gap-3 mb-10">
            <Bot className="w-6 h-6 text-blue-400" />
            <h2 className="text-2xl font-bold text-white">
              Multi-Agent System
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {AGENTS.map((agent) => (
              <div
                key={agent.name}
                className="glass-card-hover p-6 flex flex-col"
              >
                <div className="flex items-center gap-3 mb-4">
                  <div
                    className={`w-10 h-10 rounded-xl bg-gradient-to-br ${agent.gradient} flex items-center justify-center shrink-0 shadow-lg`}
                  >
                    <agent.icon className="w-5 h-5 text-white" />
                  </div>
                  <h3 className="text-sm font-semibold text-white">
                    {agent.name}
                  </h3>
                </div>

                <p className="text-xs text-slate-400 leading-relaxed mb-4 flex-1">
                  {agent.desc}
                </p>

                <div className="space-y-1.5 pt-3 border-t border-white/5">
                  {agent.capabilities.map((cap) => (
                    <div
                      key={cap}
                      className="flex items-center gap-2 text-[11px] text-slate-500"
                    >
                      <div className="w-1 h-1 rounded-full bg-slate-600 shrink-0" />
                      {cap}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pipeline Flow */}
      <section className="px-6 pb-20">
        <div className="max-w-5xl mx-auto">
          <GlassCard padding="lg">
            <div className="flex items-center gap-3 mb-6">
              <RefreshCw className="w-5 h-5 text-cyan-400" />
              <h3 className="text-lg font-semibold text-white">
                Query Processing Pipeline
              </h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-5 gap-4 items-start">
              {[
                { step: "01", title: "Classify", desc: "LLM classifies intent and extracts structured parameters", icon: Target, color: "blue" },
                { step: "02", title: "Retrieve", desc: "Hybrid BM25+FAISS search with multi-hop refinement", icon: Search, color: "cyan" },
                { step: "03", title: "Analyze", desc: "Parallel analytics and anomaly detection agents", icon: Cpu, color: "purple" },
                { step: "04", title: "Synthesize", desc: "LLM generates grounded response with citations", icon: Brain, color: "emerald" },
                { step: "05", title: "Deliver", desc: "Formatted response with metadata, sources, and cost", icon: Zap, color: "yellow" },
              ].map((phase, i, arr) => (
                <div key={phase.step} className="text-center">
                  <div className="flex flex-col items-center">
                    <span className="text-[10px] text-slate-600 font-mono mb-2">
                      {phase.step}
                    </span>
                    <div className={`w-11 h-11 rounded-xl bg-${phase.color}-500/15 border border-${phase.color}-500/20 flex items-center justify-center mb-3`}>
                      <phase.icon className={`w-5 h-5 text-${phase.color}-400`} />
                    </div>
                    <p className="text-xs font-semibold text-white mb-1">
                      {phase.title}
                    </p>
                    <p className="text-[10px] text-slate-500 leading-relaxed">
                      {phase.desc}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      </section>

      {/* Technical Features Grid */}
      <section className="px-6 pb-24">
        <div className="max-w-6xl mx-auto">
          <div className="flex items-center gap-3 mb-10">
            <Cpu className="w-6 h-6 text-purple-400" />
            <h2 className="text-2xl font-bold text-white">
              Technical Infrastructure
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {TECH_FEATURES.map((feat) => (
              <div key={feat.title} className="glass-card-hover p-6">
                <div className="flex items-center gap-3 mb-3">
                  <feat.icon className="w-5 h-5 text-blue-400 shrink-0" />
                  <h3 className="text-sm font-semibold text-white">
                    {feat.title}
                  </h3>
                </div>
                <p className="text-xs text-slate-400 leading-relaxed mb-4">
                  {feat.desc}
                </p>
                <div className="grid grid-cols-2 gap-1.5">
                  {feat.details.map((d) => (
                    <span
                      key={d}
                      className="text-[10px] text-slate-500 px-2 py-1 rounded bg-white/3 border border-white/5"
                    >
                      {d}
                    </span>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="px-6 pb-20">
        <div className="max-w-3xl mx-auto text-center">
          <GlassCard padding="lg">
            <TrendingUp className="w-8 h-8 text-blue-400 mx-auto mb-4" />
            <h3 className="text-xl font-bold text-white mb-2">
              Ready to explore your data?
            </h3>
            <p className="text-sm text-slate-400 mb-6">
              Launch the dashboard to start asking questions, analyzing trends,
              and generating reports.
            </p>
            <button
              onClick={onTryIt}
              className="inline-flex items-center gap-2 px-8 py-3 rounded-xl text-sm font-semibold bg-gradient-to-r from-blue-500 to-purple-600 text-white hover:shadow-xl hover:shadow-blue-500/25 transition-all"
            >
              Open Dashboard
              <ArrowRight className="w-4 h-4" />
            </button>
          </GlassCard>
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
