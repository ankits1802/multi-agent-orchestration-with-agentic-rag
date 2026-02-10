"""
Data Ingestion Pipeline
=======================
Handles CSV upload, parsing, validation, schema detection, feature engineering,
and index building (BM25 + FAISS) for the RAG pipeline.
"""

import logging
from io import StringIO
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd

from config import DATA_DIR
from utils.helpers import dataframe_to_text_chunks

logger = logging.getLogger(__name__)


class IngestionPipeline:
    """
    End-to-end data ingestion: load → validate → enrich → index.

    Attributes:
        df: The loaded and enriched DataFrame.
        schema: Detected column schema metadata.
        text_chunks: Text representations for RAG indexing.
        aggregate_chunks: Pre-computed aggregate summaries.
    """

    def __init__(self):
        self.df: Optional[pd.DataFrame] = None
        self.schema: dict = {}
        self.text_chunks: list[str] = []
        self.aggregate_chunks: list[str] = []
        self._is_loaded: bool = False

    # ------------------------------------------------------------------
    # Loading
    # ------------------------------------------------------------------

    def load_csv(self, path: Optional[str] = None, csv_content: Optional[str] = None) -> pd.DataFrame:
        """
        Load sales data from a CSV file or raw CSV string.
        Falls back to generating sample data if nothing is provided.
        """
        if csv_content:
            self.df = pd.read_csv(StringIO(csv_content))
            logger.info(f"Loaded CSV from content: {len(self.df)} rows")
        elif path:
            self.df = pd.read_csv(path)
            logger.info(f"Loaded CSV from {path}: {len(self.df)} rows")
        else:
            # Try default sample data
            default_path = DATA_DIR / "sample_sales.csv"
            if default_path.exists():
                self.df = pd.read_csv(str(default_path))
                logger.info(f"Loaded default sample data: {len(self.df)} rows")
            else:
                logger.info("No data file found, generating sample data...")
                self.df = self._generate_sample_data()

        self._validate()
        self._detect_schema()
        self._enrich()
        self._build_text_chunks()
        self._is_loaded = True
        return self.df

    def _generate_sample_data(self) -> pd.DataFrame:
        """Generate sample data on-the-fly using the generator script."""
        from data.generate_sample_data import generate_data
        df = generate_data()
        # Save for future use
        DATA_DIR.mkdir(parents=True, exist_ok=True)
        output_path = DATA_DIR / "sample_sales.csv"
        df.to_csv(str(output_path), index=False)
        logger.info(f"Generated and saved sample data to {output_path}")
        return df

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    def _validate(self) -> None:
        """Validate the loaded DataFrame."""
        if self.df is None or self.df.empty:
            raise ValueError("DataFrame is empty after loading")

        # Standardize column names
        self.df.columns = [c.strip().lower().replace(" ", "_") for c in self.df.columns]

        # Remove completely empty rows
        self.df.dropna(how="all", inplace=True)

        # Ensure date column exists and is parseable
        date_cols = [c for c in self.df.columns if "date" in c]
        if date_cols:
            self.df["date"] = pd.to_datetime(self.df[date_cols[0]], errors="coerce")
            self.df.dropna(subset=["date"], inplace=True)

        # Ensure numeric columns
        numeric_candidates = ["revenue", "cost", "profit", "quantity", "unit_price", "price", "amount", "sales"]
        for col in numeric_candidates:
            if col in self.df.columns:
                self.df[col] = pd.to_numeric(self.df[col], errors="coerce")

        # Fill NaN in numeric columns with 0
        for col in self.df.select_dtypes(include=[np.number]).columns:
            self.df[col].fillna(0, inplace=True)

        logger.info(f"Validation complete: {len(self.df)} rows, {len(self.df.columns)} columns")

    # ------------------------------------------------------------------
    # Schema Detection
    # ------------------------------------------------------------------

    def _detect_schema(self) -> None:
        """Auto-detect column types and roles."""
        self.schema = {
            "columns": {},
            "row_count": len(self.df),
            "date_range": None,
            "categories": {},
        }

        for col in self.df.columns:
            dtype = str(self.df[col].dtype)
            nunique = self.df[col].nunique()
            col_info = {
                "dtype": dtype,
                "nunique": nunique,
                "null_count": int(self.df[col].isna().sum()),
                "role": "unknown",
            }

            # Determine role
            if "date" in col or "time" in col:
                col_info["role"] = "temporal"
            elif dtype in ("float64", "int64"):
                if nunique < 20:
                    col_info["role"] = "discrete_numeric"
                else:
                    col_info["role"] = "measure"
                col_info["min"] = float(self.df[col].min())
                col_info["max"] = float(self.df[col].max())
                col_info["mean"] = float(self.df[col].mean())
            elif dtype == "object" or dtype == "category":
                if nunique <= 50:
                    col_info["role"] = "dimension"
                    col_info["values"] = self.df[col].unique().tolist()[:20]
                else:
                    col_info["role"] = "identifier"

            self.schema["columns"][col] = col_info

        # Date range
        if "date" in self.df.columns:
            self.schema["date_range"] = {
                "min": str(self.df["date"].min().date()),
                "max": str(self.df["date"].max().date()),
            }

        # Categorical summaries
        for col, info in self.schema["columns"].items():
            if info["role"] == "dimension":
                self.schema["categories"][col] = self.df[col].value_counts().to_dict()

    # ------------------------------------------------------------------
    # Feature Engineering
    # ------------------------------------------------------------------

    def _enrich(self) -> None:
        """Add derived columns for analytics."""
        if "date" in self.df.columns:
            self.df["year"] = self.df["date"].dt.year
            self.df["month"] = self.df["date"].dt.month
            self.df["month_name"] = self.df["date"].dt.strftime("%B")
            self.df["quarter"] = self.df["date"].dt.quarter
            self.df["quarter_label"] = "Q" + self.df["quarter"].astype(str)
            self.df["week"] = self.df["date"].dt.isocalendar().week.astype(int)
            self.df["day_of_week"] = self.df["date"].dt.day_name()
            self.df["is_weekend"] = self.df["date"].dt.weekday >= 5

        # Profit margin
        if "revenue" in self.df.columns and "cost" in self.df.columns:
            self.df["profit_margin"] = np.where(
                self.df["revenue"] > 0,
                ((self.df["revenue"] - self.df["cost"]) / self.df["revenue"] * 100).round(2),
                0,
            )

        logger.info("Feature enrichment complete")

    # ------------------------------------------------------------------
    # Text Chunk Generation (for RAG)
    # ------------------------------------------------------------------

    def _build_text_chunks(self) -> None:
        """Build text representations for hybrid search indices."""
        # Row-level chunks
        self.text_chunks = dataframe_to_text_chunks(
            self.df, chunk_type="row", max_rows_per_chunk=30
        )

        # Aggregate-level chunks (monthly, category, region summaries)
        self.aggregate_chunks = dataframe_to_text_chunks(
            self.df, chunk_type="aggregate"
        )

        # Combine for indexing
        self.all_chunks = self.aggregate_chunks + self.text_chunks

        logger.info(
            f"Built {len(self.aggregate_chunks)} aggregate chunks + "
            f"{len(self.text_chunks)} row chunks = {len(self.all_chunks)} total"
        )

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    @property
    def is_loaded(self) -> bool:
        return self._is_loaded

    def get_preview(self, n: int = 20) -> dict:
        """Return a preview of the loaded data."""
        if self.df is None:
            return {"error": "No data loaded"}
        return {
            "columns": list(self.df.columns),
            "dtypes": {col: str(dtype) for col, dtype in self.df.dtypes.items()},
            "shape": list(self.df.shape),
            "head": self.df.head(n).to_dict(orient="records"),
            "schema": self.schema,
        }

    def get_schema_description(self) -> str:
        """Return a text description of the schema for LLM prompts."""
        if not self.schema:
            return "No data loaded."

        lines = [
            f"Dataset: {self.schema['row_count']} rows",
            f"Date range: {self.schema.get('date_range', 'N/A')}",
            "",
            "Columns:",
        ]
        for col, info in self.schema["columns"].items():
            role = info["role"]
            desc = f"  - {col} ({info['dtype']}, role={role})"
            if role == "dimension" and "values" in info:
                vals = info["values"][:10]
                desc += f" values={vals}"
            elif role == "measure":
                desc += f" min={info.get('min')}, max={info.get('max')}, mean={info.get('mean', 0):.2f}"
            lines.append(desc)

        return "\n".join(lines)
