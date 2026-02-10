"""
Coordinator Agent
=================
Central routing agent that:
1. Classifies user intent (Q&A, analytics, anomaly, summary, report)
2. Extracts structured parameters (metric, dimension, filter, time)
3. Routes to the appropriate specialist agent(s)
4. Orchestrates multi-agent workflows for complex queries
"""

import json
import logging
from typing import Optional

from llm.provider import get_llm_provider

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Intent classification prompt
# ---------------------------------------------------------------------------

INTENT_CLASSIFICATION_PROMPT = """You are an intent classifier for a sales intelligence system.
Analyze the user's query and return a JSON object with the following structure:

{{
  "intent": "<one of: chat_qa, analytics, anomaly, summary, report, data_query, forecast, segmentation, comparison>",
  "sub_intents": ["<list of secondary intents if query is multi-faceted>"],
  "parameters": {{
    "metric": "<revenue|profit|quantity|orders|avg_order_value|growth|cost|null>",
    "dimensions": ["<product|category|region|channel|customer_segment|time|null>"],
    "filters": {{
      "category": "<category name or null>",
      "region": "<region name or null>",
      "channel": "<channel name or null>",
      "product": "<product name or null>",
      "customer_segment": "<segment or null>"
    }},
    "time_period": {{
      "type": "<month|quarter|year|week|comparison|null>",
      "value": "<e.g., 'March', 'Q2', '2025', 'last month', null>",
      "comparison": "<e.g., 'Q1 vs Q2', 'MoM', 'YoY', null>"
    }},
    "aggregation": "<sum|avg|count|min|max|null>",
    "sort": "<top|bottom|null>",
    "limit": <number or null>
  }},
  "confidence": <0.0 to 1.0>,
  "reasoning": "<brief explanation of classification>"
}}

INTENT DEFINITIONS:
- chat_qa: Simple factual question about sales data (e.g., "What was total revenue?")
- analytics: Requires aggregation, grouping, or calculation (e.g., "Revenue by region for Q2")
- anomaly: Question about unusual patterns, drops, spikes (e.g., "Why did sales drop?")
- summary: Request for a summary or overview (e.g., "Summarize last month's performance")
- report: Request for a formal report (e.g., "Generate monthly executive report")
- data_query: Request to see raw data or data preview
- forecast: Request for future predictions or projections (e.g., "What will revenue be next quarter?")
- segmentation: Request for customer/product/regional segmentation analysis (e.g., "Profile customer segments")
- comparison: Request to compare entities or periods (e.g., "Compare electronics vs clothing")

IMPORTANT: Return ONLY valid JSON, no other text.

User query: "{query}"
"""


