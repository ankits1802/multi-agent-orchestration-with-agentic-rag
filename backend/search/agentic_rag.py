"""
Agentic RAG Pipeline
=====================
An advanced RAG implementation that goes beyond simple retrieve-then-generate
by incorporating agent-like decision-making capabilities:

  1. Query Analysis     - Classify query complexity and decompose if needed
  2. Adaptive Retrieval - Choose retrieval strategy based on query type
  3. Multi-Hop Search   - Iteratively refine search for complex queries
  4. Context Evaluation - Score relevance and decide if more retrieval needed
  5. Answer Synthesis   - Generate response with source attribution
  6. Self-Verification  - Check answer against retrieved evidence

Architecture:
  Query → [Analyze] → [Plan Retrieval] → [Execute Search (multi-hop)]
        → [Evaluate Context] → [Synthesize Answer] → [Verify] → Response
"""

import logging
import time
from typing import Optional, AsyncGenerator

from llm.provider import LLMProvider, get_llm_provider
from search.hybrid import HybridSearchEngine
from utils.helpers import estimate_tokens

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# System Prompts for Agentic RAG stages
# ---------------------------------------------------------------------------

QUERY_ANALYZER_PROMPT = """Analyze this sales data query and return a brief JSON object with:
- "complexity": "simple" | "moderate" | "complex"
- "sub_queries": list of 1-3 focused sub-queries to search for (decompose complex queries)
- "search_strategy": "direct" | "multi_hop" | "aggregation" | "comparison"
- "key_entities": list of key terms to search (products, regions, dates, metrics)

Query: {query}

Return ONLY valid JSON, no explanation."""

CONTEXT_EVALUATOR_PROMPT = """Given this query and retrieved context, evaluate:
1. Does the context contain enough information to answer the query? (yes/no)
2. What specific information is missing, if any?
3. Rate relevance 1-10.

Query: {query}
Context (first 500 chars): {context_preview}

Return a brief assessment in 2-3 sentences. Start with "SUFFICIENT:" or "INSUFFICIENT:"."""

RAG_SYSTEM_PROMPT = """You are an expert AI Sales Analyst for a multi-agent sales intelligence platform.
Your role is to answer questions accurately based ONLY on the provided sales data context.

CRITICAL RULES:
1. ONLY use information from the provided context to answer questions.
2. If the context does not contain enough information, say so explicitly.
3. NEVER fabricate numbers, dates, or statistics.
4. When presenting numbers, be precise and include units (e.g., "$1,234.56", "15 units").
5. For calculations, show your reasoning briefly.
6. If asked about trends, base them only on the data provided.
7. Format responses in clear, professional language suitable for executives.
8. Use bullet points and structured formatting when presenting multiple data points.
9. When comparing periods, always state both values and the percentage change.
10. If the query is ambiguous, state your interpretation before answering.
11. Cite source numbers [Source N] when referencing specific data points.

DATA SCHEMA:
{schema_description}
"""

ANALYTICS_SYSTEM_PROMPT = """You are an AI Analytics Engine that converts natural language into data insights.
Based on the provided data context, perform the requested analysis and return structured insights.

Rules:
- Present results as clear tables or bullet points
- Include totals and percentages where relevant
- Note any limitations in the data
- Be precise with all numbers
- Cite source numbers [Source N] when referencing data

DATA SCHEMA:
{schema_description}
"""

VERIFICATION_PROMPT = """Verify this answer against the provided evidence. Check for:
1. Any numbers not supported by the context
2. Any claims not grounded in evidence
3. Logical consistency

If the answer is well-grounded, respond with "VERIFIED".
If there are issues, briefly state them starting with "ISSUES:".

Context summary: {context_summary}
Answer to verify: {answer_preview}"""


# ---------------------------------------------------------------------------
# Agentic RAG Pipeline
# ---------------------------------------------------------------------------

