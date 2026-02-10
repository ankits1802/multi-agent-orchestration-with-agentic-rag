/**
 * API hooks for the Sales Intelligence Platform.
 * Centralized API communication layer with error handling and loading states.
 */

import { useState, useCallback, useRef } from "react";
import type {
  AnalyticsResponse,
  AnomalyResponse,
  ChatRequest,
  ChatResponse,
  KPIs,
  PlatformConfig,
  ReportResponse,
  DataPreview,
} from "@/types";

const API_BASE = "/api";

// ---------------------------------------------------------------------------
// Generic fetch helper
// ---------------------------------------------------------------------------

async function apiFetch<T>(
  path: string,
  options?: RequestInit
): Promise<T> {
  const url = `${API_BASE}${path}`;
  const res = await fetch(url, {
    headers: { "Content-Type": "application/json", ...options?.headers },
    ...options,
  });

  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `API error ${res.status}`);
  }

  return res.json();
}

// ---------------------------------------------------------------------------
// Hooks
// ---------------------------------------------------------------------------

/** Generic async data fetcher hook */
function useAsyncAction<TArgs extends unknown[], TResult>() {
  const [data, setData] = useState<TResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const execute = useCallback(
    async (fn: (...args: TArgs) => Promise<TResult>, ...args: TArgs) => {
      setLoading(true);
      setError(null);
      try {
        const result = await fn(...args);
        setData(result);
        return result;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Unknown error";
        setError(message);
        throw err;
      } finally {
        setLoading(false);
      }
    },
    []
  );

  return { data, loading, error, execute, setData, setError };
}

// ---------------------------------------------------------------------------
// Chat API
// ---------------------------------------------------------------------------

