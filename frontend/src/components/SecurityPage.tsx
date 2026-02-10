"use client";

import {
  Shield,
  Lock,
  Eye,
  EyeOff,
  Server,
  Key,
  FileCheck,
  AlertCircle,
  CheckCircle,
  Brain,
  Globe,
  HardDrive,
  ShieldCheck,
  Network,
  UserCheck,
  Database,
} from "lucide-react";
import { GlassCard } from "./GlassCard";

/* ------- Security Principles ------- */
const PRINCIPLES = [
  {
    title: "Data Privacy",
    desc: "All data processing happens server-side. No raw data is transmitted to external LLM APIs. Only aggregated summaries and anonymized context chunks are sent for generation.",
    icon: EyeOff,
    color: "blue",
    practices: [
      "No raw PII sent to LLM providers",
      "Context chunking strips sensitive fields",
      "Server-side data processing only",
      "Environment-variable API key storage",
    ],
  },
  {
    title: "API Key Security",
    desc: "API keys are stored exclusively in environment variables (.env). They are never logged, exposed in API responses, or sent to the frontend. Provider switching is handled server-side.",
    icon: Key,
    color: "purple",
    practices: [
      ".env file with gitignore exclusion",
      "Keys never in API responses",
      "Server-side provider management",
      "Pydantic-settings validation",
    ],
  },
  {
    title: "Input Validation",
    desc: "All user inputs are validated using Pydantic models with strict type enforcement, length limits, regex patterns, and range constraints before reaching any agent.",
    icon: FileCheck,
    color: "emerald",
    practices: [
      "Pydantic model validation on all endpoints",
      "Query length limits (max 2000 chars)",
      "Regex pattern enforcement on enums",
      "Numeric range constraints (thresholds)",
    ],
  },
  {
    title: "LLM Guardrails",
    desc: "System prompts include explicit anti-hallucination rules. The LLM is instructed to only use provided context, never fabricate data, and to cite sources. Deterministic computations bypass the LLM entirely.",
    icon: ShieldCheck,
    color: "orange",
    practices: [
      "Anti-hallucination system prompts",
      "Source citation enforcement",
      "Deterministic analytics (no LLM)",
      "Context-only response generation",
    ],
  },
  {
    title: "Network Security",
    desc: "CORS is configured for the frontend origin. The backend runs on a non-standard port. API endpoints follow REST conventions with proper HTTP methods and status codes.",
    icon: Network,
    color: "cyan",
    practices: [
      "CORS middleware configured",
      "Frontend proxy (no direct backend access)",
      "Proper HTTP status codes",
      "Error message sanitization",
    ],
  },
  {
    title: "Data Integrity",
    desc: "The ingestion pipeline validates CSV structure, standardizes column names, detects schema, and enriches data with derived features. Invalid data is rejected with descriptive errors.",
    icon: Database,
    color: "yellow",
    practices: [
      "CSV structure validation on upload",
      "Column name standardization",
      "Schema auto-detection",
      "Descriptive error messages on rejection",
    ],
  },
];

/* ------- Architecture Security Layers ------- */
const LAYERS = [
  {
    layer: "Frontend",
    items: [
      "No API keys in client code",
      "Proxy all requests through Next.js rewrites",
      "Input sanitization before submission",
      "Error boundaries for graceful failure",
    ],
    icon: Globe,
  },
  {
    layer: "API Gateway",
    items: [
      "CORS policy enforcement",
      "Request body validation (Pydantic)",
      "Rate limiting support (configurable)",
      "Structured error responses",
    ],
    icon: Server,
  },
  {
    layer: "Agent Layer",
    items: [
      "Intent classification with confidence scores",
      "Parameter validation before agent dispatch",
      "Agent timeout and retry policies",
      "Execution trace auditing",
    ],
    icon: Brain,
  },
  {
    layer: "Data Layer",
    items: [
      "In-memory data (no persistent DB exposure)",
      "Read-only DataFrame operations",
      "Cache with TTL eviction",
      "No SQL injection surface",
    ],
    icon: HardDrive,
  },
];

