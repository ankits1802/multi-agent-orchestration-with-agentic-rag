"""
Anomaly Detection Agent
=======================
Detects unusual patterns in sales data using:
1. Z-score based detection (statistical outliers)
2. Percentage change thresholds (sudden drops/spikes)
3. Comparative analysis (underperforming regions/products)

Generates natural language explanations for each detected anomaly.
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd
from scipy import stats

from config import settings
from utils.helpers import safe_divide, format_currency, format_percentage

logger = logging.getLogger(__name__)


class AnomalyAgent:
    """Detects anomalies and unusual trends in sales data."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ------------------------------------------------------------------
    # Main detection
    # ------------------------------------------------------------------

    def detect_all(
        self,
        zscore_threshold: float = None,
        pct_threshold: float = None,
        df: Optional[pd.DataFrame] = None,
    ) -> list[dict]:
        """
        Run all anomaly detection methods and return consolidated results.

        Returns:
            List of anomaly dicts sorted by severity.
        """
        data = df if df is not None else self.df
        threshold_z = zscore_threshold or settings.anomaly_zscore_threshold
        threshold_pct = pct_threshold or settings.anomaly_pct_change_threshold

        anomalies = []

        # 1. Monthly revenue anomalies (Z-score)
        anomalies.extend(self._monthly_zscore_anomalies(data, threshold_z))

        # 2. Region performance drops (percentage change)
        anomalies.extend(self._region_pct_change_anomalies(data, threshold_pct))

        # 3. Category performance drops
        anomalies.extend(self._category_pct_change_anomalies(data, threshold_pct))

        # 4. Product-level anomalies
        anomalies.extend(self._product_anomalies(data, threshold_z))

        # 5. Channel shift detection
        anomalies.extend(self._channel_shift_anomalies(data, threshold_pct))

        # Deduplicate and sort by severity
        anomalies = self._deduplicate(anomalies)
        severity_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        anomalies.sort(key=lambda a: severity_order.get(a["severity"], 4))

        return anomalies

    # ------------------------------------------------------------------
    # Z-score based anomaly detection
    # ------------------------------------------------------------------

    def _monthly_zscore_anomalies(
        self, data: pd.DataFrame, threshold: float
    ) -> list[dict]:
        """Detect months with unusually high or low revenue using Z-scores."""
        if "date" not in data.columns or "revenue" not in data.columns:
            return []

        monthly = (
            data.groupby(data["date"].dt.to_period("M"))["revenue"]
            .sum()
            .reset_index()
        )
        monthly.columns = ["month", "revenue"]

        if len(monthly) < 3:
            return []

        z_scores = stats.zscore(monthly["revenue"])
        anomalies = []

        for i, (_, row) in enumerate(monthly.iterrows()):
            z = z_scores[i]
            if abs(z) > threshold:
                direction = "spike" if z > 0 else "drop"
                severity = "critical" if abs(z) > threshold * 1.5 else "high"

                # Calculate percentage difference from mean
                mean_rev = monthly["revenue"].mean()
                pct_diff = safe_divide(row["revenue"] - mean_rev, mean_rev) * 100

                anomalies.append({
                    "type": f"revenue_{direction}",
                    "severity": severity,
                    "metric": "revenue",
                    "dimension": "monthly",
                    "period": str(row["month"]),
                    "value": round(float(row["revenue"]), 2),
                    "expected_value": round(float(mean_rev), 2),
                    "z_score": round(float(z), 2),
                    "change_pct": round(pct_diff, 2),
                    "explanation": (
                        f"Revenue in {row['month']} was {format_currency(row['revenue'])} "
                        f"({format_percentage(pct_diff)} vs average {format_currency(mean_rev)}). "
                        f"Z-score: {z:.2f} indicates a statistically significant {direction}."
                    ),
                })

        return anomalies

    # ------------------------------------------------------------------
    # Percentage change anomalies by region
    # ------------------------------------------------------------------

    def _region_pct_change_anomalies(
        self, data: pd.DataFrame, threshold: float
    ) -> list[dict]:
        """Detect regions with month-over-month changes exceeding threshold."""
        if not all(c in data.columns for c in ["date", "region", "revenue"]):
            return []

        anomalies = []
        data = data.copy()
        data["_month"] = data["date"].dt.to_period("M")

        for region in data["region"].unique():
            region_data = data[data["region"] == region]
            monthly = (
                region_data.groupby("_month")["revenue"]
                .sum()
                .sort_index()
                .reset_index()
            )
            monthly.columns = ["month", "revenue"]

            for i in range(1, len(monthly)):
                prev = monthly.iloc[i - 1]["revenue"]
                curr = monthly.iloc[i]["revenue"]
                pct_change = safe_divide(curr - prev, prev) * 100

                if abs(pct_change) > threshold:
                    direction = "spike" if pct_change > 0 else "drop"
                    severity = self._severity_from_pct(abs(pct_change), threshold)

                    # Find contributing categories
                    month_val = monthly.iloc[i]["month"]
                    prev_month_val = monthly.iloc[i - 1]["month"]
                    contributors = self._find_contributors(
                        data, region, str(month_val), str(prev_month_val)
                    )

                    anomalies.append({
                        "type": f"region_{direction}",
                        "severity": severity,
                        "metric": "revenue",
                        "dimension": f"{region} region",
                        "period": str(month_val),
                        "value": round(float(curr), 2),
                        "previous_value": round(float(prev), 2),
                        "change_pct": round(pct_change, 2),
                        "explanation": (
                            f"Revenue in the {region} region "
                            f"{'dropped' if pct_change < 0 else 'surged'} "
                            f"{abs(pct_change):.1f}% in {month_val} "
                            f"(from {format_currency(prev)} to {format_currency(curr)}). "
                            f"{contributors}"
                        ),
                    })

        return anomalies

    # ------------------------------------------------------------------
    # Category anomalies
    # ------------------------------------------------------------------

    def _category_pct_change_anomalies(
        self, data: pd.DataFrame, threshold: float
    ) -> list[dict]:
        """Detect categories with significant month-over-month changes."""
        if not all(c in data.columns for c in ["date", "category", "revenue"]):
            return []

        anomalies = []
        data = data.copy()
        data["_month"] = data["date"].dt.to_period("M")

        for category in data["category"].unique():
            cat_data = data[data["category"] == category]
            monthly = (
                cat_data.groupby("_month")["revenue"]
                .sum()
                .sort_index()
                .reset_index()
            )
            monthly.columns = ["month", "revenue"]

            for i in range(1, len(monthly)):
                prev = monthly.iloc[i - 1]["revenue"]
                curr = monthly.iloc[i]["revenue"]
                pct_change = safe_divide(curr - prev, prev) * 100

                if abs(pct_change) > threshold:
                    direction = "spike" if pct_change > 0 else "drop"
                    severity = self._severity_from_pct(abs(pct_change), threshold)

                    anomalies.append({
                        "type": f"category_{direction}",
                        "severity": severity,
                        "metric": "revenue",
                        "dimension": f"{category} category",
                        "period": str(monthly.iloc[i]["month"]),
                        "value": round(float(curr), 2),
                        "previous_value": round(float(prev), 2),
                        "change_pct": round(pct_change, 2),
                        "explanation": (
                            f"{category} revenue "
                            f"{'dropped' if pct_change < 0 else 'increased'} "
                            f"{abs(pct_change):.1f}% in {monthly.iloc[i]['month']} "
                            f"compared to {monthly.iloc[i-1]['month']}."
                        ),
                    })

        return anomalies

    # ------------------------------------------------------------------
    # Product-level anomalies
    # ------------------------------------------------------------------

    def _product_anomalies(
        self, data: pd.DataFrame, threshold: float
    ) -> list[dict]:
        """Detect products with unusually low or high performance."""
        if not all(c in data.columns for c in ["date", "product_name", "revenue"]):
            return []

        anomalies = []
        data = data.copy()
        data["_month"] = data["date"].dt.to_period("M")

        for product in data["product_name"].unique():
            prod_data = data[data["product_name"] == product]
            monthly = (
                prod_data.groupby("_month")["revenue"]
                .sum()
                .reset_index()
            )
            monthly.columns = ["month", "revenue"]

            if len(monthly) < 3:
                continue

            z_scores = stats.zscore(monthly["revenue"])
            for i, z in enumerate(z_scores):
                if abs(z) > threshold:
                    direction = "over-performance" if z > 0 else "under-performance"
                    # Calculate pct change from mean for display
                    mean_rev = monthly["revenue"].mean()
                    pct_from_mean = (
                        (float(monthly.iloc[i]["revenue"]) - mean_rev) / mean_rev * 100
                        if mean_rev != 0 else 0.0
                    )

                    anomalies.append({
                        "type": f"product_{direction.replace('-', '_')}",
                        "severity": "medium",
                        "metric": "revenue",
                        "dimension": f"Product: {product}",
                        "period": str(monthly.iloc[i]["month"]),
                        "value": round(float(monthly.iloc[i]["revenue"]), 2),
                        "z_score": round(float(z), 2),
                        "change_pct": round(pct_from_mean, 2),
                        "explanation": (
                            f"{product} showed {direction} in "
                            f"{monthly.iloc[i]['month']} with revenue "
                            f"{format_currency(monthly.iloc[i]['revenue'])} "
                            f"(Z-score: {z:.2f})."
                        ),
                    })

        return anomalies

    # ------------------------------------------------------------------
    # Channel shift anomalies
    # ------------------------------------------------------------------

    def _channel_shift_anomalies(
        self, data: pd.DataFrame, threshold: float
    ) -> list[dict]:
        """Detect significant shifts in channel distribution."""
        if not all(c in data.columns for c in ["date", "channel", "revenue"]):
            return []

        anomalies = []
        data = data.copy()
        data["_month"] = data["date"].dt.to_period("M")
        months = sorted(data["_month"].unique())

        if len(months) < 2:
            return []

        for i in range(1, len(months)):
            prev_data = data[data["_month"] == months[i - 1]]
            curr_data = data[data["_month"] == months[i]]

            prev_shares = (
                prev_data.groupby("channel")["revenue"].sum()
                / prev_data["revenue"].sum() * 100
            )
            curr_shares = (
                curr_data.groupby("channel")["revenue"].sum()
                / curr_data["revenue"].sum() * 100
            )

            for channel in set(prev_shares.index) | set(curr_shares.index):
                prev_share = prev_shares.get(channel, 0)
                curr_share = curr_shares.get(channel, 0)
                shift = curr_share - prev_share

                if abs(shift) > threshold / 3:  # Lower threshold for share shifts
                    anomalies.append({
                        "type": "channel_shift",
                        "severity": "low",
                        "metric": "revenue_share",
                        "dimension": f"{channel} channel",
                        "period": str(months[i]),
                        "value": round(curr_share, 2),
                        "previous_value": round(prev_share, 2),
                        "change_pct": round(shift, 2),
                        "explanation": (
                            f"{channel} channel share "
                            f"{'increased' if shift > 0 else 'decreased'} "
                            f"by {abs(shift):.1f}pp in {months[i]} "
                            f"(from {prev_share:.1f}% to {curr_share:.1f}%)."
                        ),
                    })

        return anomalies

    # ------------------------------------------------------------------
    # Helper methods
    # ------------------------------------------------------------------

    def _find_contributors(
        self,
        data: pd.DataFrame,
        region: str,
        current_month: str,
        prev_month: str,
    ) -> str:
        """Find categories that contributed most to a regional anomaly."""
        try:
            region_data = data[data["region"] == region]

            curr = region_data[region_data["_month"].astype(str) == current_month]
            prev = region_data[region_data["_month"].astype(str) == prev_month]

            curr_by_cat = curr.groupby("category")["revenue"].sum()
            prev_by_cat = prev.groupby("category")["revenue"].sum()

            changes = []
            for cat in set(curr_by_cat.index) | set(prev_by_cat.index):
                c = curr_by_cat.get(cat, 0)
                p = prev_by_cat.get(cat, 0)
                pct = safe_divide(c - p, p) * 100
                changes.append((cat, pct))

            changes.sort(key=lambda x: x[1])

            if changes:
                worst = changes[0]
                if worst[1] < -10:
                    return f"Primary driver: {worst[0]} ({worst[1]:+.1f}%)."
                elif changes[-1][1] > 10:
                    best = changes[-1]
                    return f"Primary driver: {best[0]} ({best[1]:+.1f}%)."
        except Exception:
            pass

        return ""

    @staticmethod
    def _severity_from_pct(abs_pct: float, threshold: float) -> str:
        """Determine severity level based on percentage change magnitude."""
        if abs_pct > threshold * 2:
            return "critical"
        elif abs_pct > threshold * 1.5:
            return "high"
        elif abs_pct > threshold:
            return "medium"
        return "low"

    @staticmethod
    def _deduplicate(anomalies: list[dict]) -> list[dict]:
        """Remove near-duplicate anomalies."""
        seen = set()
        unique = []
        for a in anomalies:
            key = (a["type"], a["dimension"], a["period"])
            if key not in seen:
                seen.add(key)
                unique.append(a)
        return unique
