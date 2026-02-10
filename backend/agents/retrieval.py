"""
Retrieval Agent
===============
Responsible for fetching relevant sales data based on query parameters.
Supports:
- Direct DataFrame filtering based on extracted parameters
- Hybrid search (BM25 + FAISS) for semantic retrieval
- Schema-aware data access
"""

import logging
from typing import Optional

import pandas as pd

from search.hybrid import HybridSearchEngine
from utils.helpers import parse_time_period

logger = logging.getLogger(__name__)


class RetrievalAgent:
    """
    Retrieves relevant sales data using structured filters and/or hybrid search.
    """

    def __init__(
        self,
        df: pd.DataFrame,
        search_engine: Optional[HybridSearchEngine] = None,
    ):
        self.df = df
        self.search_engine = search_engine

    def retrieve(
        self,
        parameters: dict,
        query: str = "",
        use_search: bool = True,
        top_k: int = 8,
    ) -> dict:
        """
        Retrieve data based on intent parameters.

        Args:
            parameters: Structured parameters from CoordinatorAgent.
            query: Original query string for hybrid search.
            use_search: Whether to also use hybrid search.
            top_k: Number of search results.

        Returns:
            Dict with filtered_data (DataFrame), search_results, and metadata.
        """
        result = {
            "filtered_data": None,
            "search_results": [],
            "filters_applied": {},
            "row_count": 0,
        }

        # --- Direct DataFrame filtering ---
        filtered_df = self._apply_filters(parameters)
        result["filtered_data"] = filtered_df
        result["row_count"] = len(filtered_df)
        result["filters_applied"] = self._describe_filters(parameters)

        # --- Hybrid search for context ---
        if use_search and self.search_engine and self.search_engine.is_built and query:
            search_results = self.search_engine.search(query, top_k=top_k)
            result["search_results"] = search_results

        return result

    def _apply_filters(self, parameters: dict) -> pd.DataFrame:
        """Apply extracted filters to the DataFrame."""
        df = self.df.copy()
        filters = parameters.get("filters", {})
        time_period = parameters.get("time_period", {})

        # Category filter
        if filters.get("category"):
            cat = filters["category"]
            mask = df["category"].str.lower() == cat.lower()
            if mask.any():
                df = df[mask]

        # Region filter
        if filters.get("region"):
            region = filters["region"]
            mask = df["region"].str.lower() == region.lower()
            if mask.any():
                df = df[mask]

        # Channel filter
        if filters.get("channel"):
            channel = filters["channel"]
            mask = df["channel"].str.lower() == channel.lower()
            if mask.any():
                df = df[mask]

        # Product filter
        if filters.get("product"):
            product = filters["product"]
            mask = df["product_name"].str.lower().str.contains(product.lower())
            if mask.any():
                df = df[mask]

        # Customer segment filter
        if filters.get("customer_segment"):
            seg = filters["customer_segment"]
            mask = df["customer_segment"].str.lower() == seg.lower()
            if mask.any():
                df = df[mask]

        # Time period filter
        if time_period and time_period.get("type"):
            df = self._apply_time_filter(df, time_period)

        return df

    def _apply_time_filter(self, df: pd.DataFrame, time_period: dict) -> pd.DataFrame:
        """Apply time-based filters."""
        tp_type = time_period.get("type")
        tp_value = time_period.get("value", "")

        if "date" not in df.columns:
            return df

        if tp_type == "quarter" and tp_value:
            q_num = int(tp_value.replace("Q", "").replace("q", ""))
            if "quarter" in df.columns:
                df = df[df["quarter"] == q_num]

        elif tp_type == "month" and tp_value:
            parsed = parse_time_period(tp_value)
            if parsed.get("months"):
                if "month" in df.columns:
                    df = df[df["month"].isin(parsed["months"])]
                if parsed.get("year") and "year" in df.columns:
                    df = df[df["year"] == parsed["year"]]

        elif tp_type == "year" and tp_value:
            try:
                year = int(tp_value)
                if "year" in df.columns:
                    df = df[df["year"] == year]
            except (ValueError, TypeError):
                pass

        return df

    def _describe_filters(self, parameters: dict) -> dict:
        """Create human-readable description of applied filters."""
        desc = {}
        filters = parameters.get("filters", {})
        time_period = parameters.get("time_period", {})

        for key, val in filters.items():
            if val:
                desc[key] = val

        if time_period and time_period.get("type"):
            desc["time_period"] = time_period.get("value", time_period["type"])

        return desc

    def get_data_summary(self, df: Optional[pd.DataFrame] = None) -> str:
        """Generate a text summary of the data for LLM context."""
        data = df if df is not None else self.df

        summary_parts = [
            f"Data contains {len(data)} records.",
        ]

        if "revenue" in data.columns:
            summary_parts.append(
                f"Total Revenue: ${data['revenue'].sum():,.2f}"
            )
            summary_parts.append(
                f"Average Revenue per order: ${data['revenue'].mean():,.2f}"
            )

        if "profit" in data.columns:
            summary_parts.append(
                f"Total Profit: ${data['profit'].sum():,.2f}"
            )

        if "quantity" in data.columns:
            summary_parts.append(
                f"Total Units Sold: {data['quantity'].sum():,}"
            )

        if "category" in data.columns:
            rev_by_cat = data.groupby("category")["revenue"].sum().sort_values(ascending=False)
            summary_parts.append(
                "Revenue by Category: " + ", ".join(
                    f"{cat}: ${rev:,.2f}" for cat, rev in rev_by_cat.items()
                )
            )

        if "region" in data.columns:
            rev_by_region = data.groupby("region")["revenue"].sum().sort_values(ascending=False)
            summary_parts.append(
                "Revenue by Region: " + ", ".join(
                    f"{r}: ${rev:,.2f}" for r, rev in rev_by_region.items()
                )
            )

        return "\n".join(summary_parts)
