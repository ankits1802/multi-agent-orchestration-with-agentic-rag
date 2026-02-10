# Architecture Diagram — Multi-Agent Sales Intelligence Platform

This document provides a comprehensive visual overview of the system architecture using Mermaid.js.

## 1. High-Level System Architecture

```mermaid
graph TB
    subgraph Frontend["🖥️ Next.js Frontend (Port 3000)"]
        UI[Page Router]
        Hero[Hero Page]
        Features[Features Page]
        Security[Security Page]
        Dashboard[Dashboard]
        
        UI --> Hero
        UI --> Features
        UI --> Security
        UI --> Dashboard
        
        subgraph DashTabs["Dashboard Tabs"]
            ChatTab[Chat Assistant]
            AnalyticsTab[Analytics Dashboard]
            AnomalyTab[Anomaly Alerts]
            ReportTab[Executive Report]
        end
        Dashboard --> DashTabs
        
        subgraph UIComponents["Shared Components"]
            TopBar[TopBar - Nav + Model Switch + Theme]
            Navigation[Tab Navigation]
            ThemeProvider[Theme Provider - Light/Dark]
            MarkdownRenderer[Markdown Renderer]
            DataPreviewModal[CSV Data Viewer]
            GlassCard[Glass Card UI]
        end
    end

    subgraph Backend["⚙️ FastAPI Backend (Port 8001)"]
        API[API Router]
        
        subgraph Agents["🤖 Multi-Agent System (9 Agents)"]
            Coordinator[Coordinator Agent]
            Retrieval[Retrieval Agent]
            Analytics[Analytics Agent]
            Anomaly[Anomaly Agent]
            Summary[Summary Agent]
            Report[Report Agent]
            Forecasting[Forecasting Agent]
            Segmentation[Segmentation Agent]
            Comparison[Comparison Agent]
        end
        
        subgraph Search["🔍 Search & RAG"]
            HybridSearch[Hybrid Search Engine]
            BM25[BM25 Sparse Search]
            FAISS[FAISS Dense Search]
            RRF[Reciprocal Rank Fusion]
            RAG[RAG Pipeline]
            AgenticRAG[Agentic RAG - 5 Stage]
        end
        
        subgraph Infra["🏗️ Infrastructure"]
            Ingestion[Ingestion Pipeline]
            Cache[Query Cache - LRU]
            Orchestrator[DAG Orchestrator]
        end
        
        subgraph LLM["🧠 LLM Providers"]
            OpenAI[OpenAI - GPT-4o]
            Anthropic[Anthropic - Claude 4.5]
            Gemini[Google Gemini 3 Pro]
        end
    end

    Frontend -->|HTTP /api/*| Backend
    API --> Agents
    API --> Search
    API --> Infra
    Agents --> LLM
    Search --> LLM
```

## 2. Chat Query Pipeline (End-to-End Flow)

```mermaid
sequenceDiagram
    participant U as User
    participant FE as Frontend
    participant API as FastAPI
    participant Cache as Query Cache
    participant Coord as Coordinator
    participant Ret as Retrieval Agent
    participant Ana as Analytics Agent
    participant Anom as Anomaly Agent
    participant FC as Forecasting Agent
    participant Seg as Segmentation Agent
    participant Cmp as Comparison Agent
    participant ARAG as Agentic RAG
    participant Sum as Summary Agent
    participant LLM as LLM Provider

    U->>FE: Type question
    FE->>API: POST /api/chat {query, provider}
    
    API->>Cache: Check cache (hash_query)
    alt Cache Hit
        Cache-->>API: Cached response
        API-->>FE: ChatResponse {cached: true}
    else Cache Miss
        API->>Coord: classify_intent(query)
        Coord->>LLM: Intent classification prompt
        LLM-->>Coord: JSON {intent, parameters, confidence}
        Coord-->>API: Intent + agents_needed
        
        API->>Ret: retrieve(params, query)
        Ret-->>API: filtered_data + search_results
        
        par Parallel Agent Execution
            opt intent=analytics
                API->>Ana: revenue_by_dimension(), compute_growth()
                Ana-->>API: Analytics context
            end
            opt intent=anomaly
                API->>Anom: detect_all()
                Anom-->>API: Anomaly context
            end
            opt intent=forecast
                API->>FC: forecast_revenue()
                FC-->>API: Forecast context
            end
            opt intent=segmentation
                API->>Seg: customer_segment_profile(), product_abc()
                Seg-->>API: Segmentation context
            end
            opt intent=comparison
                API->>Cmp: compare_periods()
                Cmp-->>API: Comparison context
            end
        end
        
        API->>ARAG: query(data_context, query)
        ARAG->>LLM: Generate response
        LLM-->>ARAG: Response text
        ARAG-->>API: {response, sources, metadata}
        
        API->>Cache: Store result
        API-->>FE: ChatResponse
    end
    FE-->>U: Display markdown response
```

