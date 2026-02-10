/**
 * TypeScript type definitions for the Sales Intelligence Platform.
 */

// ---------------------------------------------------------------------------
// API Response types
// ---------------------------------------------------------------------------

export interface KPIs {
  total_revenue: number;
  total_profit: number;
  total_orders: number;
  total_units: number;
  avg_order_value: number;
  top_product: string;
  top_region: string;
  top_category: string;
  growth_rate: number;
  profit_margin: number;
}

export interface ChartDataPoint {
  name?: string;
  period?: string;
  total: number;
  average?: number;
  count?: number;
  percentage?: number;
  growth?: number;
  orders?: number;
  units?: number;
}

export interface ChartsData {
  revenue_by_month: ChartDataPoint[];
  revenue_by_category: ChartDataPoint[];
  revenue_by_region: ChartDataPoint[];
  revenue_by_channel: ChartDataPoint[];
  top_products: ChartDataPoint[];
  bottom_products: ChartDataPoint[];
  mom_growth: ChartDataPoint[];
  qoq_growth: ChartDataPoint[];
  profit_by_category: ChartDataPoint[];
}

export interface AnalyticsResponse {
  kpis: KPIs;
  charts: ChartsData;
  custom_breakdown?: ChartDataPoint[];
}

// ---------------------------------------------------------------------------
// Chat types
// ---------------------------------------------------------------------------

export interface ChatMessage {
  id: string;
  role: "user" | "assistant" | "system";
  content: string;
  timestamp: Date;
  intent?: IntentResult;
  agents_used?: string[];
  sources?: SearchSource[];
  metadata?: ChatMetadata;
  cached?: boolean;
}

export interface IntentResult {
  intent: string;
  sub_intents?: string[];
  parameters?: {
    metric?: string;
    dimensions?: string[];
    filters?: Record<string, string | null>;
    time_period?: {
      type?: string;
      value?: string;
      comparison?: string;
    };
    aggregation?: string;
    sort?: string;
    limit?: number | null;
  };
  confidence?: number;
  reasoning?: string;
}

export interface SearchSource {
  chunk: string;
  score: number;
}

export interface ChatMetadata {
  provider?: string;
  input_tokens?: number;
  output_tokens?: number;
  estimated_cost_usd?: number;
  chunks_retrieved?: number;
  conversation_turns?: number;
}

export interface ChatRequest {
  query: string;
  provider?: string;
  conversation_id?: string;
  use_rag?: boolean;
}

export interface ChatResponse {
  response: string;
  intent: IntentResult;
  agents_used: string[];
  sources: SearchSource[];
  metadata: ChatMetadata;
  cached: boolean;
}

// ---------------------------------------------------------------------------
// Anomaly types
// ---------------------------------------------------------------------------

export interface Anomaly {
  type: string;
  severity: "critical" | "high" | "medium" | "low";
  metric: string;
  dimension: string;
  period: string;
  value: number;
  previous_value?: number;
  expected_value?: number;
  z_score?: number;
  change_pct?: number;
  explanation: string;
}

export interface AnomalyResponse {
  anomalies: Anomaly[];
  total: number;
  by_severity: Record<string, number>;
}

// ---------------------------------------------------------------------------
// Report types
// ---------------------------------------------------------------------------

export interface ReportResponse {
  report: string;
  period: string;
  target_period?: string;
  kpis: KPIs;
  highlights: string[];
  concerns: string[];
  anomaly_count: number;
  metadata: {
    provider?: string;
    generated_at: string;
    input_tokens?: number;
    output_tokens?: number;
    estimated_cost_usd?: number;
    type?: string;
  };
}

// ---------------------------------------------------------------------------
// Config types
// ---------------------------------------------------------------------------

export interface PlatformConfig {
  available_providers: string[];
  active_provider: string | null;
  data_loaded: boolean;
  index_built: boolean;
  index_chunks: number;
  cache_stats: CacheStats;
  models: Record<string, string>;
}

export interface CacheStats {
  hits: number;
  misses: number;
  evictions: number;
  hit_rate: number;
  total_cost_saved: number;
  total_entries: number;
}

// ---------------------------------------------------------------------------
// Data preview
// ---------------------------------------------------------------------------

export interface DataPreview {
  columns: string[];
  dtypes: Record<string, string>;
  shape: [number, number];
  head: Record<string, unknown>[];
  schema: Record<string, unknown>;
}

// ---------------------------------------------------------------------------
// UI State
// ---------------------------------------------------------------------------

export type TabId = "chat" | "analytics" | "anomalies" | "report";
export type PageId = "hero" | "features" | "security" | "dashboard";

export interface TabConfig {
  id: TabId;
  label: string;
  icon: string;
}