export function SecurityPage() {
  return (
    <div className="flex-1 overflow-y-auto">
      {/* Header */}
      <section className="px-6 pt-16 pb-12 text-center relative">
        <div className="absolute top-10 left-[30%] w-64 h-64 bg-emerald-500/8 rounded-full blur-[100px]" />
        <div className="absolute top-20 right-[25%] w-48 h-48 bg-blue-500/6 rounded-full blur-[80px]" />

        <div className="relative">
          <div className="inline-flex items-center gap-2 px-4 py-1.5 rounded-full bg-white/5 border border-white/10 text-xs text-slate-400 mb-6">
            <Shield className="w-3 h-3 text-emerald-400" />
            Security & Privacy
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-white mb-4">
            Security Architecture
          </h1>
          <p className="text-slate-400 max-w-2xl mx-auto text-lg">
            How the platform protects your data, API credentials, and ensures
            trustworthy AI responses through multiple security layers.
          </p>
        </div>
      </section>

      {/* Security Principles */}
      <section className="px-6 pb-20">
        <div className="max-w-6xl mx-auto">
          <div className="flex items-center gap-3 mb-10">
            <Lock className="w-6 h-6 text-emerald-400" />
            <h2 className="text-2xl font-bold text-white">
              Security Principles
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {PRINCIPLES.map((p) => (
              <div key={p.title} className="glass-card-hover p-6">
                <div className="flex items-center gap-3 mb-4">
                  <div className={`w-10 h-10 rounded-xl bg-${p.color}-500/15 border border-${p.color}-500/20 flex items-center justify-center`}>
                    <p.icon className={`w-5 h-5 text-${p.color}-400`} />
                  </div>
                  <h3 className="text-sm font-semibold text-white">
                    {p.title}
                  </h3>
                </div>

                <p className="text-xs text-slate-400 leading-relaxed mb-4">
                  {p.desc}
                </p>

                <div className="space-y-2 pt-3 border-t border-white/5">
                  {p.practices.map((practice) => (
                    <div
                      key={practice}
                      className="flex items-start gap-2 text-[11px] text-slate-500"
                    >
                      <CheckCircle className="w-3 h-3 text-emerald-500 shrink-0 mt-0.5" />
                      {practice}
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Defense-in-Depth Layers */}
      <section className="px-6 pb-20">
        <div className="max-w-5xl mx-auto">
          <GlassCard padding="lg">
            <div className="flex items-center gap-3 mb-8">
              <Eye className="w-5 h-5 text-blue-400" />
              <h3 className="text-lg font-semibold text-white">
                Defense-in-Depth Architecture
              </h3>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-5">
              {LAYERS.map((layer, i) => (
                <div
                  key={layer.layer}
                  className="relative p-5 rounded-xl bg-white/3 border border-white/8"
                >
                  <div className="flex items-center gap-2 mb-4">
                    <span className="text-[10px] font-mono text-slate-600">
                      L{i + 1}
                    </span>
                    <layer.icon className="w-4 h-4 text-blue-400" />
                    <span className="text-xs font-semibold text-white">
                      {layer.layer}
                    </span>
                  </div>
                  <div className="space-y-2">
                    {layer.items.map((item) => (
                      <div
                        key={item}
                        className="flex items-start gap-1.5 text-[10px] text-slate-500"
                      >
                        <div className="w-1 h-1 rounded-full bg-emerald-500 shrink-0 mt-1.5" />
                        {item}
                      </div>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </GlassCard>
        </div>
      </section>

      {/* Compliance & Best Practices */}
      <section className="px-6 pb-20">
        <div className="max-w-5xl mx-auto">
          <div className="flex items-center gap-3 mb-10">
            <UserCheck className="w-6 h-6 text-purple-400" />
            <h2 className="text-2xl font-bold text-white">
              Best Practices
            </h2>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
            <GlassCard padding="md">
              <div className="flex items-center gap-2 mb-4">
                <AlertCircle className="w-5 h-5 text-orange-400" />
                <h3 className="text-sm font-semibold text-white">
                  Responsible AI Usage
                </h3>
              </div>
              <div className="space-y-3 text-xs text-slate-400 leading-relaxed">
                <p>
                  The platform employs a hybrid strategy: deterministic computations (KPIs, anomaly detection) are performed locally without LLM involvement, ensuring accuracy. LLM is used only for natural language generation, constrained by anti-hallucination system prompts.
                </p>
                <p>
                  All LLM responses include source citations, token counts, and cost estimates for full transparency. Conversation history enables contextual follow-ups while cost tracking helps manage API usage.
                </p>
              </div>
            </GlassCard>

            <GlassCard padding="md">
              <div className="flex items-center gap-2 mb-4">
                <Shield className="w-5 h-5 text-emerald-400" />
                <h3 className="text-sm font-semibold text-white">
                  Production Recommendations
                </h3>
              </div>
              <div className="space-y-2 text-xs text-slate-400">
                {[
                  "Deploy behind a reverse proxy (nginx/Traefik) with TLS",
                  "Enable rate limiting per IP/API key",
                  "Add OAuth2/JWT authentication for user access",
                  "Implement audit logging for all agent executions",
                  "Use secrets management (AWS Secrets Manager, Vault)",
                  "Set up log aggregation and anomaly alerting",
                  "Enable Content Security Policy headers",
                  "Regular dependency vulnerability scanning",
                ].map((rec) => (
                  <div key={rec} className="flex items-start gap-2">
                    <CheckCircle className="w-3 h-3 text-emerald-500 shrink-0 mt-0.5" />
                    <span>{rec}</span>
                  </div>
                ))}
              </div>
            </GlassCard>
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
