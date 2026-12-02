"""
AgriSense Intelligence - Crop Recommendation ML Training & Evaluation Pipeline
Trains and compares:
1. RandomForestClassifier (with GridSearchCV hyperparameter tuning)
2. XGBoost Classifier (XGBClassifier if xgboost installed, else HistGradientBoostingClassifier)

Saves the best validated pipeline artifact and full evaluation report.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import GridSearchCV, StratifiedKFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, OneHotEncoder, StandardScaler

from ml.pipeline import ARTIFACTS_DIR, DATASETS_DIR, clean_tabular_dataset, inspect_dataframe, save_json

try:
    from xgboost import XGBClassifier
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False


NUMERIC_FEATURES = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
CATEGORICAL_FEATURES = ["soil_type", "season"]
TARGET_COL = "label"


def train_crop_recommendation(dataset_path: Path | None = None, version: str = "v1.0.0") -> dict[str, Any]:
    src = dataset_path or (DATASETS_DIR / "crop_recommendation.csv")
    raw_df = pd.read_csv(src)

    # Support datasets without soil_type/season by adding defaults ONLY as schema guard for external CSVs
    if "soil_type" not in raw_df.columns:
        raw_df["soil_type"] = "Loamy"
    if "season" not in raw_df.columns:
        raw_df["season"] = "Kharif"

    eda_before = inspect_dataframe(raw_df, target_col=TARGET_COL)
    cleaned_df, cleaning_log = clean_tabular_dataset(
        raw_df,
        required_columns=NUMERIC_FEATURES + CATEGORICAL_FEATURES + [TARGET_COL],
        numeric_columns=NUMERIC_FEATURES,
        categorical_columns=CATEGORICAL_FEATURES,
        clip_outliers=True,
    )

    X = cleaned_df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    le = LabelEncoder()
    y = le.fit_transform(cleaned_df[TARGET_COL].astype(str))

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )

    cv = StratifiedKFold(n_splits=3, shuffle=True, random_state=42)

    return {'status': 'preprocessor_ready', 'train_rows': len(X_train)}
