"""
RAG (Retrieval-Augmented Generation) Pipeline
=============================================
Retrieves relevant context from the hybrid search engine,
constructs a grounded prompt, and generates an LLM response.

Flow:
  User Query → Hybrid Search → Top-K Context Chunks
  → Prompt Assembly (System + Context + Query)
  → LLM Generation → Grounded Answer
"""

import logging
from typing import Optional, AsyncGenerator

from llm.provider import LLMProvider, get_llm_provider
from search.hybrid import HybridSearchEngine
from utils.helpers import estimate_tokens

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# System prompts with guardrails against hallucination
# ---------------------------------------------------------------------------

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

DATA SCHEMA:
{schema_description}
"""


class RAGPipeline:
    """
    Retrieval-Augmented Generation pipeline.

    Components:
    - HybridSearchEngine for context retrieval
    - LLMProvider for grounded generation
    - Prompt templates with guardrails
    """

    def __init__(
        self,
        search_engine: HybridSearchEngine,
        schema_description: str = "",
    ):
        self.search_engine = search_engine
        self.schema_description = schema_description

    def _build_context(self, query: str, top_k: int = 8) -> tuple[str, list[dict]]:
        """
        Retrieve relevant chunks and build context string.

        Returns:
            (context_text, search_results)
        """
        results = self.search_engine.search(query, top_k=top_k)

        if not results:
            return "No relevant data found in the index.", []

        context_parts = []
        for i, r in enumerate(results, 1):
            context_parts.append(f"[Source {i}] (relevance: {r['score']})\n{r['chunk']}")

        context_text = "\n\n".join(context_parts)
        return context_text, results

    def _build_prompt(
        self,
        query: str,
        context: str,
        system_type: str = "rag",
        conversation_history: list[dict] = None,
    ) -> tuple[str, str]:
        """
        Build the full prompt with system instructions, context, and query.

        Returns:
            (system_prompt, user_prompt)
        """
        # Choose system prompt template
        if system_type == "analytics":
            system = ANALYTICS_SYSTEM_PROMPT.format(
                schema_description=self.schema_description
            )
        else:
            system = RAG_SYSTEM_PROMPT.format(
                schema_description=self.schema_description
            )

        # Build user prompt
        parts = []

        # Include conversation history for multi-turn
        if conversation_history:
            parts.append("CONVERSATION HISTORY:")
            for msg in conversation_history[-6:]:  # Last 3 exchanges
                role = msg.get("role", "user")
                content = msg.get("content", "")
                parts.append(f"  {role.upper()}: {content}")
            parts.append("")

        parts.append("RETRIEVED DATA CONTEXT:")
        parts.append(context)
        parts.append("")
        parts.append(f"USER QUESTION: {query}")
        parts.append("")
        parts.append(
            "Please provide a comprehensive, data-backed answer. "
            "If the context is insufficient, state what additional data would be needed."
        )

        user_prompt = "\n".join(parts)
        return system, user_prompt

    async def query(
        self,
        query: str,
        provider: Optional[str] = None,
        top_k: int = 8,
        system_type: str = "rag",
        conversation_history: list[dict] = None,
        temperature: float = 0.3,
    ) -> dict:
        """
        Full RAG pipeline: retrieve → prompt → generate.

        Args:
            query: User's question.
            provider: LLM provider name (openai/anthropic/gemini).
            top_k: Number of context chunks to retrieve.
            system_type: 'rag' or 'analytics'.
            conversation_history: Previous conversation turns.
            temperature: LLM temperature parameter.

        Returns:
            Dict with response, sources, token estimates, and cost.
        """
        # Step 1: Retrieve context
        context, sources = self._build_context(query, top_k=top_k)

        # Step 2: Build prompt
        system_prompt, user_prompt = self._build_prompt(
            query, context, system_type, conversation_history
        )

        # Step 3: Estimate input tokens
        input_tokens = estimate_tokens(system_prompt + user_prompt)

        # Step 4: Generate response
        llm = get_llm_provider(provider)
        response = await llm.generate(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        )

        # Step 5: Estimate output tokens and cost
        output_tokens = estimate_tokens(response)
        cost = llm.estimate_cost(input_tokens, output_tokens)

        return {
            "response": response,
            "sources": [
                {"chunk": s["chunk"][:200] + "...", "score": s["score"]}
                for s in sources[:5]
            ],
            "metadata": {
                "provider": llm.provider_name,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_cost_usd": round(cost, 6),
                "chunks_retrieved": len(sources),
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
        Streaming RAG pipeline: retrieve → prompt → stream generate.
        Yields text chunks as they arrive from the LLM.
        """
        # Retrieve context
        context, sources = self._build_context(query, top_k=top_k)

        # Build prompt
        system_prompt, user_prompt = self._build_prompt(
            query, context, system_type, conversation_history
        )

        # Stream response
        llm = get_llm_provider(provider)
        async for chunk in llm.generate_stream(
            prompt=user_prompt,
            system_prompt=system_prompt,
            temperature=temperature,
        ):
            yield chunk
