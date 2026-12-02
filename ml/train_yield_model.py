"""
AgriSense Intelligence - Crop Yield Prediction ML Training & Evaluation Pipeline
Compares:
1. LinearRegression (Baseline)
2. RandomForestRegressor
3. XGBoost Regressor (XGBRegressor if installed, else HistGradientBoostingRegressor)

Evaluates MAE, RMSE, R2, and empirical residual std for uncertainty intervals.
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.pipeline import ARTIFACTS_DIR, DATASETS_DIR, clean_tabular_dataset, inspect_dataframe, save_json

try:
    from xgboost import XGBRegressor
    HAS_XGBOOST = True
except ImportError:
    HAS_XGBOOST = False

NUMERIC_FEATURES = [
    "N",
    "P",
    "K",
    "ph",
    "rainfall",
    "temperature",
    "humidity",
    "irrigation_available",
    "area_ha",
    "historical_regional_yield",
]
CATEGORICAL_FEATURES = ["state", "crop", "season", "soil_type"]
TARGET_COL = "yield_t_per_ha"


def train_yield_prediction(dataset_path: Path | None = None, version: str = "v1.0.0") -> dict[str, Any]:
    src = dataset_path or (DATASETS_DIR / "crop_yield_india.csv")
    raw_df = pd.read_csv(src)

    eda_before = inspect_dataframe(raw_df, target_col=TARGET_COL)
    cleaned_df, cleaning_log = clean_tabular_dataset(
        raw_df,
        required_columns=NUMERIC_FEATURES + CATEGORICAL_FEATURES + [TARGET_COL],
        numeric_columns=NUMERIC_FEATURES + [TARGET_COL],
        categorical_columns=CATEGORICAL_FEATURES,
        clip_outliers=False,  # Preserve genuine high-yield crops like Sugarcane & Banana
    )

    X = cleaned_df[NUMERIC_FEATURES + CATEGORICAL_FEATURES]
    y = cleaned_df[TARGET_COL].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=cleaned_df["crop"]
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )

    lin_pipe = Pipeline([("prep", preprocessor), ("reg", LinearRegression())])
    rf_pipe = Pipeline([
        ("prep", preprocessor),
        ("reg", RandomForestRegressor(n_estimators=180, max_depth=18, random_state=42, n_jobs=-1)),
    ])
    if HAS_XGBOOST:
        boost_name = "XGBRegressor"
        boost_reg = XGBRegressor(n_estimators=220, max_depth=6, learning_rate=0.07, random_state=42)
    else:
        boost_name = "HistGradientBoostingRegressor"
        boost_reg = HistGradientBoostingRegressor(max_iter=220, max_depth=8, learning_rate=0.07, random_state=42)
    boost_pipe = Pipeline([("prep", preprocessor), ("reg", boost_reg)])

    candidates = {
        "LinearRegression": lin_pipe,
        "RandomForestRegressor": rf_pipe,
        boost_name: boost_pipe,
    }

    comparison: dict[str, Any] = {}
    best_name = ""
    best_model = None
    best_r2 = -1e9
    best_rmse = 1e9

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))
        comparison[name] = {
            "mae": round(mae, 4),
            "rmse": round(rmse, 4),
            "r2": round(r2, 4),
        }
        if r2 > best_r2:
            best_r2 = r2
            best_rmse = rmse
            best_name = name
            best_model = model

    # Per-crop relative residual std for realistic confidence intervals across different crop scales
    best_preds = best_model.predict(X_test)
    test_eval = pd.DataFrame({"crop": X_test["crop"].values, "y_true": y_test.values, "y_pred": best_preds})
    crop_rel_std: dict[str, float] = {}
    for crop_name, grp in test_eval.groupby("crop"):
        rel_err = (grp["y_true"] - grp["y_pred"]) / np.maximum(grp["y_pred"], 0.25)
        crop_rel_std[str(crop_name)] = round(float(max(0.05, np.std(rel_err))), 4)

    # Feature importance from RandomForest
    prep_fitted = rf_pipe.named_steps["prep"]
    feat_names = list(NUMERIC_FEATURES) + list(
        prep_fitted.named_transformers_["cat"].get_feature_names_out(CATEGORICAL_FEATURES)
    )
    imps = rf_pipe.named_steps["reg"].feature_importances_
    feature_importance = sorted(
        [{"feature": f, "importance": round(float(i), 4)} for f, i in zip(feat_names, imps)],
        key=lambda x: x["importance"],
        reverse=True,
    )[:12]

    artifact = {
        "model": best_model,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "model_name": best_name,
        "version": version,
        "overall_rmse": round(best_rmse, 4),
        "crop_relative_std": crop_rel_std,
        "feature_importance": feature_importance,
        "known_crops": sorted(cleaned_df["crop"].unique().tolist()),
        "known_states": sorted(cleaned_df["state"].unique().tolist()),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    artifact_path = ARTIFACTS_DIR / "yield_predictor.joblib"
    joblib.dump(artifact, artifact_path)

    evaluation = {
        "task": "yield_prediction",
        "version": version,
        "dataset_path": str(src),
        "xgboost_native_used": HAS_XGBOOST,
        "eda": eda_before,
        "cleaning_log": cleaning_log,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "selected_model": best_name,
        "model_comparison": comparison,
        "feature_importance": feature_importance,
        "artifact_path": str(artifact_path),
        "trained_at": artifact["trained_at"],
    }
    save_json(evaluation, ARTIFACTS_DIR / "yield_evaluation.json")
    return evaluation


if __name__ == "__main__":
    res = train_yield_prediction()
    print(f"Best Yield Model: {res['selected_model']} -> {res['model_comparison'][res['selected_model']]}")
