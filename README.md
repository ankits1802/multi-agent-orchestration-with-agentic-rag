# Multi-Agent Sales Intelligence Platform

> **AI-powered sales analytics platform** featuring a 9-agent architecture with conversational Q&A, natural-language analytics, anomaly detection, forecasting, segmentation, comparison analysis, and executive report generation.

Built for the **Blend360 AI Engineer Assessment**.

---

## Table of Contents

1. [Architecture Overview](#architecture-overview)
2. [Key Features](#key-features)
3. [Tech Stack](#tech-stack)
4. [Project Structure](#project-structure)
5. [Setup & Installation](#setup--installation)
6. [Running the Application](#running-the-application)
7. [API Reference](#api-reference)
8. [Multi-Agent System](#multi-agent-system)
9. [Hybrid Search & RAG Pipeline](#hybrid-search--rag-pipeline)
10. [Agentic RAG Pipeline](#agentic-rag-pipeline)
11. [LLM Integration](#llm-integration)
12. [Frontend Features](#frontend-features)
13. [Assumptions & Limitations](#assumptions--limitations)
14. [Future Enhancements](#future-enhancements)

---

## Architecture Overview

See [ARCHITECTURE.md](ARCHITECTURE.md) for comprehensive Mermaid.js diagrams.

```
┌────────────────────────────────────────────────────────────────┐
│                    Next.js Frontend (Port 3000)                │
│  ┌─────────┐ ┌──────────┐ ┌──────────┐ ┌───────────────────┐   │
│  │  Hero   │ │ Features │ │ Security │ │     Dashboard     │   │
│  │  Page   │ │   Page   │ │   Page   │ │ Chat|Analytics|   │   │
│  └─────────┘ └──────────┘ └──────────┘ │ Anomaly|Report    │   │
│                                        └───────────────────┘   │
│  TopBar: Model Switcher | Theme Toggle | Data Viewer           │
└────────────────────────┬───────────────────────────────────────┘
                         │ HTTP /api/*
┌────────────────────────▼───────────────────────────────────────┐
│                  FastAPI Backend (Port 8001)                   │
│                                                                │
│  ┌─────────────────────────────────────────────────────────┐   │
│  │              9-Agent Orchestration System               │   │
│  │  Coordinator → Retrieval → [Analytics | Anomaly |       │   │
│  │                             Forecasting | Segmentation |│   │
│  │                             Comparison] → Summary/Report│   │
│  └─────────────────────────────────────────────────────────┘   │
│                                                                │
│  ┌──────────────────┐  ┌───────────────┐  ┌───────────────┐    │
│  │ Hybrid Search    │  │ Agentic RAG   │  │ Query Cache   │    │
│  │ BM25+FAISS+RRF   │  │ 5-Stage       │  │ LRU + TTL     │    │
│  └──────────────────┘  └───────────────┘  └───────────────┘    │
│                                                                │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │  LLM Providers: OpenAI GPT-4o | Claude 4.5 | Gemini 3.0  │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────────────────────────────────────────┘
```

### Data Flow (Query-to-Response)

1. **User** sends a natural language query via the Chat UI
2. **Coordinator Agent** classifies intent (Q&A, analytics, anomaly, forecast, segmentation, comparison, report) and extracts parameters
3. **Retrieval Agent** fetches relevant data via DataFrame filtering + Hybrid Search (BM25 + FAISS)
4. **Specialist Agents** run in parallel based on intent:
   - **Analytics Agent** — KPIs, aggregations, growth
   - **Anomaly Agent** — Z-score and %change detection
   - **Forecasting Agent** — Trend extrapolation and seasonality
   - **Segmentation Agent** — Customer/product/regional profiling
   - **Comparison Agent** — Period and entity comparisons
5. **Summary/Report Agent** generates natural language response via LLM with assembled context
6. **Response** with Markdown-rich answer, sources, metadata, and cost estimate is returned

---

## Key Features

### Core Capabilities
| Feature | Description |
|---------|-------------|
| **Conversational Sales Chatbot** | Multi-turn Q&A with context memory, follow-up questions |
| **Natural Language Analytics** | Converts text → aggregations, filters, comparisons |
| **Anomaly Detection** | Z-score + percentage-change threshold detection |
| **Executive Reports** | AI-generated daily/weekly/monthly reports with KPIs |
| **Revenue Forecasting** | Linear trend + seasonal decomposition + confidence intervals |
| **Segmentation Analysis** | Customer profiling, product ABC/Pareto, regional clustering |
| **Comparison Engine** | Period vs period, product vs product, entity ranking |

### Senior-Level Add-Ons
| Feature | Description |
|---------|-------------|
| **DAG-Based Orchestrator** | Directed acyclic graph agent orchestration with parallel execution |
| **Agentic RAG (5-Stage)** | Query analysis → multi-strategy retrieval → context assembly → generation → verification |
| **Hybrid Search** | BM25 (sparse) + FAISS (dense) with Reciprocal Rank Fusion |
| **Multi-LLM Support** | OpenAI GPT-4o, Anthropic Claude 4.5 Sonnet, Google Gemini 3 Pro — switchable from UI |
| **Query Caching** | LRU cache with TTL, hit-rate tracking, cost savings |
| **Streaming Responses** | Server-Sent Events (SSE) for real-time token streaming |
| **Hallucination Guardrails** | System prompts constraining LLM to provided data only |
| **Cost Estimation** | Per-query token and USD cost tracking |
| **Data Upload** | CSV upload with auto schema detection and re-indexing |

### UI Features
| Feature | Description |
|---------|-------------|
| **Light/Dark Mode** | Theme toggle with localStorage persistence |
| **Model Switching** | Switch between OpenAI / Claude / Gemini from the top bar |
| **CSV Data Viewer** | Paginated data table modal with export |
| **Markdown Rendering** | Rich text with tables, lists, code blocks via react-markdown |
| **Glassmorphic Design** | Backdrop-blur cards, gradient accents, animated backgrounds |
| **Backlit Gradient Cards** | Hover glow cards on Hero page linking to dashboard tabs |
| **Multi-Page Navigation** | Hero → Features → Security → Dashboard with smooth routing |

---

## Tech Stack

| Layer | Technologies |
|-------|-------------|
| **Frontend** | Next.js 14, TypeScript, Tailwind CSS, Recharts, Lucide React, react-markdown, remark-gfm |
| **Backend** | Python 3.11+, FastAPI, Pandas, NumPy, SciPy |
| **Search** | FAISS (vector), rank-bm25 (sparse), sentence-transformers (embeddings) |
| **LLM** | OpenAI, Anthropic, Google Generative AI SDKs |
| **Design** | Glassmorphic dark/light theme with backdrop-blur cards, gradient accents |

---

## Project Structure

```
Blend360-assessment/
├── ARCHITECTURE.md                  # Mermaid.js architecture diagrams
├── README.md                        # This file
├── .env.example                     # Environment variable template
├── start.ps1                        # PowerShell startup script
├── backend/
│   ├── main.py                      # FastAPI server (all endpoints)
│   ├── config.py                    # Centralized configuration
│   ├── requirements.txt             # Python dependencies
│   ├── agents/
│   │   ├── __init__.py              # Agent exports (9 agents)
│   │   ├── coordinator.py           # Intent classification & routing
│   │   ├── retrieval.py             # Data retrieval agent
│   │   ├── analytics.py             # Analytics & KPI agent
│   │   ├── anomaly.py               # Anomaly detection agent
│   │   ├── summary.py               # NL summary generation agent
│   │   ├── report.py                # Executive report agent
│   │   ├── forecasting.py           # Revenue forecasting agent
│   │   ├── segmentation.py          # Customer/product segmentation
│   │   ├── comparison.py            # Period & entity comparison agent
│   │   └── orchestrator.py          # DAG-based multi-agent orchestrator
│   ├── ingestion/
│   │   └── pipeline.py              # CSV ingestion, validation, enrichment
│   ├── search/
│   │   ├── hybrid.py                # BM25 + FAISS hybrid search
│   │   ├── rag.py                   # Standard RAG pipeline
│   │   └── agentic_rag.py           # 5-stage Agentic RAG pipeline
│   ├── llm/
│   │   └── provider.py              # Multi-provider LLM abstraction
│   ├── cache/
│   │   └── query_cache.py           # LRU cache with TTL
│   ├── utils/
│   │   └── helpers.py               # Formatting, tokenization, etc.
│   └── data/
│       ├── generate_sample_data.py  # Synthetic data generator
│       └── sample_sales.csv         # Generated sample data
├── frontend/
│   ├── package.json
│   ├── next.config.js               # API proxy to backend
│   ├── tailwind.config.ts
│   ├── public/
│   │   └── favicon.svg              # Sales chart favicon
│   └── src/
│       ├── app/
│       │   ├── layout.tsx           # Root layout with metadata
│       │   ├── page.tsx             # Main app with page routing
│       │   └── globals.css          # Dark + light theme CSS
│       ├── components/
│       │   ├── TopBar.tsx           # Nav + model switch + theme toggle
│       │   ├── Navigation.tsx       # Tab navigation
│       │   ├── ChatTab.tsx          # Chat assistant UI
│       │   ├── AnalyticsTab.tsx     # Analytics dashboard with charts
│       │   ├── AnomalyTab.tsx       # Anomaly alerts UI
│       │   ├── ReportTab.tsx        # Executive report UI
│       │   ├── HeroPage.tsx         # Landing page with gradient cards
│       │   ├── FeaturesPage.tsx     # Features showcase
│       │   ├── SecurityPage.tsx     # Security & architecture page
│       │   ├── ThemeProvider.tsx     # Light/dark mode context
│       │   ├── MarkdownRenderer.tsx # Rich markdown rendering
│       │   ├── DataPreviewModal.tsx # CSV data viewer modal
│       │   ├── GlassCard.tsx        # Reusable glass card
│       │   └── KPICard.tsx          # KPI card component
│       ├── hooks/
│       │   └── useApi.ts           # API communication hooks
│       └── types/
│           └── index.ts            # TypeScript type definitions
```

---

## Setup & Installation

### Prerequisites

- **Python 3.11+** (with pip)
- **Node.js 18+** (with npm)
- At least **one LLM API key** (OpenAI, Anthropic, or Google)

### 1. Clone the repository

```bash
git clone <repository-url>
cd Blend360-assessment
```

### 2. Configure environment variables

```bash
cp .env.example .env
# Edit .env and add your API key(s)
```

At minimum, set ONE of:
```
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=AI...
```

### 3. Backend setup

```bash
cd backend

# Create virtual environment (recommended)
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
# source venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Generate sample data
python data/generate_sample_data.py
```

### 4. Frontend setup

```bash
cd frontend
npm install
```

---

## Running the Application

### Start the backend (Terminal 1)

```bash
cd backend
python main.py
# Server starts at http://localhost:8000
```

### Start the frontend (Terminal 2)

```bash
cd frontend
npm run dev
# App available at http://localhost:3000
```

### Access the application

Open **http://localhost:3000** in your browser.

---

## API Reference

### Core Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/health` | Health check & status |
| `POST` | `/api/chat` | Multi-agent chat Q&A |
| `POST` | `/api/chat/stream` | Streaming chat (SSE) |
| `POST` | `/api/upload` | Upload CSV data |
| `GET` | `/api/kpis` | Key performance indicators |
| `GET` | `/api/analytics` | Full analytics dashboard data |
| `POST` | `/api/anomalies` | Run anomaly detection |
| `POST` | `/api/report` | Generate AI executive report |
| `GET` | `/api/report/quick` | Quick report (no LLM) |
| `GET` | `/api/data/preview` | Preview loaded data |

### Forecasting Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/forecast` | Revenue forecast with confidence intervals |
| `GET` | `/api/forecast/seasonality` | Monthly seasonality analysis |

### Segmentation Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/segmentation/customers` | Customer segment profiling |
| `GET` | `/api/segmentation/products` | Product ABC/Pareto analysis |
| `GET` | `/api/segmentation/regions` | Regional performance clustering |
| `GET` | `/api/segmentation/channels` | Channel effectiveness ranking |

### Comparison Endpoints
| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/comparison/periods` | Period-over-period comparison |
| `POST` | `/api/comparison/entities` | Entity head-to-head comparison |
| `GET` | `/api/comparison/rank` | Entity ranking by metric |

### Configuration & Diagnostics
| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/api/config` | System configuration |
| `POST` | `/api/config/llm` | Switch LLM provider |
| `GET` | `/api/cache/stats` | Cache statistics |
| `GET` | `/api/sample-questions` | Sample questions |
| `GET` | `/api/orchestrator/graph` | Agent DAG graph for intent |
| `GET` | `/api/orchestrator/agents` | All agent information |
| `GET` | `/api/platform/stats` | Comprehensive platform statistics |

---

## Multi-Agent System

### Agent Responsibilities (9 Agents)

| Agent | Role | Method |
|-------|------|--------|
| **Coordinator** | Intent classification, parameter extraction, task routing | LLM + rule-based fallback |
| **Retrieval** | DataFrame filtering, hybrid search, data access | Pandas + BM25 + FAISS |
| **Analytics** | Aggregations, KPIs, growth calculations | Pandas/NumPy |
| **Anomaly** | Z-score detection, % change thresholds, pattern analysis | SciPy + statistical methods |
| **Summary** | Natural language answers, multi-turn conversation | LLM with RAG context |
| **Report** | Structured executive reports with KPIs and recommendations | LLM + analytics data |
| **Forecasting** | Linear trend projection, seasonal decomposition, confidence intervals | NumPy regression |
| **Segmentation** | Customer profiling, product ABC/Pareto, regional clustering, channel ranking | Pandas + statistical profiling |
| **Comparison** | Period-vs-period, entity-vs-entity, multi-metric ranking | Pandas aggregation + comparison |

### Intent → Agent Routing

| Intent | Agents Activated |
|--------|-----------------|
| `chat_qa` | Retrieval → Summary |
| `analytics` | Retrieval → Analytics → Summary |
| `anomaly` | Retrieval → Analytics → Anomaly → Summary |
| `forecast` | Retrieval → Analytics → Forecasting → Summary |
| `segmentation` | Retrieval → Segmentation → Summary |
| `comparison` | Retrieval → Analytics → Comparison → Summary |
| `report` | Retrieval → Analytics → Anomaly → Report |

### Agent Interaction Example

Query: *"Forecast revenue for the next 3 months and compare it with last quarter"*

```
Coordinator → detects: forecast + comparison query
  ↓
Retrieval → pulls all revenue data with time series
  ↓
Analytics → computes historical MoM growth rates
  ↓
Forecasting → linear trend + seasonal adjustment → 3-month projection
  ↓
Comparison → compares projected values with last quarter actuals
  ↓
Summary → generates explanation with data evidence and confidence intervals
```

---

## Hybrid Search & RAG Pipeline

### Hybrid Search Architecture

```
Query → ┬─ BM25 (keyword matching) ──────────────┐
        │                                          ├─ Reciprocal Rank Fusion → Top-K
        └─ FAISS (semantic embeddings) ───────────┘
```

- **BM25**: Okapi BM25 scoring over tokenized text chunks
- **FAISS**: Inner-product search over `all-MiniLM-L6-v2` embeddings (384-dim)
- **RRF**: `score(d) = w₁/(k + rank_bm25) + w₂/(k + rank_faiss)` with k=60

### RAG Pipeline

1. Ingestion: CSV → validate → enrich → chunk → embed → index
2. Query: User text → hybrid search → top-K chunks
3. Prompt: System prompt (with guardrails) + context + query
4. Generate: LLM produces grounded answer
5. Return: Response + sources + metadata + cost estimate

---

## Agentic RAG Pipeline

The platform features a 5-stage Agentic RAG pipeline that goes beyond basic RAG:

| Stage | Purpose |
|-------|---------|
| **1. Query Analysis** | Decomposes complex queries into sub-queries, identifies required data dimensions |
| **2. Multi-Strategy Retrieval** | Runs BM25 + FAISS in parallel with RRF fusion |
| **3. Context Assembly** | Ranks and assembles retrieved chunks with analytics context |
| **4. LLM Generation** | Generates response with system prompt constraints |
| **5. Verification** | Validates response against source data for grounding |

### Error Handling Chain
The chat endpoint uses a triple-fallback strategy:
1. **Agentic RAG** → Primary, full pipeline
2. **Summary Agent** → Fallback with data context
3. **Raw Context Dump** → Last resort, returns assembled data directly
4. **Graceful Error** → Never returns HTTP 500, always a valid response

---

## Frontend Features

### Theme System
- **Dark mode**: Glassmorphic design with backdrop-blur, gradient orbs, and transparent cards
- **Light mode**: Clean white/slate design with subtle shadows and blue accents
- Toggled via sun/moon button in TopBar; persisted to localStorage

### Model Switching
- Dropdown in TopBar shows all available LLM providers
- Active provider highlighted with colored badge
- Model name shown alongside each provider
- Calls `POST /api/config/llm` to switch backend provider

### CSV Data Viewer
- Opens as a modal overlay with paginated table
- Shows column data types and total row/column counts
- Supports CSV export of the displayed data
- Triggered from TopBar "Data" button

### Markdown Rendering
- Chat assistant and report responses rendered as rich Markdown
- Supports: tables, bullet lists, numbered lists, code blocks, bold, headings
- Powered by `react-markdown` + `remark-gfm`

### Hero Page Cards
- Capability cards with backlit gradient glow on hover
- Each card navigates directly to the corresponding dashboard tab
- Radial gradient + linear gradient layers for depth effect

---

## LLM Integration

The platform supports **three LLM providers** with a unified interface:

| Provider | Model | Use Case |
|----------|-------|----------|
| **OpenAI** | GPT-4o | Best overall quality |
| **Anthropic** | Claude 4.5 Sonnet | Strong analytical reasoning |
| **Google** | Gemini 3 Pro | Cost-effective alternative |

### Strategy

- **LLM used for**: Intent classification, NL→structured query, summarization, explanations
- **Python logic used for**: Aggregations, KPIs, anomaly detection (deterministic)
- This hybrid approach minimizes LLM costs while maximizing accuracy

---

## Data Storage Design (100GB Scale)

For production at 100GB scale (covered in architecture slides):

| Component | Technology | Purpose |
|-----------|-----------|---------|
| **Data Lake** | S3 / Azure Blob | Raw CSV/Parquet storage |
| **Columnar Format** | Apache Parquet | Efficient column-based queries |
| **Query Engine** | DuckDB / BigQuery | SQL-like aggregation at scale |
| **Vector Index** | FAISS / Pinecone | Semantic search over metadata |
| **Cache Layer** | Redis | Query result caching |

---

## Assumptions & Limitations

### Assumptions
- Sales data follows a standard tabular format with date, product, region, revenue columns
- At least one LLM API key is available for full functionality
- Sample data covers 12 months (2025) with ~5,000 rows for demo
- Demo runs single-node; production would require distributed architecture

### Limitations
- In-memory data storage (not suitable for 100GB in current form)
- Embedding model downloaded on first run (~80MB)
- Anomaly detection uses basic statistical methods (Z-score, % change)
- No authentication or authorization implemented
- Conversation history is ephemeral (in-memory)

---

## Future Enhancements

- **Persistent storage**: PostgreSQL + Redis for production deployment
- **Advanced anomaly detection**: Prophet, isolation forests, LSTM-based
- **User authentication**: OAuth2 / JWT-based auth
- **Multi-tenant support**: Organization-level data isolation
- **Evaluation framework**: Ground truth dataset for response quality testing
- **CI/CD pipeline**: Automated testing and deployment
- **Real-time data streaming**: Kafka/Pub-Sub for live sales feeds
- **PDF export**: Formatted PDF reports with charts
- **Voice input**: Speech-to-text for conversational queries
- **Custom KPI builder**: User-defined metrics and dashboards

---

## License

This project is submitted as part of the Blend360 AI Engineer assessment.
