"""
Analytics Agent
===============
Performs calculations, aggregations, and analytical operations on sales data.
Capabilities:
- Revenue / profit / quantity aggregations by any dimension
- Growth calculations (MoM, QoQ, YoY)
- Top/bottom N analysis
- Period comparisons
- Statistical summaries
- KPI computation
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

from utils.helpers import safe_divide, format_currency, format_percentage

logger = logging.getLogger(__name__)


class AnalyticsAgent:
    """Performs analytical computations on sales data."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ------------------------------------------------------------------
    # KPI Computation
    # ------------------------------------------------------------------

    def compute_kpis(self, df: Optional[pd.DataFrame] = None) -> dict:
        """Compute key performance indicators."""
        data = df if df is not None else self.df

        total_revenue = float(data["revenue"].sum()) if "revenue" in data.columns else 0
        total_profit = float(data["profit"].sum()) if "profit" in data.columns else 0
        total_orders = int(data["order_id"].nunique()) if "order_id" in data.columns else len(data)
        total_units = int(data["quantity"].sum()) if "quantity" in data.columns else 0
        avg_order_value = safe_divide(total_revenue, total_orders)

        # Top product by revenue
        top_product = "N/A"
        if "product_name" in data.columns and "revenue" in data.columns:
            top_product = data.groupby("product_name")["revenue"].sum().idxmax()

        # Top region by revenue
        top_region = "N/A"
        if "region" in data.columns and "revenue" in data.columns:
            top_region = data.groupby("region")["revenue"].sum().idxmax()

        # Top category
        top_category = "N/A"
        if "category" in data.columns and "revenue" in data.columns:
            top_category = data.groupby("category")["revenue"].sum().idxmax()

        # Growth rate (MoM for latest complete month)
        growth_rate = self._compute_latest_mom_growth(data)

        # Profit margin
        profit_margin = safe_divide(total_profit, total_revenue) * 100

        return {
            "total_revenue": round(total_revenue, 2),
            "total_profit": round(total_profit, 2),
            "total_orders": total_orders,
            "total_units": total_units,
            "avg_order_value": round(avg_order_value, 2),
            "top_product": top_product,
            "top_region": top_region,
            "top_category": top_category,
            "growth_rate": round(growth_rate, 2),
            "profit_margin": round(profit_margin, 2),
        }

    # ------------------------------------------------------------------
    # Revenue by dimension
    # ------------------------------------------------------------------

    def revenue_by_dimension(
        self,
        dimension: str,
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> list[dict]:
        """Aggregate a metric by a given dimension."""
        data = df if df is not None else self.df

        if dimension not in data.columns or metric not in data.columns:
            return []

        grouped = (
            data.groupby(dimension)[metric]
            .agg(["sum", "mean", "count"])
            .reset_index()
        )
        grouped.columns = [dimension, "total", "average", "count"]
        grouped = grouped.sort_values("total", ascending=False)

        total = grouped["total"].sum()
        result = []
        for _, row in grouped.iterrows():
            result.append({
                "name": str(row[dimension]),
                "total": round(float(row["total"]), 2),
                "average": round(float(row["average"]), 2),
                "count": int(row["count"]),
                "percentage": round(safe_divide(float(row["total"]), total) * 100, 2),
            })

        return result

    # ------------------------------------------------------------------
    # Revenue over time
    # ------------------------------------------------------------------

    def revenue_over_time(
        self,
        period: str = "month",
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> list[dict]:
        """Compute metric over time periods."""
        data = df if df is not None else self.df

        if "date" not in data.columns or metric not in data.columns:
            return []

        data = data.copy()

        if period == "month":
            data["_period"] = data["date"].dt.to_period("M").astype(str)
        elif period == "quarter":
            data["_period"] = data["date"].dt.to_period("Q").astype(str)
        elif period == "week":
            data["_period"] = data["date"].dt.to_period("W").astype(str)
        elif period == "day":
            data["_period"] = data["date"].dt.strftime("%Y-%m-%d")
        else:
            data["_period"] = data["date"].dt.to_period("M").astype(str)

        grouped = (
            data.groupby("_period")
            .agg({metric: "sum", "order_id": "nunique", "quantity": "sum"})
            .reset_index()
        )
        grouped.columns = ["period", "total", "orders", "units"]
        grouped = grouped.sort_values("period")

        result = []
        prev_total = None
        for _, row in grouped.iterrows():
            entry = {
                "period": row["period"],
                "total": round(float(row["total"]), 2),
                "orders": int(row["orders"]),
                "units": int(row["units"]),
            }
            if prev_total is not None and prev_total > 0:
                change = ((row["total"] - prev_total) / prev_total) * 100
                entry["growth"] = round(change, 2)
            else:
                entry["growth"] = 0.0
            prev_total = row["total"]
            result.append(entry)

        return result

    # ------------------------------------------------------------------
    # Growth calculations
    # ------------------------------------------------------------------

    def compute_growth(
        self,
        growth_type: str = "MoM",
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> list[dict]:
        """
        Compute growth rates.

        Args:
            growth_type: 'MoM' (month), 'QoQ' (quarter), 'YoY' (year).
            metric: Column to measure.
        """
        data = df if df is not None else self.df

        if "date" not in data.columns or metric not in data.columns:
            return []

        data = data.copy()

        period_map = {"MoM": "M", "QoQ": "Q", "YoY": "Y"}
        period = period_map.get(growth_type, "M")

        data["_period"] = data["date"].dt.to_period(period).astype(str)
        grouped = data.groupby("_period")[metric].sum().reset_index()
        grouped.columns = ["period", "value"]
        grouped = grouped.sort_values("period")

        result = []
        for i, row in grouped.iterrows():
            entry = {
                "period": row["period"],
                "value": round(float(row["value"]), 2),
                "growth": 0.0,
                "growth_type": growth_type,
            }
            if i > 0:
                prev = grouped.iloc[i - 1]["value"]
                if prev > 0:
                    entry["growth"] = round(
                        ((row["value"] - prev) / prev) * 100, 2
                    )
            result.append(entry)

        return result

    # ------------------------------------------------------------------
    # Top / Bottom N analysis
    # ------------------------------------------------------------------

    def top_bottom_analysis(
        self,
        dimension: str = "product_name",
        metric: str = "revenue",
        n: int = 5,
        sort: str = "top",
        df: Optional[pd.DataFrame] = None,
    ) -> list[dict]:
        """Get top or bottom N by a metric."""
        data = df if df is not None else self.df

        if dimension not in data.columns or metric not in data.columns:
            return []

        grouped = data.groupby(dimension)[metric].sum().reset_index()
        grouped.columns = [dimension, "total"]

        ascending = sort == "bottom"
        grouped = grouped.sort_values("total", ascending=ascending).head(n)

        total_overall = data[metric].sum()
        return [
            {
                "name": str(row[dimension]),
                "total": round(float(row["total"]), 2),
                "percentage": round(
                    safe_divide(float(row["total"]), total_overall) * 100, 2
                ),
            }
            for _, row in grouped.iterrows()
        ]

    # ------------------------------------------------------------------
    # Period comparison
    # ------------------------------------------------------------------

    def compare_periods(
        self,
        period1_label: str,
        period2_label: str,
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """
        Compare two time periods.
        Labels can be quarter names like 'Q1', 'Q2' or month names.
        """
        data = df if df is not None else self.df

        if "date" not in data.columns:
            return {"error": "No date column found"}

        data = data.copy()

        # Try quarter comparison
        q_map = {"Q1": 1, "Q2": 2, "Q3": 3, "Q4": 4}
        if period1_label.upper() in q_map and period2_label.upper() in q_map:
            p1_data = data[data["quarter"] == q_map[period1_label.upper()]]
            p2_data = data[data["quarter"] == q_map[period2_label.upper()]]
        else:
            # Try month comparison
            month_map = {
                "january": 1, "february": 2, "march": 3, "april": 4,
                "may": 5, "june": 6, "july": 7, "august": 8,
                "september": 9, "october": 10, "november": 11, "december": 12,
            }
            m1 = month_map.get(period1_label.lower())
            m2 = month_map.get(period2_label.lower())
            if m1 and m2:
                p1_data = data[data["month"] == m1]
                p2_data = data[data["month"] == m2]
            else:
                return {"error": f"Could not parse periods: {period1_label}, {period2_label}"}

        p1_val = p1_data[metric].sum() if metric in p1_data.columns else 0
        p2_val = p2_data[metric].sum() if metric in p2_data.columns else 0
        change = safe_divide(p2_val - p1_val, p1_val) * 100

        return {
            "period1": {"label": period1_label, "value": round(float(p1_val), 2)},
            "period2": {"label": period2_label, "value": round(float(p2_val), 2)},
            "absolute_change": round(float(p2_val - p1_val), 2),
            "percentage_change": round(change, 2),
            "metric": metric,
        }

    # ------------------------------------------------------------------
    # Charts data (for frontend)
    # ------------------------------------------------------------------

    def get_charts_data(self, df: Optional[pd.DataFrame] = None) -> dict:
        """Get all chart-ready data for the analytics dashboard."""
        data = df if df is not None else self.df

        return {
            "revenue_by_month": self.revenue_over_time("month", "revenue", data),
            "revenue_by_category": self.revenue_by_dimension("category", "revenue", data),
            "revenue_by_region": self.revenue_by_dimension("region", "revenue", data),
            "revenue_by_channel": self.revenue_by_dimension("channel", "revenue", data),
            "top_products": self.top_bottom_analysis("product_name", "revenue", 10, "top", data),
            "bottom_products": self.top_bottom_analysis("product_name", "revenue", 5, "bottom", data),
            "mom_growth": self.compute_growth("MoM", "revenue", data),
            "qoq_growth": self.compute_growth("QoQ", "revenue", data),
            "profit_by_category": self.revenue_by_dimension("category", "profit", data),
        }

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _compute_latest_mom_growth(self, data: pd.DataFrame) -> float:
        """Compute month-over-month growth for the latest complete month."""
        if "date" not in data.columns or "revenue" not in data.columns:
            return 0.0

        monthly = data.groupby(data["date"].dt.to_period("M"))["revenue"].sum()
        if len(monthly) < 2:
            return 0.0

        monthly = monthly.sort_index()
        latest = monthly.iloc[-1]
        previous = monthly.iloc[-2]

        return safe_divide(latest - previous, previous) * 100

    def format_analytics_result(self, result: list[dict], title: str = "") -> str:
        """Format analytics result as readable text."""
        if not result:
            return "No data available."

        lines = []
        if title:
            lines.append(f"**{title}**\n")

        for item in result:
            name = item.get("name", item.get("period", ""))
            total = item.get("total", item.get("value", 0))
            pct = item.get("percentage", "")
            growth = item.get("growth", "")

            line = f"- {name}: {format_currency(total)}"
            if pct:
                line += f" ({pct}%)"
            if growth:
                line += f" | Growth: {format_percentage(growth)}"
            lines.append(line)

        return "\n".join(lines)
