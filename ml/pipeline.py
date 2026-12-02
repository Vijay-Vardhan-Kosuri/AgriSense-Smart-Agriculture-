"""
AgriSense Intelligence - Core ML Data Preprocessing, Validation & EDA Utilities.
Handles:
- Dataset ingestion & schema validation
- Exploratory Data Analysis (EDA) statistics
- Duplicate detection & removal
- Missing-value imputation & statistics
- IQR outlier detection & winsorization
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

ROOT_DIR = Path(__file__).resolve().parent.parent
DATASETS_DIR = ROOT_DIR / "datasets"
ARTIFACTS_DIR = Path(__file__).resolve().parent / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)


def inspect_dataframe(df: pd.DataFrame, target_col: str | None = None) -> dict[str, Any]:
    """Generate comprehensive EDA & data-quality report for a DataFrame."""
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = [c for c in df.columns if c not in numeric_cols]

    missing_by_col = {col: int(df[col].isna().sum()) for col in df.columns}
    total_missing = int(sum(missing_by_col.values()))
    duplicates = int(df.duplicated().sum())

    outlier_counts: dict[str, int] = {}
    numeric_summary: dict[str, dict[str, float]] = {}
    for col in numeric_cols:
        series = df[col].dropna()
        if len(series) == 0:
            continue
        q1, q3 = float(series.quantile(0.25)), float(series.quantile(0.75))
        iqr = q3 - q1
        lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
        outlier_counts[col] = int(((series < lower) | (series > upper)).sum())
        numeric_summary[col] = {
            "min": round(float(series.min()), 4),
            "max": round(float(series.max()), 4),
            "mean": round(float(series.mean()), 4),
            "std": round(float(series.std(ddof=0)), 4),
            "median": round(float(series.median()), 4),
        }

    report: dict[str, Any] = {
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": [str(c) for c in df.columns],
        "dtypes": {str(c): str(df[c].dtype) for c in df.columns},
        "numeric_columns": [str(c) for c in numeric_cols],
        "categorical_columns": [str(c) for c in categorical_cols],
        "total_missing": total_missing,
        "missing_by_column": missing_by_col,
        "duplicate_rows": duplicates,
        "outlier_counts_iqr": outlier_counts,
        "numeric_summary": numeric_summary,
    }
    if target_col and target_col in df.columns:
        if df[target_col].dtype == object or str(df[target_col].dtype) == "category":
            vc = df[target_col].value_counts().to_dict()
            report["target_distribution"] = {str(k): int(v) for k, v in vc.items()}
        else:
            report["target_distribution"] = numeric_summary.get(target_col, {})
    return report