class CoordinatorAgent:
    """
    Central coordinator that classifies intent and routes to specialist agents.
    """

    def __init__(self):
        self._intent_cache: dict[str, dict] = {}

    async def classify_intent(
        self,
        query: str,
        provider: Optional[str] = None,
    ) -> dict:
        """
        Classify the user's intent and extract structured parameters.

        Args:
            query: User's natural language query.
            provider: LLM provider to use.

        Returns:
            Dict with intent, parameters, confidence, and reasoning.
        """
        # Check cache first
        cache_key = query.strip().lower()
        if cache_key in self._intent_cache:
            return self._intent_cache[cache_key]

        # Use LLM for classification
        try:
            llm = get_llm_provider(provider)
            prompt = INTENT_CLASSIFICATION_PROMPT.format(query=query)

            response = await llm.generate(
                prompt=prompt,
                system_prompt="You are a precise JSON-output intent classifier. Return only valid JSON.",
                temperature=0.1,
                max_tokens=512,
            )

            # Parse JSON response
            result = self._parse_intent_response(response, query)
            self._intent_cache[cache_key] = result
            return result

        except Exception as e:
            logger.error(f"Intent classification failed: {e}")
            # Fallback to rule-based classification
            return self._rule_based_classify(query)

    def _parse_intent_response(self, response: str, query: str) -> dict:
        """Parse LLM response into structured intent dict."""
        try:
            # Try to extract JSON from response
            text = response.strip()
            # Handle markdown code blocks
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()

            result = json.loads(text)

            # Validate required fields
            if "intent" not in result:
                result["intent"] = "chat_qa"
            if "parameters" not in result:
                result["parameters"] = {}
            if "confidence" not in result:
                result["confidence"] = 0.7

            return result

        except (json.JSONDecodeError, IndexError) as e:
            logger.warning(f"Failed to parse intent JSON: {e}, falling back to rule-based")
            return self._rule_based_classify(query)

    def _rule_based_classify(self, query: str) -> dict:
        """Fallback rule-based intent classification."""
        q = query.lower().strip()

        intent = "chat_qa"
        confidence = 0.6

        # Anomaly detection keywords
        anomaly_keywords = [
            "drop", "spike", "unusual", "anomaly", "decline", "surge",
            "unexpected", "why did", "sudden", "abnormal", "issue",
            "problem", "fell", "crashed", "skyrocketed",
        ]
        if any(kw in q for kw in anomaly_keywords):
            intent = "anomaly"
            confidence = 0.7

        # Report keywords
        report_keywords = [
            "report", "executive summary", "executive report",
            "monthly report", "weekly report", "daily report",
            "generate report", "create report",
        ]
        if any(kw in q for kw in report_keywords):
            intent = "report"
            confidence = 0.8

        # Summary keywords
        summary_keywords = [
            "summarize", "summary", "overview", "brief",
            "key highlights", "performance overview",
        ]
        if any(kw in q for kw in summary_keywords):
            intent = "summary"
            confidence = 0.75

        # Analytics keywords
        analytics_keywords = [
            "by region", "by category", "by product", "by channel",
            "compare", "vs", "versus", "growth", "trend",
            "top", "bottom", "best", "worst", "highest", "lowest",
            "breakdown", "distribution", "month over month", "mom",
            "quarter over quarter", "qoq", "year over year", "yoy",
            "group by", "aggregate", "show me",
        ]
        if any(kw in q for kw in analytics_keywords):
            intent = "analytics"
            confidence = 0.7

        # Forecast keywords
        forecast_keywords = [
            "forecast", "predict", "projection", "next month",
            "next quarter", "future", "expected", "will be",
            "estimate", "trending", "outlook", "extrapolate",
        ]
        if any(kw in q for kw in forecast_keywords):
            intent = "forecast"
            confidence = 0.75

        # Segmentation keywords
        segmentation_keywords = [
            "segment", "segmentation", "profile", "cluster",
            "customer type", "abc analysis", "pareto",
            "tier", "classify", "classification", "group",
            "customer segment", "product tier",
        ]
        if any(kw in q for kw in segmentation_keywords):
            intent = "segmentation"
            confidence = 0.75

        # Comparison keywords (check after analytics to override)
        comparison_keywords = [
            "compare", "vs", "versus", "head to head",
            "difference between", "which is better",
            "outperform", "against",
        ]
        if any(kw in q for kw in comparison_keywords):
            intent = "comparison"
            confidence = 0.75

        # Extract basic parameters
        parameters = self._extract_basic_params(q)

        return {
            "intent": intent,
            "sub_intents": [],
            "parameters": parameters,
            "confidence": confidence,
            "reasoning": f"Rule-based classification: matched '{intent}' pattern",
        }

    def _extract_basic_params(self, query: str) -> dict:
        """Extract basic parameters using pattern matching."""
        params = {
            "metric": None,
            "dimensions": [],
            "filters": {},
            "time_period": {"type": None, "value": None, "comparison": None},
            "aggregation": None,
            "sort": None,
            "limit": None,
        }

        # Metric detection
        if any(w in query for w in ["revenue", "sales", "income"]):
            params["metric"] = "revenue"
        elif any(w in query for w in ["profit", "margin"]):
            params["metric"] = "profit"
        elif any(w in query for w in ["quantity", "units", "volume"]):
            params["metric"] = "quantity"
        elif any(w in query for w in ["order", "orders"]):
            params["metric"] = "orders"
        elif any(w in query for w in ["cost", "expense"]):
            params["metric"] = "cost"

        # Dimension detection
        if "region" in query:
            params["dimensions"].append("region")
        if "category" in query or "categories" in query:
            params["dimensions"].append("category")
        if "product" in query:
            params["dimensions"].append("product")
        if "channel" in query:
            params["dimensions"].append("channel")

        # Filter detection
        regions = ["north", "south", "east", "west"]
        for r in regions:
            if r in query:
                params["filters"]["region"] = r.capitalize()

        categories = ["electronics", "clothing", "home", "sports", "books"]
        for c in categories:
            if c in query:
                params["filters"]["category"] = c.capitalize()
                if c == "home":
                    params["filters"]["category"] = "Home & Kitchen"

        # Time detection
        quarters = {"q1": "Q1", "q2": "Q2", "q3": "Q3", "q4": "Q4"}
        for qk, qv in quarters.items():
            if qk in query:
                params["time_period"]["type"] = "quarter"
                params["time_period"]["value"] = qv

        if "last month" in query:
            params["time_period"]["type"] = "month"
            params["time_period"]["value"] = "last month"

        # Comparison
        if " vs " in query or "versus" in query or "compare" in query:
            params["time_period"]["comparison"] = "comparison"

        # Sort
        if any(w in query for w in ["top", "best", "highest"]):
            params["sort"] = "top"
        elif any(w in query for w in ["bottom", "worst", "lowest"]):
            params["sort"] = "bottom"

        return params

    def determine_agents(self, intent_result: dict) -> list[str]:
        """
        Determine which agents need to be involved based on classified intent.

        Returns list of agent names in execution order.
        """
        intent = intent_result.get("intent", "chat_qa")
        sub_intents = intent_result.get("sub_intents", [])

        agent_map = {
            "chat_qa": ["retrieval", "summary"],
            "analytics": ["retrieval", "analytics", "summary"],
            "anomaly": ["retrieval", "analytics", "anomaly", "summary"],
            "summary": ["retrieval", "analytics", "summary"],
            "report": ["retrieval", "analytics", "anomaly", "report"],
            "data_query": ["retrieval"],
            "forecast": ["retrieval", "analytics", "forecasting", "summary"],
            "segmentation": ["retrieval", "segmentation", "summary"],
            "comparison": ["retrieval", "analytics", "comparison", "summary"],
        }

        agents = agent_map.get(intent, ["retrieval", "summary"])

        # Add agents for sub-intents
        for si in sub_intents:
            extra = agent_map.get(si, [])
            for a in extra:
                if a not in agents:
                    agents.append(a)

        return agents