## 3. Multi-Agent Orchestration (DAG)

```mermaid
graph LR
    subgraph DAG["DAG-Based Orchestrator"]
        direction LR
        
        Start((Start)) --> Coord[Coordinator]
        Coord -->|Intent: chat_qa| R1[Retrieval]
        Coord -->|Intent: analytics| R2[Retrieval]
        Coord -->|Intent: anomaly| R3[Retrieval]
        Coord -->|Intent: forecast| R4[Retrieval]
        Coord -->|Intent: segmentation| R5[Retrieval]
        Coord -->|Intent: comparison| R6[Retrieval]
        Coord -->|Intent: report| R7[Retrieval]
        
        R1 --> Sum1[Summary]
        
        R2 --> Ana1[Analytics]
        Ana1 --> Sum2[Summary]
        
        R3 --> Ana2[Analytics]
        Ana2 --> Anom1[Anomaly]
        R3 --> Anom1
        Anom1 --> Sum3[Summary]
        
        R4 --> Ana3[Analytics]
        Ana3 --> FC1[Forecasting]
        FC1 --> Sum4[Summary]
        
        R5 --> Seg1[Segmentation]
        Seg1 --> Sum5[Summary]
        
        R6 --> Ana4[Analytics]
        Ana4 --> Cmp1[Comparison]
        Cmp1 --> Sum6[Summary]
        
        R7 --> Ana5[Analytics]
        R7 --> Anom2[Anomaly]
        Ana5 --> Rep1[Report]
        Anom2 --> Rep1
    end
    
    style Coord fill:#3b82f6,color:#fff
    style Ana1 fill:#8b5cf6,color:#fff
    style Ana2 fill:#8b5cf6,color:#fff
    style Ana3 fill:#8b5cf6,color:#fff
    style Ana4 fill:#8b5cf6,color:#fff
    style Ana5 fill:#8b5cf6,color:#fff
    style Anom1 fill:#f59e0b,color:#fff
    style Anom2 fill:#f59e0b,color:#fff
    style FC1 fill:#06b6d4,color:#fff
    style Seg1 fill:#ec4899,color:#fff
    style Cmp1 fill:#10b981,color:#fff
```

## 4. Agentic RAG Pipeline (5-Stage)

```mermaid
graph TD
    Q[User Query] --> S1[Stage 1: Query Analysis]
    S1 -->|Decomposed queries| S2[Stage 2: Multi-Strategy Retrieval]
    
    subgraph S2Detail["Multi-Strategy Retrieval"]
        BM25[BM25 Sparse Search]
        FAISS[FAISS Dense Search]
        RRF[Reciprocal Rank Fusion]
        BM25 --> RRF
        FAISS --> RRF
    end
    
    S2 -->|Top-K chunks| S3[Stage 3: Context Assembly]
    S3 -->|Ranked context| S4[Stage 4: LLM Generation]
    S4 -->|Draft response| S5[Stage 5: Verification & Grounding]
    S5 --> R[Final Response + Sources]
    
    style S1 fill:#3b82f6,color:#fff
    style S2 fill:#8b5cf6,color:#fff
    style S3 fill:#06b6d4,color:#fff
    style S4 fill:#10b981,color:#fff
    style S5 fill:#f59e0b,color:#fff
```

## 5. Data Flow Architecture

