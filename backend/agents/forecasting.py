"""
Forecasting Agent
=================
Provides time-series trend projections using statistical methods.
Capabilities:
- Linear trend extrapolation for revenue, profit, orders
- Seasonal decomposition insights
- Next-N period forecasts with confidence intervals
- Growth trajectory analysis
"""

import logging
from typing import Optional

import numpy as np
import pandas as pd

from utils.helpers import safe_divide, format_currency

logger = logging.getLogger(__name__)


class ForecastingAgent:
    """Generates statistical forecasts from historical sales data."""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    # ------------------------------------------------------------------
    # Revenue Forecast
    # ------------------------------------------------------------------

    def forecast_revenue(
        self,
        periods_ahead: int = 3,
        period: str = "month",
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """
        Forecast future values using linear trend + seasonal adjustment.

        Args:
            periods_ahead: Number of future periods to predict.
            period: Granularity — 'month' or 'quarter'.
            metric: Which column to forecast.

        Returns:
            Dict with historical, forecast, trend info.
        """
        data = df if df is not None else self.df

        if "date" not in data.columns or metric not in data.columns:
            return {"error": "Missing date or metric column"}

        data = data.copy()
        freq = "M" if period == "month" else "Q"
        data["_period"] = data["date"].dt.to_period(freq)
        grouped = data.groupby("_period")[metric].sum().reset_index()
        grouped.columns = ["period", "value"]
        grouped = grouped.sort_values("period")

        values = grouped["value"].values.astype(float)
        n = len(values)

        if n < 3:
            return {"error": "Not enough historical data for forecasting"}

        # Linear regression trend
        x = np.arange(n)
        coeffs = np.polyfit(x, values, 1)
        slope, intercept = float(coeffs[0]), float(coeffs[1])
        trend_line = np.polyval(coeffs, x)

        # Residuals for confidence interval
        residuals = values - trend_line
        std_err = float(np.std(residuals))

        # Forecast
        forecasted = []
        last_period = grouped["period"].iloc[-1]
        for i in range(1, periods_ahead + 1):
            future_x = n + i - 1
            predicted = slope * future_x + intercept
            future_period = last_period + i
            forecasted.append({
                "period": str(future_period),
                "predicted": round(predicted, 2),
                "lower_bound": round(predicted - 1.96 * std_err, 2),
                "upper_bound": round(predicted + 1.96 * std_err, 2),
            })

        # Historical
        historical = []
        for _, row in grouped.iterrows():
            historical.append({
                "period": str(row["period"]),
                "actual": round(float(row["value"]), 2),
            })

        # Trend direction
        avg_growth = safe_divide(slope, np.mean(values)) * 100
        if avg_growth > 2:
            trend_direction = "upward"
        elif avg_growth < -2:
            trend_direction = "downward"
        else:
            trend_direction = "stable"

        return {
            "metric": metric,
            "period_type": period,
            "historical": historical,
            "forecast": forecasted,
            "trend": {
                "direction": trend_direction,
                "slope_per_period": round(slope, 2),
                "avg_growth_pct": round(avg_growth, 2),
                "r_squared": round(float(1 - np.var(residuals) / np.var(values)), 4) if np.var(values) > 0 else 0,
            },
            "confidence_interval": "95%",
            "std_error": round(std_err, 2),
        }

    # ------------------------------------------------------------------
    # Seasonality Detection
    # ------------------------------------------------------------------

    def detect_seasonality(
        self,
        metric: str = "revenue",
        df: Optional[pd.DataFrame] = None,
    ) -> dict:
        """Detect monthly seasonality patterns."""
        data = df if df is not None else self.df

        if "date" not in data.columns or metric not in data.columns:
            return {"error": "Missing date or metric column"}

        data = data.copy()
        data["_month"] = data["date"].dt.month
        monthly_avg = data.groupby("_month")[metric].mean()
        overall_avg = monthly_avg.mean()

        month_names = [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
        ]

        seasonal_index = []
        for m in range(1, 13):
            val = float(monthly_avg.get(m, 0))
            idx = safe_divide(val, overall_avg) if overall_avg > 0 else 1.0
            seasonal_index.append({
                "month": month_names[m - 1],
                "month_num": m,
                "average": round(val, 2),
                "seasonal_index": round(idx, 4),
                "above_average": idx > 1.0,
            })

        peak_month = max(seasonal_index, key=lambda x: x["average"])
        trough_month = min(seasonal_index, key=lambda x: x["average"])

        return {
            "metric": metric,
            "seasonal_indices": seasonal_index,
            "peak_month": peak_month["month"],
            "trough_month": trough_month["month"],
            "seasonality_strength": round(
                (peak_month["average"] - trough_month["average"]) / overall_avg * 100, 2
            ) if overall_avg > 0 else 0,
        }

    # ------------------------------------------------------------------
    # Format for chat
    # ------------------------------------------------------------------

    def format_forecast(self, result: dict) -> str:
        """Format forecast result as readable text."""
        if "error" in result:
            return f"Forecasting error: {result['error']}"

        lines = [f"## {result['metric'].title()} Forecast\n"]
        trend = result.get("trend", {})
        lines.append(f"**Trend:** {trend.get('direction', 'unknown').title()} "
                      f"({trend.get('avg_growth_pct', 0):+.1f}% per period, "
                      f"R²={trend.get('r_squared', 0):.3f})\n")

        lines.append("### Projected Values")
        for fc in result.get("forecast", []):
            lines.append(
                f"- **{fc['period']}**: {format_currency(fc['predicted'])} "
                f"(range: {format_currency(fc['lower_bound'])} – {format_currency(fc['upper_bound'])})"
            )

        return "\n".join(lines)
