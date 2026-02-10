"""
Utility Helper Functions
========================
Shared helpers for formatting, token estimation, time parsing, and data conversion.
"""

import re
import hashlib
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd
import numpy as np


# ---------------------------------------------------------------------------
# Token estimation (approximate, avoids importing tiktoken at module level)
# ---------------------------------------------------------------------------
def estimate_tokens(text: str) -> int:
    """Rough token estimation: ~4 chars per token for English text."""
    return max(1, len(text) // 4)


def estimate_tokens_tiktoken(text: str, model: str = "gpt-4o") -> int:
    """Accurate token count using tiktoken (OpenAI models)."""
    try:
        import tiktoken
        enc = tiktoken.encoding_for_model(model)
        return len(enc.encode(text))
    except Exception:
        return estimate_tokens(text)


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def format_currency(value: float, symbol: str = "$") -> str:
    """Format a number as currency string."""
    if abs(value) >= 1_000_000:
        return f"{symbol}{value / 1_000_000:.2f}M"
    elif abs(value) >= 1_000:
        return f"{symbol}{value / 1_000:.1f}K"
    else:
        return f"{symbol}{value:,.2f}"


def format_percentage(value: float, decimals: int = 1) -> str:
    """Format a number as percentage string with sign."""
    sign = "+" if value > 0 else ""
    return f"{sign}{value:.{decimals}f}%"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Safe division that returns default on zero denominator."""
    if denominator == 0:
        return default
    return numerator / denominator


# ---------------------------------------------------------------------------
# Time period parsing
# ---------------------------------------------------------------------------
MONTH_MAP = {
    "january": 1, "jan": 1, "february": 2, "feb": 2, "march": 3, "mar": 3,
    "april": 4, "apr": 4, "may": 5, "june": 6, "jun": 6,
    "july": 7, "jul": 7, "august": 8, "aug": 8, "september": 9, "sep": 9,
    "october": 10, "oct": 10, "november": 11, "nov": 11, "december": 12, "dec": 12,
}

QUARTER_MONTHS = {
    "q1": [1, 2, 3], "q2": [4, 5, 6], "q3": [7, 8, 9], "q4": [10, 11, 12],
}


def parse_time_period(text: str) -> dict:
    """
    Extract time-period information from natural language text.
    Returns dict with keys: type, year, month, quarter, months, start_date, end_date.
    """
    text_lower = text.lower().strip()
    result = {"type": None, "year": None, "month": None, "quarter": None, "months": []}

    # Detect year
    year_match = re.search(r"\b(20\d{2})\b", text_lower)
    if year_match:
        result["year"] = int(year_match.group(1))

    # Detect quarter
    q_match = re.search(r"\b(q[1-4])\b", text_lower)
    if q_match:
        q = q_match.group(1)
        result["type"] = "quarter"
        result["quarter"] = q.upper()
        result["months"] = QUARTER_MONTHS[q]
        return result

    # Detect month
    for month_name, month_num in MONTH_MAP.items():
        if month_name in text_lower:
            result["type"] = "month"
            result["month"] = month_num
            result["months"] = [month_num]
            return result

    # Detect relative periods
    if "last month" in text_lower:
        now = datetime.now()
        prev = now.replace(day=1) - timedelta(days=1)
        result["type"] = "month"
        result["month"] = prev.month
        result["year"] = prev.year
        result["months"] = [prev.month]
        return result
    elif "last quarter" in text_lower:
        now = datetime.now()
        current_q = (now.month - 1) // 3 + 1
        prev_q = current_q - 1 if current_q > 1 else 4
        result["type"] = "quarter"
        result["quarter"] = f"Q{prev_q}"
        result["months"] = QUARTER_MONTHS[f"q{prev_q}"]
        result["year"] = now.year if prev_q < current_q else now.year - 1
        return result
    elif "last week" in text_lower:
        result["type"] = "week"
        return result
    elif "this year" in text_lower or "ytd" in text_lower:
        result["type"] = "year"
        result["year"] = datetime.now().year
        return result

    return result


# ---------------------------------------------------------------------------
# DataFrame → text chunks (for RAG indexing)
# ---------------------------------------------------------------------------
def dataframe_to_text_chunks(
    df: pd.DataFrame,
    chunk_type: str = "row",
    max_rows_per_chunk: int = 50,
) -> list[str]:
    """
    Convert a pandas DataFrame into text chunks suitable for embedding and retrieval.

    Args:
        df: Source DataFrame.
        chunk_type: 'row' for row-level, 'aggregate' for pre-computed summaries.
        max_rows_per_chunk: Maximum rows per chunk when type is 'row'.

    Returns:
        List of text strings.
    """
    chunks = []

    if chunk_type == "row":
        # Chunk rows in batches
        for start in range(0, len(df), max_rows_per_chunk):
            batch = df.iloc[start: start + max_rows_per_chunk]
            lines = []
            for _, row in batch.iterrows():
                parts = [f"{col}: {row[col]}" for col in df.columns]
                lines.append(" | ".join(parts))
            chunk_text = f"Sales data rows {start + 1}-{start + len(batch)}:\n" + "\n".join(lines)
            chunks.append(chunk_text)

    elif chunk_type == "aggregate":
        # Monthly revenue summaries
        if "date" in df.columns:
            df_copy = df.copy()
            df_copy["_month"] = pd.to_datetime(df_copy["date"]).dt.to_period("M")
            monthly = df_copy.groupby("_month").agg(
                total_revenue=("revenue", "sum"),
                total_orders=("order_id", "nunique"),
                total_units=("quantity", "sum"),
                avg_order_value=("revenue", "mean"),
            ).reset_index()
            for _, row in monthly.iterrows():
                chunk = (
                    f"Monthly Summary for {row['_month']}: "
                    f"Total Revenue = ${row['total_revenue']:,.2f}, "
                    f"Total Orders = {row['total_orders']}, "
                    f"Total Units Sold = {row['total_units']}, "
                    f"Average Order Value = ${row['avg_order_value']:,.2f}"
                )
                chunks.append(chunk)

        # Category summaries
        if "category" in df.columns:
            for cat, group in df.groupby("category"):
                chunk = (
                    f"Category '{cat}' Summary: "
                    f"Total Revenue = ${group['revenue'].sum():,.2f}, "
                    f"Total Orders = {group['order_id'].nunique()}, "
                    f"Total Units = {group['quantity'].sum()}, "
                    f"Average Price = ${group['unit_price'].mean():,.2f}"
                )
                chunks.append(chunk)

        # Region summaries
        if "region" in df.columns:
            for region, group in df.groupby("region"):
                chunk = (
                    f"Region '{region}' Summary: "
                    f"Total Revenue = ${group['revenue'].sum():,.2f}, "
                    f"Total Orders = {group['order_id'].nunique()}, "
                    f"Total Units = {group['quantity'].sum()}"
                )
                chunks.append(chunk)

        # Region × Month summaries
        if "region" in df.columns and "date" in df.columns:
            df_copy = df.copy()
            df_copy["_month"] = pd.to_datetime(df_copy["date"]).dt.to_period("M")
            for (region, month), group in df_copy.groupby(["region", "_month"]):
                chunk = (
                    f"Region '{region}' in {month}: "
                    f"Revenue = ${group['revenue'].sum():,.2f}, "
                    f"Orders = {group['order_id'].nunique()}, "
                    f"Units = {group['quantity'].sum()}"
                )
                chunks.append(chunk)

        # Category × Month summaries
        if "category" in df.columns and "date" in df.columns:
            df_copy = df.copy()
            df_copy["_month"] = pd.to_datetime(df_copy["date"]).dt.to_period("M")
            for (cat, month), group in df_copy.groupby(["category", "_month"]):
                chunk = (
                    f"Category '{cat}' in {month}: "
                    f"Revenue = ${group['revenue'].sum():,.2f}, "
                    f"Orders = {group['order_id'].nunique()}, "
                    f"Units = {group['quantity'].sum()}"
                )
                chunks.append(chunk)

        # Channel summaries
        if "channel" in df.columns:
            for channel, group in df.groupby("channel"):
                chunk = (
                    f"Channel '{channel}' Summary: "
                    f"Total Revenue = ${group['revenue'].sum():,.2f}, "
                    f"Total Orders = {group['order_id'].nunique()}"
                )
                chunks.append(chunk)

    return chunks


def hash_query(query: str) -> str:
    """Create a deterministic hash of a query string for caching."""
    return hashlib.sha256(query.strip().lower().encode()).hexdigest()[:16]