```mermaid
graph TD
    subgraph Input["📥 Data Input"]
        CSV[CSV Upload / Default File]
    end
    
    subgraph Ingestion["🔄 Ingestion Pipeline"]
        Parse[Parse & Validate]
        Enrich[Feature Engineering]
        Chunk[Text Chunking]
        Embed[Sentence Embedding]
    end
    
    subgraph Storage["💾 In-Memory Storage"]
        DF[Pandas DataFrame]
        BM25Idx[BM25 Index]
        FAISSIdx[FAISS Vector Index]
        ChunkStore[Chunk Store]
    end
    
    subgraph Queries["📊 Query Processing"]
        KPI[KPI Computation]
        Charts[Chart Data Generation]
        AnomalyDet[Anomaly Detection]
        Forecast[Forecasting]
        Segments[Segmentation]
        Compare[Comparison]
    end
    
    CSV --> Parse
    Parse --> Enrich
    Enrich --> DF
    Enrich --> Chunk
    Chunk --> ChunkStore
    Chunk --> Embed
    Embed --> FAISSIdx
    Chunk --> BM25Idx
    
    DF --> KPI
    DF --> Charts
    DF --> AnomalyDet
    DF --> Forecast
    DF --> Segments
    DF --> Compare
```

## 6. Frontend Component Tree

```mermaid
graph TD
    Root[RootLayout]
    Root --> ThemeProvider
    ThemeProvider --> Home[Home Page]
    
    Home --> TopBar
    TopBar --> NavItems[Navigation Items]
    TopBar --> ModelSwitcher[Model Switcher Dropdown]
    TopBar --> ThemeToggle[Theme Toggle Sun/Moon]
    TopBar --> DataViewerBtn[Data Viewer Button]
    
    Home -->|page=hero| HeroPage
    Home -->|page=features| FeaturesPage
    Home -->|page=security| SecurityPage
    Home -->|page=dashboard| DashboardView
    
    DashboardView --> Navigation
    DashboardView --> TabContent
    
    TabContent -->|tab=chat| ChatTab
    TabContent -->|tab=analytics| AnalyticsTab
    TabContent -->|tab=anomalies| AnomalyTab
    TabContent -->|tab=report| ReportTab
    
    ChatTab --> MarkdownRenderer
    ReportTab --> MarkdownRenderer
    
    Home --> DataPreviewModal
    
    HeroPage --> CapabilityCards[Backlit Gradient Cards]
    CapabilityCards -->|onClick| DashboardView
```

## 7. LLM Provider Abstraction

```mermaid
graph LR
    subgraph Provider["LLM Provider Interface"]
        Interface[BaseLLMProvider]
        Interface --> OpenAI[OpenAIProvider]
        Interface --> Anthropic[AnthropicProvider]
        Interface --> Gemini[GeminiProvider]
    end
    
    subgraph Config["Configuration"]
        Env[.env API Keys]
        Settings[Settings Pydantic]
        Env --> Settings
        Settings --> Provider
    end
    
    subgraph Consumers["Agent Consumers"]
        Coord[Coordinator]
        Summary[Summary Agent]
        Report[Report Agent]
        RAG[Agentic RAG]
    end
    
    Consumers --> Interface
    
    style OpenAI fill:#10b981,color:#fff
    style Anthropic fill:#f59e0b,color:#fff
    style Gemini fill:#3b82f6,color:#fff
```

## 8. API Endpoint Map

```mermaid
graph LR
    subgraph Endpoints["FastAPI Endpoints"]
        Chat["POST /api/chat"]
        Stream["POST /api/chat/stream"]
        Upload["POST /api/upload"]
        KPIs["GET /api/kpis"]
        Analytics["GET /api/analytics"]
        Anomalies["POST /api/anomalies"]
        Report["POST /api/report"]
        QuickReport["GET /api/report/quick"]
        Preview["GET /api/data/preview"]
        Config["GET /api/config"]
        SetLLM["POST /api/config/llm"]
        Forecast["GET /api/forecast"]
        Season["GET /api/forecast/seasonality"]
        CustSeg["GET /api/segmentation/customers"]
        ProdABC["GET /api/segmentation/products"]
        RegPerf["GET /api/segmentation/regions"]
        ChanEff["GET /api/segmentation/channels"]
        CmpPeriods["POST /api/comparison/periods"]
        CmpEntities["POST /api/comparison/entities"]
        Rank["GET /api/comparison/rank"]
        Health["GET /api/health"]
        Graph["GET /api/orchestrator/graph"]
        AgentInfo["GET /api/orchestrator/agents"]
        Stats["GET /api/platform/stats"]
        Cache["GET /api/cache/stats"]
        Questions["GET /api/sample-questions"]
    end
```

---

All diagrams are rendered using [Mermaid.js](https://mermaid.js.org/). To view them:
- Open in GitHub (renders natively)
- Use VS Code with the Mermaid extension
- Paste into [mermaid.live](https://mermaid.live)