export function useChat() {
  const [messages, setMessages] = useState<
    Array<{
      id: string;
      role: "user" | "assistant";
      content: string;
      timestamp: Date;
      intent?: ChatResponse["intent"];
      agents_used?: string[];
      metadata?: ChatResponse["metadata"];
      cached?: boolean;
    }>
  >([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const conversationId = useRef(crypto.randomUUID());

  const sendMessage = useCallback(
    async (query: string, provider?: string) => {
      const userMsg = {
        id: crypto.randomUUID(),
        role: "user" as const,
        content: query,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, userMsg]);
      setLoading(true);
      setError(null);

      try {
        const body: ChatRequest = {
          query,
          provider,
          conversation_id: conversationId.current,
          use_rag: true,
        };

        const res = await apiFetch<ChatResponse>("/chat", {
          method: "POST",
          body: JSON.stringify(body),
        });

        const assistantMsg = {
          id: crypto.randomUUID(),
          role: "assistant" as const,
          content: res.response,
          timestamp: new Date(),
          intent: res.intent,
          agents_used: res.agents_used,
          metadata: res.metadata,
          cached: res.cached,
        };
        setMessages((prev) => [...prev, assistantMsg]);
        return res;
      } catch (err) {
        const message = err instanceof Error ? err.message : "Failed to send message";
        setError(message);
        const errorMsg = {
          id: crypto.randomUUID(),
          role: "assistant" as const,
          content: `Error: ${message}`,
          timestamp: new Date(),
        };
        setMessages((prev) => [...prev, errorMsg]);
      } finally {
        setLoading(false);
      }
    },
    []
  );

  const clearChat = useCallback(() => {
    setMessages([]);
    conversationId.current = crypto.randomUUID();
  }, []);

  return { messages, loading, error, sendMessage, clearChat };
}

// ---------------------------------------------------------------------------
// KPIs
// ---------------------------------------------------------------------------

export function useKPIs() {
  const { data, loading, error, execute } = useAsyncAction<[], KPIs>();

  const fetchKPIs = useCallback(() => {
    return execute(async () => apiFetch<KPIs>("/kpis"));
  }, [execute]);

  return { kpis: data, loading, error, fetchKPIs };
}

// ---------------------------------------------------------------------------
// Analytics
// ---------------------------------------------------------------------------

export function useAnalytics() {
  const { data, loading, error, execute } =
    useAsyncAction<[], AnalyticsResponse>();

  const fetchAnalytics = useCallback(
    (metric?: string, dimension?: string) => {
      const params = new URLSearchParams();
      if (metric) params.set("metric", metric);
      if (dimension) params.set("dimension", dimension);
      const qs = params.toString();
      return execute(async () =>
        apiFetch<AnalyticsResponse>(`/analytics${qs ? `?${qs}` : ""}`)
      );
    },
    [execute]
  );

  return { analytics: data, loading, error, fetchAnalytics };
}

// ---------------------------------------------------------------------------
// Anomalies
// ---------------------------------------------------------------------------

export function useAnomalies() {
  const { data, loading, error, execute } =
    useAsyncAction<[], AnomalyResponse>();

  const detectAnomalies = useCallback(
    (zscoreThreshold = 2.0, pctThreshold = 25.0) => {
      return execute(async () =>
        apiFetch<AnomalyResponse>("/anomalies", {
          method: "POST",
          body: JSON.stringify({
            zscore_threshold: zscoreThreshold,
            pct_change_threshold: pctThreshold,
          }),
        })
      );
    },
    [execute]
  );

  return { anomalyData: data, loading, error, detectAnomalies };
}

// ---------------------------------------------------------------------------
// Report
// ---------------------------------------------------------------------------

export function useReport() {
  const { data, loading, error, execute } =
    useAsyncAction<[], ReportResponse>();

  const generateReport = useCallback(
    (period = "monthly", provider?: string) => {
      return execute(async () =>
        apiFetch<ReportResponse>("/report", {
          method: "POST",
          body: JSON.stringify({ period, provider }),
        })
      );
    },
    [execute]
  );

  const quickReport = useCallback(() => {
    return execute(async () => apiFetch<ReportResponse>("/report/quick"));
  }, [execute]);

  return { report: data, loading, error, generateReport, quickReport };
}

// ---------------------------------------------------------------------------
// Config
// ---------------------------------------------------------------------------

export function useConfig() {
  const { data, loading, error, execute } =
    useAsyncAction<[], PlatformConfig>();

  const fetchConfig = useCallback(() => {
    return execute(async () => apiFetch<PlatformConfig>("/config"));
  }, [execute]);

  const setProvider = useCallback(
    async (provider: string) => {
      await apiFetch("/config/llm", {
        method: "POST",
        body: JSON.stringify({ provider }),
      });
      return fetchConfig();
    },
    [fetchConfig]
  );

  return { config: data, loading, error, fetchConfig, setProvider };
}

// ---------------------------------------------------------------------------
// Upload
// ---------------------------------------------------------------------------

export function useUpload() {
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<{
    rows: number;
    columns: string[];
  } | null>(null);

  const upload = useCallback(async (file: File) => {
    setLoading(true);
    setError(null);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const res = await fetch(`${API_BASE}/upload`, {
        method: "POST",
        body: formData,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || "Upload failed");
      }
      const data = await res.json();
      setResult({ rows: data.rows, columns: data.columns });
      return data;
    } catch (err) {
      const message = err instanceof Error ? err.message : "Upload failed";
      setError(message);
    } finally {
      setLoading(false);
    }
  }, []);

  return { upload, loading, error, result };
}

// ---------------------------------------------------------------------------
// Sample Questions
// ---------------------------------------------------------------------------

export function useSampleQuestions() {
  const [questions, setQuestions] = useState<string[]>([]);

  const fetchQuestions = useCallback(async () => {
    try {
      const data = await apiFetch<{ questions: string[] }>("/sample-questions");
      setQuestions(data.questions);
    } catch {
      setQuestions([
        "What were total sales last month?",
        "Which product had the highest revenue?",
        "Compare Q1 vs Q2 performance.",
        "Show revenue by region for electronics.",
      ]);
    }
  }, []);

  return { questions, fetchQuestions };
}
