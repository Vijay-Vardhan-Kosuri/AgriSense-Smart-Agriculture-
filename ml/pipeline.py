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


def clean_tabular_dataset(
    df: pd.DataFrame,
    required_columns: list[str],
    numeric_columns: list[str],
    categorical_columns: list[str],
    clip_outliers: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Validate schema, drop duplicates, impute missing values, and optionally winsorize outliers."""
    missing_cols = [c for c in required_columns if c not in df.columns]
    if missing_cols:
        raise ValueError(f"Dataset missing required columns: {missing_cols}")

    before_rows = len(df)
    cleaned = df.drop_duplicates().copy()
    dups_removed = before_rows - len(cleaned)

    imputed_counts: dict[str, int] = {}
    for col in numeric_columns:
        cleaned[col] = pd.to_numeric(cleaned[col], errors="coerce")
        na_cnt = int(cleaned[col].isna().sum())
        if na_cnt > 0:
            cleaned[col] = cleaned[col].fillna(cleaned[col].median())
            imputed_counts[col] = na_cnt

    for col in categorical_columns:
        na_cnt = int(cleaned[col].isna().sum())
        if na_cnt > 0:
            mode_val = cleaned[col].mode()
            fill_val = mode_val.iloc[0] if len(mode_val) > 0 else "Unknown"
            cleaned[col] = cleaned[col].fillna(fill_val)
            imputed_counts[col] = na_cnt

    clipped_cols: dict[str, int] = {}
    if clip_outliers:
        for col in numeric_columns:
            q1, q3 = cleaned[col].quantile(0.25), cleaned[col].quantile(0.75)
            iqr = q3 - q1
            if iqr > 0:
                lower, upper = q1 - 2.5 * iqr, q3 + 2.5 * iqr
                outliers = int(((cleaned[col] < lower) | (cleaned[col] > upper)).sum())
                if outliers > 0:
                    cleaned[col] = cleaned[col].clip(lower=lower, upper=upper)
                    clipped_cols[col] = outliers

    cleaning_log = {
        "rows_before": int(before_rows),
        "rows_after": int(len(cleaned)),
        "duplicates_removed": int(dups_removed),
        "imputed_values": imputed_counts,
        "outliers_winsorized": clipped_cols,
    }
    return cleaned, cleaning_log


def save_json(data: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)
