"""
Segmentation Agent
==================
Performs customer and product segmentation analysis.
Capabilities:
- Customer segment profiling (revenue, profit, order frequency)
- Product tier analysis (pareto / ABC classification)
- Regional performance clustering
- Channel effectiveness ranking
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

from utils.helpers import safe_divide, format_currency, format_percentage

logger = logging.getLogger(__name__)


class SegmentationAgent:
    """Analyzes data segments across multiple dimensions."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ------------------------------------------------------------------
    # Customer Segment Profiling
    # ------------------------------------------------------------------

    def customer_segment_profile(
        self,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Generate detailed profiling of customer segments."""
        data = df if df is not None else self.df

        if "customer_segment" not in data.columns:
            return {"error": "No customer_segment column"}

        segments = []
        total_rev = data["revenue"].sum() if "revenue" in data.columns else 1

        for seg_name, seg_data in data.groupby("customer_segment"):
            rev = float(seg_data["revenue"].sum()) if "revenue" in seg_data.columns else 0
            profit = float(seg_data["profit"].sum()) if "profit" in seg_data.columns else 0
            orders = int(seg_data["order_id"].nunique()) if "order_id" in seg_data.columns else len(seg_data)
            units = int(seg_data["quantity"].sum()) if "quantity" in seg_data.columns else 0
            avg_order = safe_divide(rev, orders)

            # Top category within segment
            top_cat = "N/A"
            if "category" in seg_data.columns and "revenue" in seg_data.columns:
                top_cat = seg_data.groupby("category")["revenue"].sum().idxmax()

            # Top region
            top_region = "N/A"
            if "region" in seg_data.columns and "revenue" in seg_data.columns:
                top_region = seg_data.groupby("region")["revenue"].sum().idxmax()

            segments.append({
                "segment": str(seg_name),
                "revenue": round(rev, 2),
                "profit": round(profit, 2),
                "profit_margin": round(safe_divide(profit, rev) * 100, 2),
                "orders": orders,
                "units": units,
                "avg_order_value": round(avg_order, 2),
                "revenue_share": round(safe_divide(rev, total_rev) * 100, 2),
                "top_category": top_cat,
                "top_region": top_region,
            })

        segments.sort(key=lambda x: x["revenue"], reverse=True)

        return {
            "segments": segments,
            "total_segments": len(segments),
            "highest_revenue_segment": segments[0]["segment"] if segments else "N/A",
            "highest_margin_segment": max(segments, key=lambda x: x["profit_margin"])["segment"] if segments else "N/A",
        }

    # ------------------------------------------------------------------
    # Product ABC / Pareto Analysis
    # ------------------------------------------------------------------

    def product_abc_analysis(
        self,
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """
        Classify products into A/B/C tiers (Pareto 80/20 rule).
        A = top products making 80% of revenue
        B = next 15%
        C = remaining 5%
        """
        data = df if df is not None else self.df

        if "product_name" not in data.columns or metric not in data.columns:
            return {"error": "Missing product_name or metric column"}

        prod_totals = data.groupby("product_name")[metric].sum().reset_index()
        prod_totals.columns = ["product", "value"]
        prod_totals = prod_totals.sort_values("value", ascending=False)

        total = prod_totals["value"].sum()
        prod_totals["cumulative_pct"] = prod_totals["value"].cumsum() / total * 100

        products = []
        for _, row in prod_totals.iterrows():
            cum = row["cumulative_pct"]
            if cum <= 80:
                tier = "A"
            elif cum <= 95:
                tier = "B"
            else:
                tier = "C"
            products.append({
                "product": row["product"],
                "value": round(float(row["value"]), 2),
                "share_pct": round(float(row["value"]) / total * 100, 2) if total > 0 else 0,
                "cumulative_pct": round(cum, 2),
                "tier": tier,
            })

        tier_counts = {"A": 0, "B": 0, "C": 0}
        for p in products:
            tier_counts[p["tier"]] += 1

        return {
            "metric": metric,
            "products": products,
            "tier_summary": tier_counts,
            "total_products": len(products),
            "top_product": products[0]["product"] if products else "N/A",
        }

    # ------------------------------------------------------------------
    # Regional Performance Clustering
    # ------------------------------------------------------------------

    def regional_performance(
        self,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Analyze performance across regions with multiple dimensions."""
        data = df if df is not None else self.df

        if "region" not in data.columns:
            return {"error": "No region column"}

        regions = []
        total_rev = data["revenue"].sum() if "revenue" in data.columns else 1

        for reg_name, reg_data in data.groupby("region"):
            rev = float(reg_data["revenue"].sum()) if "revenue" in reg_data.columns else 0
            profit = float(reg_data["profit"].sum()) if "profit" in reg_data.columns else 0
            orders = int(reg_data["order_id"].nunique()) if "order_id" in reg_data.columns else len(reg_data)
            units = int(reg_data["quantity"].sum()) if "quantity" in reg_data.columns else 0

            # Top product in region
            top_prod = "N/A"
            if "product_name" in reg_data.columns and "revenue" in reg_data.columns:
                top_prod = reg_data.groupby("product_name")["revenue"].sum().idxmax()

            # Top channel
            top_channel = "N/A"
            if "channel" in reg_data.columns and "revenue" in reg_data.columns:
                top_channel = reg_data.groupby("channel")["revenue"].sum().idxmax()

            regions.append({
                "region": str(reg_name),
                "revenue": round(rev, 2),
                "profit": round(profit, 2),
                "profit_margin": round(safe_divide(profit, rev) * 100, 2),
                "orders": orders,
                "units": units,
                "avg_order_value": round(safe_divide(rev, orders), 2),
                "revenue_share": round(safe_divide(rev, total_rev) * 100, 2),
                "top_product": top_prod,
                "top_channel": top_channel,
            })

        regions.sort(key=lambda x: x["revenue"], reverse=True)

        # Classify into performance tiers
        if regions:
            avg_rev = np.mean([r["revenue"] for r in regions])
            for r in regions:
                if r["revenue"] >= avg_rev * 1.2:
                    r["performance_tier"] = "high"
                elif r["revenue"] >= avg_rev * 0.8:
                    r["performance_tier"] = "medium"
                else:
                    r["performance_tier"] = "low"

        return {
            "regions": regions,
            "total_regions": len(regions),
            "best_region": regions[0]["region"] if regions else "N/A",
            "best_margin_region": max(regions, key=lambda x: x["profit_margin"])["region"] if regions else "N/A",
        }

    # ------------------------------------------------------------------
    # Channel Effectiveness
    # ------------------------------------------------------------------

    def channel_effectiveness(
        self,
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Rank and profile sales channels."""
        data = df if df is not None else self.df

        if "channel" not in data.columns:
            return {"error": "No channel column"}

        channels = []
        total_rev = data["revenue"].sum() if "revenue" in data.columns else 1

        for ch_name, ch_data in data.groupby("channel"):
            rev = float(ch_data["revenue"].sum()) if "revenue" in ch_data.columns else 0
            profit = float(ch_data["profit"].sum()) if "profit" in ch_data.columns else 0
            orders = int(ch_data["order_id"].nunique()) if "order_id" in ch_data.columns else len(ch_data)

            channels.append({
                "channel": str(ch_name),
                "revenue": round(rev, 2),
                "profit": round(profit, 2),
                "profit_margin": round(safe_divide(profit, rev) * 100, 2),
                "orders": orders,
                "avg_order_value": round(safe_divide(rev, orders), 2),
                "revenue_share": round(safe_divide(rev, total_rev) * 100, 2),
            })

        channels.sort(key=lambda x: x["revenue"], reverse=True)
        for i, ch in enumerate(channels):
            ch["rank"] = i + 1

        return {
            "channels": channels,
            "total_channels": len(channels),
            "top_channel": channels[0]["channel"] if channels else "N/A",
        }

    # ------------------------------------------------------------------
    # Format for chat
    # ------------------------------------------------------------------

    def format_segmentation(self, result: dict, analysis_type: str = "segment") -> str:
        """Format segmentation result as readable text."""
        if "error" in result:
            return f"Segmentation error: {result['error']}"

        lines = []

        if "segments" in result:
            lines.append("## Customer Segment Analysis\n")
            for seg in result["segments"]:
                lines.append(f"### {seg['segment']}")
                lines.append(f"- Revenue: {format_currency(seg['revenue'])} ({seg['revenue_share']}%)")
                lines.append(f"- Profit Margin: {format_percentage(seg['profit_margin'])}")
                lines.append(f"- Orders: {seg['orders']:,} | Avg Order: {format_currency(seg['avg_order_value'])}")
                lines.append(f"- Top Category: {seg['top_category']} | Top Region: {seg['top_region']}\n")

        elif "products" in result:
            lines.append("## Product ABC Analysis\n")
            lines.append(f"| Tier | Count |")
            lines.append(f"|------|-------|")
            for tier, count in result.get("tier_summary", {}).items():
                lines.append(f"| {tier} | {count} |")
            lines.append("")
            for p in result["products"][:10]:
                lines.append(f"- **{p['product']}** [{p['tier']}]: {format_currency(p['value'])} ({p['share_pct']}%)")

        elif "regions" in result:
            lines.append("## Regional Performance\n")
            for r in result["regions"]:
                tier_badge = f"[{r.get('performance_tier', 'N/A').upper()}]"
                lines.append(f"### {r['region']} {tier_badge}")
                lines.append(f"- Revenue: {format_currency(r['revenue'])} ({r['revenue_share']}%)")
                lines.append(f"- Margin: {format_percentage(r['profit_margin'])} | AOV: {format_currency(r['avg_order_value'])}\n")

        return "\n".join(lines)
