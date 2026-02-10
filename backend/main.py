"""
Multi-Agent Sales Intelligence Platform — FastAPI Backend
=========================================================
Central server orchestrating all agents, search, RAG, and caching.

API Endpoints:
  POST /api/chat         — Conversational Q&A (multi-agent pipeline)
  POST /api/chat/stream  — Streaming chat via SSE
  POST /api/upload       — Upload CSV data
  GET  /api/kpis         — Key performance indicators
  GET  /api/analytics    — Full analytics dashboard data
  POST /api/anomalies    — Run anomaly detection
  POST /api/report       — Generate executive report
  GET  /api/report/quick — Quick report (no LLM)
  GET  /api/data/preview — Preview loaded data
  GET  /api/config       — Current configuration & status
  POST /api/config/llm   — Switch LLM provider
  GET  /api/cache/stats  — Cache statistics
"""

import json
import logging
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Ensure backend dir is on sys.path for absolute imports
# ---------------------------------------------------------------------------
BACKEND_DIR = Path(__file__).parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from config import settings, DATA_DIR
from agents.coordinator import CoordinatorAgent
from agents.retrieval import RetrievalAgent
from agents.analytics import AnalyticsAgent
from agents.anomaly import AnomalyAgent
from agents.summary import SummaryAgent
from agents.report import ReportAgent
from agents.forecasting import ForecastingAgent
from agents.segmentation import SegmentationAgent
from agents.comparison import ComparisonAgent
from ingestion.pipeline import IngestionPipeline
from search.hybrid import HybridSearchEngine
from search.rag import RAGPipeline
from search.agentic_rag import AgenticRAGPipeline
from agents.orchestrator import (
    MultiAgentOrchestrator, PipelineBuilder, ExecutionTrace,
    AgentState, PipelineState,
)
from cache.query_cache import query_cache
from utils.helpers import hash_query, estimate_tokens

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
)
logger = logging.getLogger("sales-intelligence")

# ---------------------------------------------------------------------------
# Global state (initialised in lifespan)
# ---------------------------------------------------------------------------
pipeline: Optional[IngestionPipeline] = None
search_engine: Optional[HybridSearchEngine] = None
rag_pipeline: Optional[RAGPipeline] = None
agentic_rag: Optional[AgenticRAGPipeline] = None
coordinator: Optional[CoordinatorAgent] = None
retrieval_agent: Optional[RetrievalAgent] = None
analytics_agent: Optional[AnalyticsAgent] = None
anomaly_agent: Optional[AnomalyAgent] = None
summary_agent: Optional[SummaryAgent] = None
report_agent: Optional[ReportAgent] = None
forecasting_agent: Optional[ForecastingAgent] = None
segmentation_agent: Optional[SegmentationAgent] = None
comparison_agent: Optional[ComparisonAgent] = None


def _init_agents(df: pd.DataFrame, schema_desc: str, chunks: list[str]):
    """Initialise all agents and indices after data is loaded."""
    global search_engine, rag_pipeline, agentic_rag, coordinator
    global retrieval_agent, analytics_agent, anomaly_agent
    global summary_agent, report_agent
    global forecasting_agent, segmentation_agent, comparison_agent

    # Build hybrid search index
    search_engine = HybridSearchEngine(settings.embedding_model)
    search_engine.build_index(chunks)

    # RAG pipelines (standard + agentic)
    rag_pipeline = RAGPipeline(search_engine, schema_desc)
    agentic_rag = AgenticRAGPipeline(search_engine, schema_desc)

    # Agents
    coordinator = CoordinatorAgent()
    retrieval_agent = RetrievalAgent(df, search_engine)
    analytics_agent = AnalyticsAgent(df)
    anomaly_agent = AnomalyAgent(df)
    summary_agent = SummaryAgent()
    report_agent = ReportAgent(analytics_agent, anomaly_agent)
    forecasting_agent = ForecastingAgent(df)
    segmentation_agent = SegmentationAgent(df)
    comparison_agent = ComparisonAgent(df)

    logger.info("All agents initialized (9 agents total)")


# ---------------------------------------------------------------------------
# Lifespan: load default data on startup
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    global pipeline
    pipeline = IngestionPipeline()
    try:
        pipeline.load_csv()
        _init_agents(
            pipeline.df,
            pipeline.get_schema_description(),
            pipeline.all_chunks,
        )
        logger.info("Startup complete — data loaded, indices built, agents ready.")
    except Exception as e:
        logger.warning(f"Startup data load failed (will wait for upload): {e}")
    yield
    logger.info("Shutting down")


