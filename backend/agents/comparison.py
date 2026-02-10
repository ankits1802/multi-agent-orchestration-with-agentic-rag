"""
Comparison Agent
================
Performs period-over-period and entity-vs-entity comparisons.
Capabilities:
- Period comparisons (month vs month, quarter vs quarter)
- Product head-to-head comparison
- Region vs region analysis
- Channel performance comparison
- Multi-metric comparison tables
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

from utils.helpers import safe_divide, format_currency, format_percentage

logger = logging.getLogger(__name__)


class ComparisonAgent:
    """Performs structured comparisons across multiple dimensions."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ------------------------------------------------------------------
    # Period Comparison
    # ------------------------------------------------------------------

    def compare_periods(
        self,
        period1: str,
        period2: str,
        metrics: Optional[list[str]] = None,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """
        Compare two time periods across multiple metrics.

        Args:
            period1, period2: 'Q1','Q2' or 'January','March' etc.
            metrics: List of metric columns to compare.
        """
        data = df if df is not None else self.df

        if "date" not in data.columns:
            return {"error": "No date column"}

        if metrics is None:
            metrics = [c for c in ["revenue", "profit", "quantity"] if c in data.columns]

        data = data.copy()

        # Parse periods
        p1_data, p2_data = self._split_by_period(data, period1, period2)
        if p1_data is None:
            return {"error": f"Could not parse periods: {period1}, {period2}"}

        comparisons = []
        for metric in metrics:
            if metric not in data.columns:
                continue
            v1 = float(p1_data[metric].sum())
            v2 = float(p2_data[metric].sum())
            change = safe_divide(v2 - v1, v1) * 100

            comparisons.append({
                "metric": metric,
                "period1_value": round(v1, 2),
                "period2_value": round(v2, 2),
                "absolute_change": round(v2 - v1, 2),
                "pct_change": round(change, 2),
                "direction": "up" if change > 0 else "down" if change < 0 else "flat",
            })

        # Dimensional breakdown
        breakdowns = {}
        for dim in ["category", "region", "channel"]:
            if dim in data.columns:
                bd = []
                for name in data[dim].unique():
                    d1 = p1_data[p1_data[dim] == name]
                    d2 = p2_data[p2_data[dim] == name]
                    rev1 = float(d1["revenue"].sum()) if "revenue" in d1.columns else 0
                    rev2 = float(d2["revenue"].sum()) if "revenue" in d2.columns else 0
                    bd.append({
                        "name": str(name),
                        "period1": round(rev1, 2),
                        "period2": round(rev2, 2),
                        "change_pct": round(safe_divide(rev2 - rev1, rev1) * 100, 2),
                    })
                bd.sort(key=lambda x: abs(x["change_pct"]), reverse=True)
                breakdowns[dim] = bd

        return {
            "period1": period1,
            "period2": period2,
            "comparisons": comparisons,
            "breakdowns": breakdowns,
            "records_p1": len(p1_data),
            "records_p2": len(p2_data),
        }

    # ------------------------------------------------------------------
    # Entity Comparison (products, regions, channels)
    # ------------------------------------------------------------------

    def compare_entities(
        self,
        dimension: str,
        entity1: str,
        entity2: str,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Compare two entities (e.g., two products, two regions)."""
        data = df if df is not None else self.df

        if dimension not in data.columns:
            return {"error": f"Column '{dimension}' not found"}

        e1_data = data[data[dimension].str.lower() == entity1.lower()]
        e2_data = data[data[dimension].str.lower() == entity2.lower()]

        if e1_data.empty and e2_data.empty:
            return {"error": f"Neither '{entity1}' nor '{entity2}' found in '{dimension}'"}

        metrics = [c for c in ["revenue", "profit", "quantity"] if c in data.columns]
        comparisons = []

        for metric in metrics:
            v1 = float(e1_data[metric].sum())
            v2 = float(e2_data[metric].sum())
            comparisons.append({
                "metric": metric,
                "entity1_value": round(v1, 2),
                "entity2_value": round(v2, 2),
                "difference": round(v2 - v1, 2),
                "pct_difference": round(safe_divide(v2 - v1, v1) * 100, 2) if v1 != 0 else None,
                "winner": entity1 if v1 > v2 else entity2 if v2 > v1 else "tie",
            })

        # Orders
        o1 = int(e1_data["order_id"].nunique()) if "order_id" in e1_data.columns else len(e1_data)
        o2 = int(e2_data["order_id"].nunique()) if "order_id" in e2_data.columns else len(e2_data)

        return {
            "dimension": dimension,
            "entity1": entity1,
            "entity2": entity2,
            "comparisons": comparisons,
            "orders": {"entity1": o1, "entity2": o2},
            "avg_order_value": {
                "entity1": round(safe_divide(float(e1_data["revenue"].sum()) if "revenue" in e1_data.columns else 0, o1), 2),
                "entity2": round(safe_divide(float(e2_data["revenue"].sum()) if "revenue" in e2_data.columns else 0, o2), 2),
            },
        }

    # ------------------------------------------------------------------
    # Ranking Comparison
    # ------------------------------------------------------------------

    def rank_entities(
        self,
        dimension: str,
        metric: str = "revenue",
        top_n: int = 10,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Rank entities by a metric with additional context."""
        data = df if df is not None else self.df

        if dimension not in data.columns or metric not in data.columns:
            return {"error": f"Column '{dimension}' or '{metric}' not found"}

        grouped = data.groupby(dimension).agg(
            total=(metric, "sum"),
            count=("order_id", "nunique") if "order_id" in data.columns else (metric, "count"),
        ).reset_index()

        grouped = grouped.sort_values("total", ascending=False).head(top_n)
        total_all = data[metric].sum()

        rankings = []
        for i, (_, row) in enumerate(grouped.iterrows()):
            rankings.append({
                "rank": i + 1,
                "name": str(row[dimension]),
                "value": round(float(row["total"]), 2),
                "share_pct": round(safe_divide(float(row["total"]), total_all) * 100, 2),
                "count": int(row["count"]),
            })

        return {
            "dimension": dimension,
            "metric": metric,
            "rankings": rankings,
            "total_entities": int(data[dimension].nunique()),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _split_by_period(self, data, period1, period2):
        """Split data into two period subsets."""
        q_map = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}

        p1u = period1.upper().strip()
        p2u = period2.upper().strip()

        if p1u in q_map and p2u in q_map:
            if "quarter" in data.columns:
                return (
                    data[data["quarter"] == q_map[p1u]],
                    data[data["quarter"] == q_map[p2u]],
                )
            elif "date" in data.columns:
                return (
                    data[data["date"].dt.quarter == q_map[p1u]],
                    data[data["date"].dt.quarter == q_map[p2u]],
                )

        month_map = {
            "january": 1, "february": 2, "march": 3, "april": 4,
            "may": 5, "june": 6, "july": 7, "august": 8,
            "september": 9, "october": 10, "november": 11, "december": 12,
        }
        m1 = month_map.get(period1.lower().strip())
        m2 = month_map.get(period2.lower().strip())

        if m1 and m2:
            if "month" in data.columns:
                return data[data["month"] == m1], data[data["month"] == m2]
            elif "date" in data.columns:
                return (
                    data[data["date"].dt.month == m1],
                    data[data["date"].dt.month == m2],
                )

        return None, None

    # ------------------------------------------------------------------
    # Format for chat
    # ------------------------------------------------------------------

    def format_comparison(self, result: dict) -> str:
        """Format comparison result as readable text."""
        if "error" in result:
            return f"Comparison error: {result['error']}"

        lines = []

        if "period1" in result and "period2" in result:
            lines.append(f"## {result['period1']} vs {result['period2']} Comparison\n")
            lines.append("| Metric | {} | {} | Change |".format(result["period1"], result["period2"]))
            lines.append("|--------|---------|---------|--------|")
            for c in result.get("comparisons", []):
                arrow = "↑" if c["direction"] == "up" else "↓" if c["direction"] == "down" else "→"
                lines.append(
                    f"| {c['metric'].title()} | {format_currency(c['period1_value'])} "
                    f"| {format_currency(c['period2_value'])} | {arrow} {c['pct_change']:+.1f}% |"
                )

        elif "entity1" in result and "entity2" in result:
            lines.append(f"## {result['entity1']} vs {result['entity2']}\n")
            for c in result.get("comparisons", []):
                lines.append(f"**{c['metric'].title()}**")
                lines.append(f"- {result['entity1']}: {format_currency(c['entity1_value'])}")
                lines.append(f"- {result['entity2']}: {format_currency(c['entity2_value'])}")
                lines.append(f"- Winner: **{c['winner']}** ({c.get('pct_difference', 0):+.1f}%)\n")

        elif "rankings" in result:
            lines.append(f"## {result['dimension'].title()} Rankings by {result['metric'].title()}\n")
            lines.append("| Rank | Name | Value | Share |")
            lines.append("|------|------|-------|-------|")
            for r in result["rankings"]:
                lines.append(f"| #{r['rank']} | {r['name']} | {format_currency(r['value'])} | {r['share_pct']}% |")

        return "\n".join(lines)
