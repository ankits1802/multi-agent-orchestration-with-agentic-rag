"""
Report Agent
============
Generates structured executive reports:
- Daily sales reports
- Weekly performance summaries
- Monthly executive reports with KPIs, trends, anomalies, and recommendations.

Reports are generated as structured Markdown text.
"""

import logging
from datetime import datetime
from typing import Optional

from llm.provider import get_llm_provider
from agents.analytics import AnalyticsAgent
from agents.anomaly import AnomalyAgent
from utils.helpers import format_currency, format_percentage, estimate_tokens

logger = logging.getLogger(__name__)

REPORT_SYSTEM_PROMPT = """You are a senior business analyst creating executive sales reports.

Your reports must be:
- Data-driven with precise numbers
- Structured with clear sections
- Executive-friendly language
- Include actionable insights
- Highlight risks and opportunities

Format the report in clean Markdown with proper headings, bullet points, and tables where appropriate.
ONLY use the provided data — never fabricate numbers.
"""


class ReportAgent:
    """Generates structured executive sales reports."""

    def __init__(self, analytics_agent: AnalyticsAgent, anomaly_agent: AnomalyAgent):
        self.analytics = analytics_agent
        self.anomaly = anomaly_agent

    async def generate_report(
        self,
        period: str = "monthly",
        target_period: Optional[str] = None,
        provider: Optional[str] = None,
    ) -> dict:
        """
        Generate an executive report.

        Args:
            period: 'daily', 'weekly', or 'monthly'.
            target_period: Specific period (e.g., '2025-06' for June 2025).
            provider: LLM provider.

        Returns:
            Dict with report text, KPIs, highlights, and metadata.
        """
        # Compute analytics
        kpis = self.analytics.compute_kpis()
        charts = self.analytics.get_charts_data()
        anomalies = self.anomaly.detect_all()

        # Build the data context for LLM
        data_context = self._build_report_context(kpis, charts, anomalies, period)

        # Generate report via LLM
        prompt = self._build_report_prompt(period, target_period, data_context)

        llm = get_llm_provider(provider)
        input_tokens = estimate_tokens(REPORT_SYSTEM_PROMPT + prompt)

        report_text = await llm.generate(
            prompt=prompt,
            system_prompt=REPORT_SYSTEM_PROMPT,
            temperature=0.3,
            max_tokens=3000,
        )

        output_tokens = estimate_tokens(report_text)
        cost = llm.estimate_cost(input_tokens, output_tokens)

        # Extract highlights and concerns
        highlights = self._extract_highlights(kpis, charts)
        concerns = self._extract_concerns(anomalies, charts)

        return {
            "report": report_text,
            "period": period,
            "target_period": target_period or "latest",
            "kpis": kpis,
            "highlights": highlights,
            "concerns": concerns,
            "anomaly_count": len(anomalies),
            "metadata": {
                "provider": llm.provider_name,
                "generated_at": datetime.now().isoformat(),
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "estimated_cost_usd": round(cost, 6),
            },
        }

    def generate_quick_report(self) -> dict:
        """Generate a quick report without LLM (pure analytics)."""
        kpis = self.analytics.compute_kpis()
        charts = self.analytics.get_charts_data()
        anomalies = self.anomaly.detect_all()

        highlights = self._extract_highlights(kpis, charts)
        concerns = self._extract_concerns(anomalies, charts)

        # Build structured report from data
        report_lines = [
            f"# Sales Performance Report",
            f"*Generated: {datetime.now().strftime('%B %d, %Y')}*\n",
            "## Key Performance Indicators\n",
            f"| Metric | Value |",
            f"|--------|-------|",
            f"| Total Revenue | {format_currency(kpis['total_revenue'])} |",
            f"| Total Profit | {format_currency(kpis['total_profit'])} |",
            f"| Total Orders | {kpis['total_orders']:,} |",
            f"| Total Units Sold | {kpis['total_units']:,} |",
            f"| Average Order Value | {format_currency(kpis['avg_order_value'])} |",
            f"| Profit Margin | {kpis['profit_margin']:.1f}% |",
            f"| MoM Growth | {format_percentage(kpis['growth_rate'])} |",
            f"| Top Product | {kpis['top_product']} |",
            f"| Top Region | {kpis['top_region']} |",
            f"| Top Category | {kpis['top_category']} |\n",
        ]

        # Revenue by Category
        report_lines.append("## Revenue by Category\n")
        for item in charts.get("revenue_by_category", []):
            report_lines.append(
                f"- **{item['name']}**: {format_currency(item['total'])} ({item['percentage']}%)"
            )

        # Revenue by Region
        report_lines.append("\n## Revenue by Region\n")
        for item in charts.get("revenue_by_region", []):
            report_lines.append(
                f"- **{item['name']}**: {format_currency(item['total'])} ({item['percentage']}%)"
            )

        # Top Products
        report_lines.append("\n## Top 10 Products\n")
        for i, item in enumerate(charts.get("top_products", [])[:10], 1):
            report_lines.append(
                f"{i}. **{item['name']}**: {format_currency(item['total'])}"
            )

        # Anomalies
        if anomalies:
            report_lines.append(f"\n## Detected Anomalies ({len(anomalies)})\n")
            for a in anomalies[:10]:
                icon = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🔵"}.get(
                    a["severity"], "⚪"
                )
                report_lines.append(f"- {icon} **{a['severity'].upper()}** — {a['explanation']}")

        # Highlights and Concerns
        if highlights:
            report_lines.append("\n## Highlights\n")
            for h in highlights:
                report_lines.append(f"- ✅ {h}")

        if concerns:
            report_lines.append("\n## Concerns\n")
            for c in concerns:
                report_lines.append(f"- ⚠️ {c}")

        return {
            "report": "\n".join(report_lines),
            "period": "all",
            "kpis": kpis,
            "highlights": highlights,
            "concerns": concerns,
            "anomaly_count": len(anomalies),
            "metadata": {"generated_at": datetime.now().isoformat(), "type": "quick"},
        }

    # ------------------------------------------------------------------
    # Private helpers
    # ------------------------------------------------------------------

    def _build_report_context(
        self, kpis: dict, charts: dict, anomalies: list[dict], period: str
    ) -> str:
        """Build data context string for LLM prompt."""
        parts = []

        # KPIs
        parts.append("KEY PERFORMANCE INDICATORS:")
        for k, v in kpis.items():
            parts.append(f"  {k}: {v}")

        # Monthly revenue
        parts.append("\nMONTHLY REVENUE:")
        for item in charts.get("revenue_by_month", []):
            parts.append(
                f"  {item['period']}: ${item['total']:,.2f} "
                f"(growth: {item.get('growth', 0):+.1f}%)"
            )

        # Category breakdown
        parts.append("\nREVENUE BY CATEGORY:")
        for item in charts.get("revenue_by_category", []):
            parts.append(f"  {item['name']}: ${item['total']:,.2f} ({item['percentage']}%)")

        # Region breakdown
        parts.append("\nREVENUE BY REGION:")
        for item in charts.get("revenue_by_region", []):
            parts.append(f"  {item['name']}: ${item['total']:,.2f} ({item['percentage']}%)")

        # Top products
        parts.append("\nTOP 5 PRODUCTS:")
        for item in charts.get("top_products", [])[:5]:
            parts.append(f"  {item['name']}: ${item['total']:,.2f}")

        # Anomalies
        if anomalies:
            parts.append(f"\nDETECTED ANOMALIES ({len(anomalies)}):")
            for a in anomalies[:8]:
                parts.append(f"  [{a['severity']}] {a['explanation']}")

        return "\n".join(parts)

    def _build_report_prompt(
        self, period: str, target_period: Optional[str], data_context: str
    ) -> str:
        """Build the LLM prompt for report generation."""
        period_desc = {
            "daily": "Daily Sales Report",
            "weekly": "Weekly Sales Summary",
            "monthly": "Monthly Executive Report",
        }.get(period, "Sales Performance Report")

        target = target_period or "the latest available period"

        return f"""Generate a comprehensive {period_desc} for {target}.

DATA:
{data_context}

REPORT REQUIREMENTS:
1. Executive Summary (2-3 sentences overview)
2. KPI Dashboard (formatted table)
3. Revenue Analysis (by category, region, time)
4. Growth Trends (MoM changes)
5. Anomalies & Risks (significant findings)
6. Highlights & Achievements
7. Recommendations (3-5 actionable items)

Format as clean Markdown. Use tables for KPIs and comparisons.
Be specific with all numbers — use the exact values from the data.
"""

    def _extract_highlights(self, kpis: dict, charts: dict) -> list[str]:
        """Extract positive highlights from the data."""
        highlights = []

        if kpis.get("growth_rate", 0) > 0:
            highlights.append(
                f"Revenue growing at {format_percentage(kpis['growth_rate'])} MoM"
            )

        if kpis.get("profit_margin", 0) > 25:
            highlights.append(
                f"Healthy profit margin at {kpis['profit_margin']:.1f}%"
            )

        if kpis.get("top_product"):
            highlights.append(f"Top performing product: {kpis['top_product']}")

        if kpis.get("top_region"):
            highlights.append(f"Strongest region: {kpis['top_region']}")

        # Check for positive growth months
        monthly = charts.get("revenue_by_month", [])
        positive_months = sum(1 for m in monthly if m.get("growth", 0) > 0)
        if positive_months > len(monthly) / 2:
            highlights.append(f"{positive_months} out of {len(monthly)} months showed positive growth")

        return highlights

    def _extract_concerns(self, anomalies: list[dict], charts: dict) -> list[str]:
        """Extract concerns from anomalies and data."""
        concerns = []

        critical = [a for a in anomalies if a["severity"] in ("critical", "high")]
        if critical:
            concerns.append(
                f"{len(critical)} critical/high-severity anomalies detected"
            )

        drops = [a for a in anomalies if "drop" in a["type"]]
        if drops:
            worst = min(drops, key=lambda x: x.get("change_pct", 0))
            concerns.append(
                f"Largest decline: {worst['dimension']} "
                f"({worst.get('change_pct', 0):.1f}% in {worst['period']})"
            )

        # Check for declining months
        monthly = charts.get("revenue_by_month", [])
        negative_months = [m for m in monthly if m.get("growth", 0) < -5]
        if negative_months:
            concerns.append(
                f"{len(negative_months)} months with >5% revenue decline"
            )

        return concerns