# ---------------------------------------------------------------------------
# FastAPI app
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Sales Intelligence Platform API",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------
class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    provider: Optional[str] = None
    conversation_id: Optional[str] = None
    use_rag: bool = True


class ChatResponse(BaseModel):
    response: str
    intent: dict
    agents_used: list[str]
    sources: list[dict] = []
    metadata: dict = {}
    cached: bool = False


class AnomalyRequest(BaseModel):
    zscore_threshold: float = Field(default=2.0, ge=0.5, le=5.0)
    pct_change_threshold: float = Field(default=25.0, ge=5.0, le=100.0)


class ReportRequest(BaseModel):
    period: str = Field(default="monthly", pattern="^(daily|weekly|monthly)$")
    target_period: Optional[str] = None
    provider: Optional[str] = None


class LLMConfigRequest(BaseModel):
    provider: str = Field(..., pattern="^(openai|anthropic|gemini)$")


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------
@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "data_loaded": pipeline is not None and pipeline.is_loaded,
        "index_built": search_engine is not None and search_engine.is_built,
        "available_providers": settings.get_available_providers(),
        "active_provider": settings.get_active_provider(),
    }


# ---------------------------------------------------------------------------
# Chat endpoint (full multi-agent pipeline)
# ---------------------------------------------------------------------------
@app.post("/api/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    _ensure_loaded()

    try:
        # Check cache
        cache_key = hash_query(req.query + (req.provider or ""))
        cached = query_cache.get(cache_key)
        if cached:
            cached["cached"] = True
            return ChatResponse(**cached)

        # 1. Coordinator: classify intent
        try:
            intent = await coordinator.classify_intent(req.query, req.provider)
        except Exception as e:
            logger.warning(f"Intent classification failed, using fallback: {e}")
            intent = coordinator._rule_based_classify(req.query)
        agents_needed = coordinator.determine_agents(intent)

        # 2. Retrieval agent: get relevant data
        retrieval = retrieval_agent.retrieve(
            intent.get("parameters", {}),
            query=req.query,
            use_search=req.use_rag,
        )

        # 3. Build data context
        data_ctx_parts = []

        # Filtered data summary
        if retrieval["filtered_data"] is not None and len(retrieval["filtered_data"]) > 0:
            data_ctx_parts.append(
                retrieval_agent.get_data_summary(retrieval["filtered_data"])
            )

        # Analytics results
        if "analytics" in agents_needed:
            try:
                params = intent.get("parameters", {})
                metric = params.get("metric") or "revenue"
                dimensions = params.get("dimensions", [])

                for dim in dimensions:
                    result = analytics_agent.revenue_by_dimension(
                        dim, metric, retrieval["filtered_data"]
                    )
                    data_ctx_parts.append(
                        analytics_agent.format_analytics_result(
                            result, f"{metric.title()} by {dim.title()}"
                        )
                    )

                # Add growth data
                growth = analytics_agent.compute_growth("MoM", metric, retrieval["filtered_data"])
                if growth:
                    data_ctx_parts.append(
                        analytics_agent.format_analytics_result(growth, "Month-over-Month Growth")
                    )
            except Exception as e:
                logger.warning(f"Analytics agent failed: {e}")

        # Anomaly results
        if "anomaly" in agents_needed:
            try:
                anomalies = anomaly_agent.detect_all(df=retrieval["filtered_data"])
                if anomalies:
                    data_ctx_parts.append(
                        "DETECTED ANOMALIES:\n" +
                        "\n".join(f"- [{a['severity']}] {a['explanation']}" for a in anomalies[:5])
                    )
            except Exception as e:
                logger.warning(f"Anomaly agent failed: {e}")

        # Search results context
        if retrieval["search_results"]:
            search_ctx = "\n".join(
                r["chunk"] for r in retrieval["search_results"][:5]
            )
            data_ctx_parts.append(f"SEARCH RESULTS:\n{search_ctx}")

        # Forecasting results
        if "forecasting" in agents_needed and forecasting_agent:
            try:
                fc = forecasting_agent.forecast_revenue(periods_ahead=3)
                data_ctx_parts.append(forecasting_agent.format_forecast(fc))
            except Exception as e:
                logger.warning(f"Forecasting agent failed: {e}")

        # Segmentation results
        if "segmentation" in agents_needed and segmentation_agent:
            try:
                seg = segmentation_agent.customer_segment_profile()
                data_ctx_parts.append(segmentation_agent.format_segmentation(seg, "segment"))
                abc = segmentation_agent.product_abc_analysis()
                data_ctx_parts.append(segmentation_agent.format_segmentation(abc, "abc"))
            except Exception as e:
                logger.warning(f"Segmentation agent failed: {e}")

        # Comparison results
        if "comparison" in agents_needed and comparison_agent:
            try:
                params = intent.get("parameters", {})
                time_period = params.get("time_period", {})
                comp = time_period.get("comparison")
                if comp and "vs" in comp.lower():
                    parts = comp.split("vs")
                    if len(parts) == 2:
                        cmp = comparison_agent.compare_periods(parts[0].strip(), parts[1].strip())
                        data_ctx_parts.append(comparison_agent.format_comparison(cmp))
            except Exception as e:
                logger.warning(f"Comparison agent failed: {e}")

        data_context = "\n\n".join(data_ctx_parts)

        # 4. Generate response — try agentic RAG first, fall back to summary agent
        intent_type = intent.get("intent", "chat_qa")
        response_text = ""
        sources = []
        metadata = {}

        try:
            if req.use_rag and agentic_rag:
                result = await agentic_rag.query(
                    query=req.query,
                    provider=req.provider,
                    system_type="analytics" if intent_type == "analytics" else "rag",
                    conversation_history=summary_agent.get_conversation_history(
                        req.conversation_id or ""
                    ),
                    enable_analysis=True,
                    enable_verification=False,
                )
                response_text = result["response"]
                sources = result.get("sources", [])
                metadata = result.get("metadata", {})
            else:
                raise Exception("RAG not available, using summary agent")
        except Exception as rag_err:
            logger.warning(f"Agentic RAG failed, falling back to summary agent: {rag_err}")
            try:
                result = await summary_agent.generate_summary(
                    data_context=data_context,
                    query=req.query,
                    provider=req.provider,
                    conversation_id=req.conversation_id,
                )
                response_text = result["response"]
                metadata = result.get("metadata", {})
            except Exception as summary_err:
                logger.error(f"Summary agent also failed: {summary_err}")
                response_text = (
                    f"I was unable to fully process your query due to an internal error. "
                    f"Here is what I know based on the data:\n\n"
                    f"{data_context[:2000] if data_context else 'No data context was gathered.'}\n\n"
                    f"Please try rephrasing your question or ask something more specific."
                )
                metadata = {"error": str(summary_err)}

        # Build response
        response_data = {
            "response": response_text,
            "intent": intent,
            "agents_used": agents_needed,
            "sources": sources,
            "metadata": metadata,
            "cached": False,
        }

        # Cache the result
        cost = metadata.get("estimated_cost_usd", 0)
        query_cache.set(cache_key, response_data, estimated_cost=cost)

        return ChatResponse(**response_data)

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat endpoint error: {e}", exc_info=True)
        # Return a graceful error response instead of 500
        return ChatResponse(
            response=f"I encountered an error processing your request: {str(e)}. Please try again or rephrase your question.",
            intent={"intent": "error", "parameters": {}},
            agents_used=[],
            sources=[],
            metadata={"error": str(e)},
            cached=False,
        )


# ---------------------------------------------------------------------------
# Streaming chat endpoint (SSE)
# ---------------------------------------------------------------------------
@app.post("/api/chat/stream")
async def chat_stream(req: ChatRequest):
    _ensure_loaded()

    async def event_generator():
        try:
            # Classify intent
            intent = await coordinator.classify_intent(req.query, req.provider)
            yield f"data: {json.dumps({'type': 'intent', 'data': intent})}\n\n"

            # Stream RAG response
            if req.use_rag and rag_pipeline:
                async for chunk in rag_pipeline.query_stream(
                    query=req.query,
                    provider=req.provider,
                ):
                    yield f"data: {json.dumps({'type': 'token', 'data': chunk})}\n\n"
            else:
                # Non-streaming fallback
                result = await summary_agent.generate_summary(
                    data_context=retrieval_agent.get_data_summary(),
                    query=req.query,
                    provider=req.provider,
                )
                yield f"data: {json.dumps({'type': 'token', 'data': result['response']})}\n\n"

            yield f"data: {json.dumps({'type': 'done'})}\n\n"
        except Exception as e:
            yield f"data: {json.dumps({'type': 'error', 'data': str(e)})}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Upload CSV
# ---------------------------------------------------------------------------
@app.post("/api/upload")
async def upload_csv(file: UploadFile = File(...)):
    global pipeline
    if not file.filename.endswith(".csv"):
        raise HTTPException(400, "Only CSV files are supported")

    content = await file.read()
    csv_str = content.decode("utf-8")

    pipeline = IngestionPipeline()
    pipeline.load_csv(csv_content=csv_str)
    _init_agents(
        pipeline.df,
        pipeline.get_schema_description(),
        pipeline.all_chunks,
    )
    query_cache.clear()

    return {
        "status": "success",
        "rows": len(pipeline.df),
        "columns": list(pipeline.df.columns),
        "message": f"Loaded {len(pipeline.df)} rows, rebuilt indices.",
    }


# ---------------------------------------------------------------------------
# KPIs
# ---------------------------------------------------------------------------
@app.get("/api/kpis")
async def get_kpis():
    _ensure_loaded()
    return analytics_agent.compute_kpis()


# ---------------------------------------------------------------------------
# Analytics dashboard data
# ---------------------------------------------------------------------------
@app.get("/api/analytics")
async def get_analytics(
    metric: str = Query("revenue", description="Metric to analyze"),
    dimension: Optional[str] = Query(None, description="Dimension to group by"),
    period: str = Query("month", description="Time period grouping"),
):
    _ensure_loaded()

    result = {
        "kpis": analytics_agent.compute_kpis(),
        "charts": analytics_agent.get_charts_data(),
    }

    if dimension:
        result["custom_breakdown"] = analytics_agent.revenue_by_dimension(
            dimension, metric
        )

    return result


# ---------------------------------------------------------------------------
# Anomaly detection
# ---------------------------------------------------------------------------
@app.post("/api/anomalies")
async def detect_anomalies(req: AnomalyRequest = AnomalyRequest()):
    _ensure_loaded()
    anomalies = anomaly_agent.detect_all(
        zscore_threshold=req.zscore_threshold,
        pct_threshold=req.pct_change_threshold,
    )
    return {
        "anomalies": anomalies,
        "total": len(anomalies),
        "by_severity": {
            s: len([a for a in anomalies if a["severity"] == s])
            for s in ["critical", "high", "medium", "low"]
        },
    }


# ---------------------------------------------------------------------------
# Report generation
# ---------------------------------------------------------------------------
@app.post("/api/report")
async def generate_report(req: ReportRequest):
    _ensure_loaded()
    return await report_agent.generate_report(
        period=req.period,
        target_period=req.target_period,
        provider=req.provider,
    )


@app.get("/api/report/quick")
async def quick_report():
    _ensure_loaded()
    return report_agent.generate_quick_report()


# ---------------------------------------------------------------------------
# Forecasting
# ---------------------------------------------------------------------------
@app.get("/api/forecast")
async def get_forecast(
    periods: int = Query(3, ge=1, le=12),
    period_type: str = Query("month", description="month or quarter"),
    metric: str = Query("revenue"),
):
    _ensure_loaded()
    result = forecasting_agent.forecast_revenue(
        periods_ahead=periods, period=period_type, metric=metric
    )
    if "error" in result:
        raise HTTPException(400, result["error"])
    return result


@app.get("/api/forecast/seasonality")
async def get_seasonality(metric: str = Query("revenue")):
    _ensure_loaded()
    return forecasting_agent.detect_seasonality(metric=metric)


# ---------------------------------------------------------------------------
# Segmentation
# ---------------------------------------------------------------------------
@app.get("/api/segmentation/customers")
async def customer_segments():
    _ensure_loaded()
    return segmentation_agent.customer_segment_profile()


@app.get("/api/segmentation/products")
async def product_abc():
    _ensure_loaded()
    return segmentation_agent.product_abc_analysis()


@app.get("/api/segmentation/regions")
async def regional_performance():
    _ensure_loaded()
    return segmentation_agent.regional_performance()


@app.get("/api/segmentation/channels")
async def channel_effectiveness():
    _ensure_loaded()
    return segmentation_agent.channel_effectiveness()


# ---------------------------------------------------------------------------
# Comparison
# ---------------------------------------------------------------------------
class ComparisonRequest(BaseModel):
    period1: str
    period2: str
    metrics: Optional[list[str]] = None


class EntityComparisonRequest(BaseModel):
    dimension: str
    entity1: str
    entity2: str


@app.post("/api/comparison/periods")
async def compare_periods(req: ComparisonRequest):
    _ensure_loaded()
    return comparison_agent.compare_periods(req.period1, req.period2, req.metrics)


@app.post("/api/comparison/entities")
async def compare_entities(req: EntityComparisonRequest):
    _ensure_loaded()
    return comparison_agent.compare_entities(req.dimension, req.entity1, req.entity2)


@app.get("/api/comparison/rank")
async def rank_entities(
    dimension: str = Query("product_name"),
    metric: str = Query("revenue"),
    top_n: int = Query(10, ge=1, le=50),
):
    _ensure_loaded()
    return comparison_agent.rank_entities(dimension, metric, top_n)


# ---------------------------------------------------------------------------
# Data preview
# ---------------------------------------------------------------------------
@app.get("/api/data/preview")
async def data_preview(rows: int = Query(20, ge=1, le=200)):
    _ensure_loaded()
    return pipeline.get_preview(n=rows)


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------
@app.get("/api/config")
async def get_config():
    return {
        "available_providers": settings.get_available_providers(),
        "active_provider": settings.get_active_provider(),
        "data_loaded": pipeline is not None and pipeline.is_loaded,
        "index_built": search_engine is not None and search_engine.is_built,
        "index_chunks": search_engine.chunk_count if search_engine else 0,
        "cache_stats": query_cache.stats,
        "models": {
            "openai": settings.openai_model,
            "anthropic": settings.anthropic_model,
            "gemini": settings.gemini_model,
        },
    }


@app.post("/api/config/llm")
async def set_llm_provider(req: LLMConfigRequest):
    available = settings.get_available_providers()
    if req.provider not in available:
        raise HTTPException(
            400,
            f"Provider '{req.provider}' not available. "
            f"Available: {available}. Check API keys in .env.",
        )
    settings.default_llm_provider = req.provider
    return {"status": "ok", "active_provider": req.provider}


# ---------------------------------------------------------------------------
# Cache stats
# ---------------------------------------------------------------------------
@app.get("/api/cache/stats")
async def cache_stats():
    return query_cache.stats


# ---------------------------------------------------------------------------
# Sample questions
# ---------------------------------------------------------------------------
@app.get("/api/sample-questions")
async def sample_questions():
    return {
        "questions": [
            "What were total sales last month?",
            "Which product had the highest revenue?",
            "Compare Q1 vs Q2 performance.",
            "Show revenue by region for electronics.",
            "Why did sales drop in the South region?",
            "What are the top 5 products by revenue?",
            "Summarize this month's sales performance.",
            "Which region is underperforming?",
            "Show me revenue trends by category.",
            "Generate a monthly executive report.",
            "What is the average order value?",
            "Detect any anomalies in the sales data.",
            "Forecast revenue for the next 3 months.",
            "Profile customer segments by spending.",
            "Compare electronics vs clothing sales.",
            "Rank regions by profit margin.",
            "What's the seasonal trend in revenue?",
            "Classify products into ABC tiers.",
        ]
    }


# ---------------------------------------------------------------------------
# Orchestrator info
# ---------------------------------------------------------------------------
@app.get("/api/orchestrator/graph")
async def orchestrator_graph(intent: str = Query("chat_qa")):
    """Return the agent dependency graph for a given intent."""
    graph = PipelineBuilder.get_agent_dependency_graph(intent)
    return {
        "intent": intent,
        "graph": graph,
        "agents": list(graph.keys()),
        "total_agents": len(graph),
    }


@app.get("/api/orchestrator/agents")
async def orchestrator_agents():
    """Return information about all available agents."""
    agents = [
        {
            "name": "Coordinator",
            "id": "coordinator",
            "description": "Classifies user intent and routes to specialist agents",
            "capabilities": ["intent_classification", "parameter_extraction", "routing"],
            "status": "active" if coordinator else "inactive",
        },
        {
            "name": "Retrieval",
            "id": "retrieval",
            "description": "Fetches and filters relevant data using hybrid search",
            "capabilities": ["data_filtering", "bm25_search", "faiss_search", "rrf_fusion"],
            "status": "active" if retrieval_agent else "inactive",
        },
        {
            "name": "Analytics",
            "id": "analytics",
            "description": "Computes KPIs, aggregations, growth metrics, and comparisons",
            "capabilities": ["kpi_computation", "aggregation", "growth_analysis", "comparison"],
            "status": "active" if analytics_agent else "inactive",
        },
        {
            "name": "Anomaly Detection",
            "id": "anomaly",
            "description": "Detects unusual patterns using statistical methods",
            "capabilities": ["zscore_detection", "pct_change", "product_outliers", "channel_shift"],
            "status": "active" if anomaly_agent else "inactive",
        },
        {
            "name": "Summary",
            "id": "summary",
            "description": "Generates natural language summaries with multi-turn memory",
            "capabilities": ["summarization", "conversation_memory", "explanation"],
            "status": "active" if summary_agent else "inactive",
        },
        {
            "name": "Report",
            "id": "report",
            "description": "Produces structured executive reports with KPIs and recommendations",
            "capabilities": ["report_generation", "kpi_formatting", "highlights_extraction"],
            "status": "active" if report_agent else "inactive",
        },
        {
            "name": "Forecasting",
            "id": "forecasting",
            "description": "Generates statistical forecasts using trend analysis and seasonal decomposition",
            "capabilities": ["linear_trend", "seasonal_analysis", "confidence_intervals", "growth_projection"],
            "status": "active" if forecasting_agent else "inactive",
        },
        {
            "name": "Segmentation",
            "id": "segmentation",
            "description": "Performs customer, product and regional segmentation with ABC/Pareto analysis",
            "capabilities": ["customer_profiling", "product_abc", "regional_clustering", "channel_ranking"],
            "status": "active" if segmentation_agent else "inactive",
        },
        {
            "name": "Comparison",
            "id": "comparison",
            "description": "Executes period-over-period and entity-vs-entity comparisons with breakdowns",
            "capabilities": ["period_comparison", "entity_comparison", "ranking", "multi_metric"],
            "status": "active" if comparison_agent else "inactive",
        },
    ]
    return {"agents": agents, "total": len(agents)}


@app.get("/api/platform/stats")
async def platform_stats():
    """Return comprehensive platform statistics."""
    stats = {
        "data": {
            "loaded": pipeline is not None and pipeline.is_loaded,
            "rows": len(pipeline.df) if pipeline and pipeline.is_loaded else 0,
            "columns": list(pipeline.df.columns) if pipeline and pipeline.is_loaded else [],
        },
        "search": {
            "index_built": search_engine is not None and search_engine.is_built,
            "total_chunks": search_engine.chunk_count if search_engine else 0,
            "embedding_model": settings.embedding_model,
        },
        "llm": {
            "available_providers": settings.get_available_providers(),
            "active_provider": settings.get_active_provider(),
            "models": {
                "openai": settings.openai_model,
                "anthropic": settings.anthropic_model,
                "gemini": settings.gemini_model,
            },
        },
        "cache": query_cache.stats,
        "agents": {
            "coordinator": coordinator is not None,
            "retrieval": retrieval_agent is not None,
            "analytics": analytics_agent is not None,
            "anomaly": anomaly_agent is not None,
            "summary": summary_agent is not None,
            "report": report_agent is not None,
            "forecasting": forecasting_agent is not None,
            "segmentation": segmentation_agent is not None,
            "comparison": comparison_agent is not None,
        },
        "pipeline": {
            "type": "agentic_rag",
            "search_engine": "hybrid_bm25_faiss",
            "orchestrator": "dag_based",
            "max_parallel_agents": 4,
        },
    }
    return stats


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _ensure_loaded():
    """Raise 400 if data has not been loaded yet."""
    if pipeline is None or not pipeline.is_loaded:
        raise HTTPException(
            400,
            "No data loaded. Upload a CSV via POST /api/upload "
            "or place sample_sales.csv in backend/data/.",
        )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.backend_port,
        reload=True,
        log_level="info",
    )