class AgenticRAGPipeline:
    """
    Agentic RAG pipeline with multi-hop retrieval, context evaluation,
    and self-verification.
    
    This extends the basic RAG pipeline with agent-like reasoning:
    - Decomposes complex queries into sub-queries
    - Performs multiple retrieval passes when context is insufficient
    - Evaluates retrieved context quality before generation
    - Verifies generated answers against evidence
    """

    def __init__(
        self,
        search_engine: HybridSearchEngine,
        schema_description: str = "",
        max_hops: int = 3,
        min_relevance_threshold: float = 0.3,
    ):
        self.search_engine = search_engine
        self.schema_description = schema_description
        self.max_hops = max_hops
        self.min_relevance_threshold = min_relevance_threshold

    # ----- Stage 1: Query Analysis -----

    async def _analyze_query(self, query: str, provider: Optional[str] = None) -> dict:
        """
        Analyze query complexity and determine retrieval strategy.
        Returns complexity, sub-queries, and key entities.
        """
        try:
            llm = get_llm_provider(provider)
            raw = await llm.generate(
                prompt=QUERY_ANALYZER_PROMPT.format(query=query),
                system_prompt="You are a query analysis engine. Return only valid JSON.",
                temperature=0.1,
            )

            # Parse JSON from response
            import json
            # Strip markdown code fences if present
            cleaned = raw.strip()
            if cleaned.startswith("```"):
                cleaned = cleaned.split("\n", 1)[-1].rsplit("```", 1)[0]
            analysis = json.loads(cleaned)

            return {
                "complexity": analysis.get("complexity", "simple"),
                "sub_queries": analysis.get("sub_queries", [query]),
                "search_strategy": analysis.get("search_strategy", "direct"),
                "key_entities": analysis.get("key_entities", []),
            }
        except Exception as e:
            logger.warning(f"Query analysis failed, using defaults: {e}")
            return {
                "complexity": "simple",
                "sub_queries": [query],
                "search_strategy": "direct",
                "key_entities": [],
            }

    # ----- Stage 2: Adaptive Retrieval -----

    def _retrieve_context(
        self,
        query: str,
        top_k: int = 8,
        exclude_chunks: set = None,
    ) -> tuple[str, list[dict]]:
        """Retrieve relevant chunks, optionally excluding already-seen ones."""
        results = self.search_engine.search(query, top_k=top_k + 5)

        if exclude_chunks:
            results = [r for r in results if r["chunk"] not in exclude_chunks]

        results = results[:top_k]

        if not results:
            return "No relevant data found in the index.", []

        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(
                f"[Source {i}] (relevance: {r['score']:.3f})\n{r['chunk']}"
            )

        return "\n\n".join(context_parts), results

    async def _multi_hop_retrieve(
        self,
        query: str,
        sub_queries: list[str],
        top_k: int = 8,
        provider: Optional[str] = None,
    ) -> tuple[str, list[dict]]:
        """
        Multi-hop retrieval: run sub-queries and merge results.
        Deduplicates and re-ranks across all hops.
        """
        all_results: list[dict] = []
        seen_chunks: set = set()

        # Hop 1: Original query
        _, results = self._retrieve_context(query, top_k=top_k)
        for r in results:
            if r["chunk"] not in seen_chunks:
                all_results.append(r)
                seen_chunks.add(r["chunk"])

        # Hop 2+: Sub-queries
        for sq in sub_queries[:self.max_hops - 1]:
            if sq.strip().lower() == query.strip().lower():
                continue
            _, sub_results = self._retrieve_context(
                sq, top_k=4, exclude_chunks=seen_chunks
            )
            for r in sub_results:
                if r["chunk"] not in seen_chunks:
                    all_results.append(r)
                    seen_chunks.add(r["chunk"])

        # Sort by score descending, take top-K
        all_results.sort(key=lambda x: x["score"], reverse=True)
        final_results = all_results[:top_k]

        if not final_results:
            return "No relevant data found.", []

        context_parts = []
        for i, r in enumerate(final_results, 1):
            context_parts.append(
                f"[Source {i}] (relevance: {r['score']:.3f})\n{r['chunk']}"
            )

        return "\n\n".join(context_parts), final_results

    # ----- Stage 3: Context Evaluation -----

    async def _evaluate_context(
        self,
        query: str,
        context: str,
        provider: Optional[str] = None,
    ) -> dict:
        """Evaluate whether retrieved context is sufficient."""
        try:
            llm = get_llm_provider(provider)
            evaluation = await llm.generate(
                prompt=CONTEXT_EVALUATOR_PROMPT.format(
                    query=query,
                    context_preview=context[:500],
                ),
                system_prompt="You are a relevance evaluation engine.",
                temperature=0.1,
            )

            is_sufficient = evaluation.strip().upper().startswith("SUFFICIENT")
            return {
                "sufficient": is_sufficient,
                "evaluation": evaluation.strip(),
            }
        except Exception as e:
            logger.warning(f"Context evaluation failed: {e}")
            return {"sufficient": True, "evaluation": "Evaluation skipped"}

    # ----- Stage 4: Answer Synthesis -----

    def _build_prompt(
        self,
        query: str,
        context: str,
        system_type: str = "rag",
        conversation_history: list[dict] = None,
        analysis: dict = None,
    ) -> tuple[str, str]:
        """Build the full prompt with system instructions, context, and query."""
        if system_type == "analytics":
            system = ANALYTICS_SYSTEM_PROMPT.format(
                schema_description=self.schema_description
            )
        else:
            system = RAG_SYSTEM_PROMPT.format(
                schema_description=self.schema_description
            )

        parts = []

        if conversation_history:
            parts.append("CONVERSATION HISTORY:")
            for msg in conversation_history[-6:]:
                role = msg.get("role", "user")
                content = msg.get("content", "")
                parts.append(f"  {role.upper()}: {content}")
            parts.append("")

        if analysis and analysis.get("complexity") != "simple":
            parts.append("QUERY ANALYSIS:")
            parts.append(f"  Complexity: {analysis.get('complexity', 'unknown')}")
            parts.append(f"  Strategy: {analysis.get('search_strategy', 'direct')}")
            if analysis.get("key_entities"):
                parts.append(f"  Key entities: {', '.join(analysis['key_entities'])}")
            parts.append("")

        parts.append("RETRIEVED DATA CONTEXT:")
        parts.append(context)
        parts.append("")
        parts.append(f"USER QUESTION: {query}")
        parts.append("")
        parts.append(
            "Provide a comprehensive, data-backed answer with source citations [Source N]. "
            "If the context is insufficient, state what additional data would be needed."
        )

        return system, "\n".join(parts)

    # ----- Stage 5: Self-Verification -----

    async def _verify_answer(
        self,
        answer: str,
        context: str,
        provider: Optional[str] = None,
    ) -> dict:
        """Verify generated answer against evidence."""
        try:
            llm = get_llm_provider(provider)
            verification = await llm.generate(
                prompt=VERIFICATION_PROMPT.format(
                    context_summary=context[:400],
                    answer_preview=answer[:400],
                ),
                system_prompt="You are a fact-checking verification engine.",
                temperature=0.1,
            )

            is_verified = "VERIFIED" in verification.upper()
            return {
                "verified": is_verified,
                "details": verification.strip(),
            }
        except Exception as e:
            logger.warning(f"Verification failed: {e}")
            return {"verified": True, "details": "Verification skipped"}

    # ----- Main Pipeline -----

    async def query(
        self,
        query: str,
        provider: Optional[str] = None,
        top_k: int = 8,
        system_type: str = "rag",
        conversation_history: list[dict] = None,
        temperature: float = 0.3,
        enable_analysis: bool = True,
        enable_verification: bool = False,
    ) -> dict:
        """
        Full Agentic RAG pipeline:
          Analyze → Retrieve (multi-hop) → Evaluate → Generate → Verify

        Args:
            query: User's question
            provider: LLM provider name
            top_k: Number of context chunks
            system_type: 'rag' or 'analytics'
            conversation_history: Previous turns
            temperature: LLM temperature
            enable_analysis: Whether to run query analysis (adds latency)
            enable_verification: Whether to verify answer (adds latency)

        Returns:
            Dict with response, sources, analysis, verification, and metadata
        """
        start_time = time.time()
        total_tokens = 0
        total_cost = 0.0
        stages_completed = []

        # Stage 1: Query Analysis
        analysis = None
        if enable_analysis:
            try:
                analysis = await self._analyze_query(query, provider)
                stages_completed.append("analysis")
                logger.info(
                    f"Query analysis: complexity={analysis['complexity']}, "
                    f"strategy={analysis['search_strategy']}, "
                    f"sub_queries={len(analysis['sub_queries'])}"
                )
            except Exception:
                analysis = {
                    "complexity": "simple",
                    "sub_queries": [query],
                    "search_strategy": "direct",
                    "key_entities": [],
                }

        # Stage 2: Adaptive Retrieval
        if analysis and analysis["search_strategy"] == "multi_hop" and len(analysis["sub_queries"]) > 1:
            context, sources = await self._multi_hop_retrieve(
                query, analysis["sub_queries"], top_k=top_k, provider=provider
            )
            stages_completed.append("multi_hop_retrieval")
        else:
            context, sources = self._retrieve_context(query, top_k=top_k)
            stages_completed.append("direct_retrieval")

        # Stage 3: Context Evaluation (only for complex queries)
        evaluation = None
        if analysis and analysis["complexity"] in ("moderate", "complex"):
            evaluation = await self._evaluate_context(query, context, provider)
            stages_completed.append("context_evaluation")

            if not evaluation["sufficient"]:
                # Additional retrieval hop with key entities
                extra_query = " ".join(analysis.get("key_entities", [query]))
                seen = {s["chunk"] for s in sources}
                extra_context, extra_sources = self._retrieve_context(
                    extra_query, top_k=4, exclude_chunks=seen
                )
                if extra_sources:
                    context += "\n\n" + extra_context
                    sources.extend(extra_sources)
                    stages_completed.append("supplementary_retrieval")

        # Stage 4: Answer Synthesis
        system_prompt, user_prompt = self._build_prompt(
            query, context, system_type, conversation_history, analysis
        )

        input_tokens = estimate_tokens(system_prompt + user_prompt)
        total_tokens += input_tokens

        llm = get_llm_provider(provider)
        response = await llm.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        )
        stages_completed.append("synthesis")

        output_tokens = estimate_tokens(response)
        total_tokens += output_tokens
        total_cost += llm.estimate_cost(input_tokens, output_tokens)

        # Stage 5: Self-Verification (optional)
        verification = None
        if enable_verification:
            verification = await self._verify_answer(response, context, provider)
            stages_completed.append("verification")

        elapsed_ms = (time.time() - start_time) * 1000

        return {
            "response": response,
            "sources": [
                {"chunk": s["chunk"][:200] + "...", "score": s["score"]}
                for s in sources[:5]
            ],
            "analysis": analysis,
            "evaluation": evaluation,
            "verification": verification,
            "stages_completed": stages_completed,
            "metadata": {
                "provider": llm.provider_name,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_cost_usd": round(total_cost, 6),
                "chunks_retrieved": len(sources),
                "pipeline": "agentic_rag",
                "stages": stages_completed,
                "elapsed_ms": round(elapsed_ms, 1),
            },
        }

    async def query_stream(
        self,
        query: str,
        provider: Optional[str] = None,
        top_k: int = 8,
        system_type: str = "rag",
        conversation_history: list[dict] = None,
        temperature: float = 0.3,
    ) -> AsyncGenerator[str, None]:
        """
        Streaming Agentic RAG:
        Uses direct retrieval (no multi-hop for streaming)
        but still applies the enhanced prompt construction.
        """
        # Simple analysis for key entities (no LLM call)
        context, sources = self._retrieve_context(query, top_k=top_k)

        system_prompt, user_prompt = self._build_prompt(
            query, context, system_type, conversation_history
        )

        llm = get_llm_provider(provider)
        async for chunk in llm.generate_stream(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        ):
            yield chunk


# ---------------------------------------------------------------------------
# Backward-compatible alias
# ---------------------------------------------------------------------------

# Keep RAGPipeline importable for existing code
RAGPipeline = AgenticRAGPipeline
