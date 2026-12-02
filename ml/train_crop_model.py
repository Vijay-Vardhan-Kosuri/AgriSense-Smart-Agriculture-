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

    # Model 1: Random Forest Classifier with hyperparameter tuning
    rf_pipe = Pipeline([
        ("prep", preprocessor),
        ("clf", RandomForestClassifier(random_state=42, n_jobs=-1)),
    ])
    rf_grid = GridSearchCV(
        rf_pipe,
        param_grid={
            "clf__n_estimators": [120, 200],
            "clf__max_depth": [14, None],
            "clf__min_samples_split": [2, 4],
        },
        cv=cv,
        scoring="f1_macro",
        n_jobs=-1,
    )
    rf_grid.fit(X_train, y_train)
    best_rf = rf_grid.best_estimator_

    # Model 2: XGBoost Classifier (or HistGradientBoostingClassifier when xgboost unavailable)
    if HAS_XGBOOST:
        boost_name = "XGBClassifier"
        boost_estimator = XGBClassifier(
            random_state=42,
            eval_metric="mlogloss",
            n_estimators=180,
            max_depth=6,
            learning_rate=0.08,
        )
    else:
        boost_name = "HistGradientBoostingClassifier"
        boost_estimator = HistGradientBoostingClassifier(
            random_state=42,
            max_iter=180,
            max_depth=8,
            learning_rate=0.08,
        )

    boost_pipe = Pipeline([
        ("prep", preprocessor),
        ("clf", boost_estimator),
    ])
    boost_pipe.fit(X_train, y_train)

    candidates = {
        "RandomForestClassifier": (best_rf, rf_grid.best_params_),
        boost_name: (boost_pipe, {"learning_rate": 0.08, "max_depth": 6 if HAS_XGBOOST else 8}),
    }

    comparison: dict[str, Any] = {}
    best_model_name = ""
    best_model = None
    best_f1 = -1.0

    for name, (model, params) in candidates.items():
        preds = model.predict(X_test)
        acc = float(accuracy_score(y_test, preds))
        prec = float(precision_score(y_test, preds, average="macro", zero_division=0))
        rec = float(recall_score(y_test, preds, average="macro", zero_division=0))
        f1 = float(f1_score(y_test, preds, average="macro", zero_division=0))
        cm = confusion_matrix(y_test, preds).tolist()
        comparison[name] = {
            "accuracy": round(acc, 4),
            "precision_macro": round(prec, 4),
            "recall_macro": round(rec, 4),
            "f1_macro": round(f1, 4),
            "best_params": {k: str(v) for k, v in params.items()},
            "confusion_matrix_shape": [len(cm), len(cm[0]) if cm else 0],
            "confusion_matrix": cm,
        }
        if f1 > best_f1:
            best_f1 = f1
            best_model_name = name
            best_model = model

    # Feature importances from RandomForest (always interpretable)
    prep_fitted = best_rf.named_steps["prep"]
    feature_names = list(NUMERIC_FEATURES) + list(
        prep_fitted.named_transformers_["cat"].get_feature_names_out(CATEGORICAL_FEATURES)
    )
    importances = best_rf.named_steps["clf"].feature_importances_
    feature_importance_ranking = sorted(
        [{"feature": f, "importance": round(float(imp), 4)} for f, imp in zip(feature_names, importances)],
        key=lambda x: x["importance"],
        reverse=True,
    )

    best_preds = best_model.predict(X_test)
    per_class_report = classification_report(
        y_test, best_preds, target_names=list(le.classes_), output_dict=True, zero_division=0
    )

    artifact = {
        "model": best_model,
        "label_encoder": le,
        "numeric_features": NUMERIC_FEATURES,
        "categorical_features": CATEGORICAL_FEATURES,
        "classes": list(le.classes_),
        "model_name": best_model_name,
        "version": version,
        "feature_importance": feature_importance_ranking[:12],
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    artifact_path = ARTIFACTS_DIR / "crop_recommender.joblib"
    joblib.dump(artifact, artifact_path)

    evaluation = {
        "task": "crop_recommendation",
        "version": version,
        "dataset_path": str(src),
        "xgboost_native_used": HAS_XGBOOST,
        "eda": eda_before,
        "cleaning_log": cleaning_log,
        "train_samples": int(len(X_train)),
        "test_samples": int(len(X_test)),
        "selected_model": best_model_name,
        "model_comparison": comparison,
        "feature_importance": feature_importance_ranking[:12],
        "per_class_f1": {
            cls: round(float(per_class_report[cls]["f1-score"]), 4)
            for cls in le.classes_
            if cls in per_class_report
        },
        "artifact_path": str(artifact_path),
        "trained_at": artifact["trained_at"],
    }
    save_json(evaluation, ARTIFACTS_DIR / "crop_evaluation.json")
    return evaluation


if __name__ == "__main__":
    res = train_crop_recommendation()
    print(f"Best Crop Model: {res['selected_model']} -> {res['model_comparison'][res['selected_model']]}")
