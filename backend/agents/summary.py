"""
Summary Agent
=============
Generates natural language summaries and explanations using LLM.
Supports:
- Answering sales Q&A with data context
- Generating conversational explanations
- Multi-turn conversation with context memory
- Guardrails against hallucination
"""

import logging
from typing import Optional

from llm.provider import get_llm_provider
from utils.helpers import estimate_tokens

logger = logging.getLogger(__name__)

SUMMARY_SYSTEM_PROMPT = """You are a senior Sales Analyst AI assistant. Your job is to provide
clear, accurate, and professional summaries of sales data.

RULES:
1. Use ONLY the provided data context — never invent numbers.
2. Structure your response with clear headings and bullet points.
3. Highlight key insights, trends, and notable changes.
4. Use precise numbers with appropriate units ($, %, units).
5. When comparing periods, always show both values and the change.
6. If data is insufficient, say so — do not guess.
7. Keep language executive-friendly: concise yet comprehensive.
8. End with 1-2 actionable recommendations when appropriate.
"""


class SummaryAgent:
    """
    Generates natural language summaries and answers using LLM.
    """

    def __init__(self):
        self._conversation_history: dict[str, list[dict]] = {}

    async def generate_summary(
        self,
        data_context: str,
        query: str,
        provider: Optional[str] = None,
        conversation_id: Optional[str] = None,
        temperature: float = 0.3,
    ) -> dict:
        """
        Generate a natural language summary/answer.

        Args:
            data_context: Pre-formatted data context (from retrieval + analytics).
            query: The user's question.
            provider: LLM provider to use.
            conversation_id: For multi-turn conversations.
            temperature: LLM temperature.

        Returns:
            Dict with response text, token counts, and cost estimate.
        """
        # Build conversation-aware prompt
        history = []
        if conversation_id and conversation_id in self._conversation_history:
            history = self._conversation_history[conversation_id][-6:]

        prompt_parts = []

        if history:
            prompt_parts.append("PREVIOUS CONVERSATION:")
            for msg in history:
                prompt_parts.append(f"  {msg['role'].upper()}: {msg['content'][:500]}")
            prompt_parts.append("")

        prompt_parts.append("DATA CONTEXT:")
        prompt_parts.append(data_context)
        prompt_parts.append("")
        prompt_parts.append(f"USER QUESTION: {query}")
        prompt_parts.append("")
        prompt_parts.append(
            "Provide a comprehensive, data-backed answer. "
            "Be specific with numbers and include relevant comparisons."
        )

        full_prompt = "\n".join(prompt_parts)

        # Generate response
        llm = get_llm_provider(provider)
        input_tokens = estimate_tokens(SUMMARY_SYSTEM_PROMPT + full_prompt)

        response = await llm.generate(
            prompt=full_prompt,
            system_prompt=SUMMARY_SYSTEM_PROMPT,
            temperature=temperature,
        )

        output_tokens = estimate_tokens(response)
        cost = llm.estimate_cost(input_tokens, output_tokens)

        # Store in conversation history
        if conversation_id:
            if conversation_id not in self._conversation_history:
                self._conversation_history[conversation_id] = []
            self._conversation_history[conversation_id].append(
                {"role": "user", "content": query}
            )
            self._conversation_history[conversation_id].append(
                {"role": "assistant", "content": response}
            )
            # Keep only last 20 turns
            if len(self._conversation_history[conversation_id]) > 20:
                self._conversation_history[conversation_id] = \
                    self._conversation_history[conversation_id][-20:]

        return {
            "response": response,
            "metadata": {
                "provider": llm.provider_name,
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_cost_usd": round(cost, 6),
                "conversation_turns": len(
                    self._conversation_history.get(conversation_id, [])
                ) // 2,
            },
        }

    async def explain_anomaly(
        self,
        anomaly: dict,
        data_context: str,
        provider: Optional[str] = None,
    ) -> str:
        """Generate a detailed explanation for a detected anomaly."""
        prompt = f"""Analyze and explain this sales anomaly in detail:

ANOMALY:
- Type: {anomaly.get('type', 'unknown')}
- Severity: {anomaly.get('severity', 'unknown')}
- Dimension: {anomaly.get('dimension', 'unknown')}
- Period: {anomaly.get('period', 'unknown')}
- Value: {anomaly.get('value', 'N/A')}
- Change: {anomaly.get('change_pct', 'N/A')}%
- Initial explanation: {anomaly.get('explanation', 'None')}

SUPPORTING DATA:
{data_context}

Provide:
1. Root cause analysis (based on available data)
2. Impact assessment
3. Recommended actions
"""
        llm = get_llm_provider(provider)
        return await llm.generate(
            prompt=prompt,
            system_prompt=SUMMARY_SYSTEM_PROMPT,
            temperature=0.3,
        )

    def clear_conversation(self, conversation_id: str) -> None:
        """Clear conversation history for a given ID."""
        if conversation_id in self._conversation_history:
            del self._conversation_history[conversation_id]

    def get_conversation_history(self, conversation_id: str) -> list[dict]:
        """Get conversation history for a given ID."""
        return self._conversation_history.get(conversation_id, [])
