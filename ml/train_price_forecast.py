"""
AgriSense Intelligence - Mandi Commodity Price Forecasting ML Pipeline
Uses time-aware validation (chronological holdout of the last 21 days per market-commodity)
with lag features, rolling statistics, and seasonal cyclical encoding.
Compares Ridge Regression and RandomForestRegressor.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from ml.pipeline import ARTIFACTS_DIR, DATASETS_DIR, save_json

LAG_COLS = ["lag_1", "lag_3", "lag_7", "lag_14", "rolling_mean_7", "rolling_std_7", "day_sin", "day_cos"]
CAT_COLS = ["commodity", "state"]


def _build_lag_features(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["price_date"] = pd.to_datetime(df["price_date"])
    df = df.sort_values(["market_name", "commodity", "price_date"]).reset_index(drop=True)

    grouped = df.groupby(["market_name", "commodity"])["modal_price_inr"]
    df["lag_1"] = grouped.shift(1)
    df["lag_3"] = grouped.shift(3)
    df["lag_7"] = grouped.shift(7)
    df["lag_14"] = grouped.shift(14)
    df["rolling_mean_7"] = grouped.transform(lambda s: s.shift(1).rolling(7, min_periods=3).mean())
    df["rolling_std_7"] = grouped.transform(lambda s: s.shift(1).rolling(7, min_periods=3).std()).fillna(0.0)

    doy = df["price_date"].dt.dayofyear
    df["day_sin"] = np.sin(2 * np.pi * doy / 365.25)
    df["day_cos"] = np.cos(2 * np.pi * doy / 365.25)

    return df.dropna(subset=["lag_1", "lag_3", "lag_7", "lag_14", "rolling_mean_7"]).reset_index(drop=True)


def train_price_forecasting(dataset_path: Path | None = None, version: str = "v1.0.0") -> dict[str, Any]:
    src = dataset_path or (DATASETS_DIR / "mandi_prices_india.csv")
    raw_df = pd.read_csv(src)
    feat_df = _build_lag_features(raw_df)

    # Time-aware chronological split (no data leakage): last 21 days held out for evaluation
    max_date = feat_df["price_date"].max()
    cutoff = max_date - pd.Timedelta(days=21)
    train_df = feat_df[feat_df["price_date"] <= cutoff]
    test_df = feat_df[feat_df["price_date"] > cutoff]

    X_train = train_df[LAG_COLS + CAT_COLS]
    y_train = train_df["modal_price_inr"].astype(float)
    X_test = test_df[LAG_COLS + CAT_COLS]
    y_test = test_df["modal_price_inr"].astype(float)

    prep = ColumnTransformer([
        ("num", StandardScaler(), LAG_COLS),
        ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CAT_COLS),
    ])

    candidates = {
        "RidgeTimeSeries": Pipeline([("prep", prep), ("reg", Ridge(alpha=1.0))]),
        "RandomForestTimeSeries": Pipeline([
            ("prep", prep),
            ("reg", RandomForestRegressor(n_estimators=150, max_depth=14, random_state=42, n_jobs=-1)),
        ]),
    }

    comparison: dict[str, Any] = {}
    best_name = ""
    best_model = None
    best_mae = 1e12

    for name, model in candidates.items():
        model.fit(X_train, y_train)
        preds = model.predict(X_test)
        mae = float(mean_absolute_error(y_test, preds))
        rmse = float(np.sqrt(mean_squared_error(y_test, preds)))
        r2 = float(r2_score(y_test, preds))
        mape = float(np.mean(np.abs((y_test - preds) / np.maximum(y_test, 1.0))) * 100.0)
        comparison[name] = {
            "mae_inr": round(mae, 2),
            "rmse_inr": round(rmse, 2),
            "r2": round(r2, 4),
            "mape_percent": round(mape, 2),
        }
        if mae < best_mae:
            best_mae = mae
            best_name = name
            best_model = model

    # Refit selected model on full feature dataset for forward forecasting
    best_model.fit(feat_df[LAG_COLS + CAT_COLS], feat_df["modal_price_inr"].astype(float))

    artifact = {
        "model": best_model,
        "lag_cols": LAG_COLS,
        "cat_cols": CAT_COLS,
        "model_name": best_name,
        "version": version,
        "test_mae_inr": round(best_mae, 2),
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    artifact_path = ARTIFACTS_DIR / "price_forecaster.joblib"
    joblib.dump(artifact, artifact_path)

    evaluation = {
        "task": "mandi_price_forecasting",
        "version": version,
        "dataset_path": str(src),
        "validation_strategy": "Chronological 21-day time-aware holdout",
        "train_samples": int(len(train_df)),
        "test_samples": int(len(test_df)),
        "selected_model": best_name,
        "model_comparison": comparison,
        "artifact_path": str(artifact_path),
        "trained_at": artifact["trained_at"],
    }
    save_json(evaluation, ARTIFACTS_DIR / "price_evaluation.json")
    return evaluation


def forecast_series(
    history_prices: list[float],
    last_date_str: str,
    commodity: str,
    state: str,
    horizon_days: int = 14,
) -> list[dict[str, Any]]:
    """Iteratively forecast future mandi prices from actual historical prices."""
    artifact = joblib.load(ARTIFACTS_DIR / "price_forecaster.joblib")
    model = artifact["model"]
    mae = float(artifact.get("test_mae_inr", 120.0))

    series = list(history_prices[-30:])
    if len(series) < 14:
        pad = [series[0]] * (14 - len(series))
        series = pad + series

    last_dt = datetime.fromisoformat(last_date_str).date()
    forecasts = []
    for step in range(1, horizon_days + 1):
        target_dt = last_dt + timedelta(days=step)
        doy = target_dt.timetuple().tm_yday
        row = pd.DataFrame([{
            "lag_1": series[-1],
            "lag_3": series[-3],
            "lag_7": series[-7],
            "lag_14": series[-14],
            "rolling_mean_7": float(np.mean(series[-7:])),
            "rolling_std_7": float(np.std(series[-7:])),
            "day_sin": float(np.sin(2 * np.pi * doy / 365.25)),
            "day_cos": float(np.cos(2 * np.pi * doy / 365.25)),
            "commodity": commodity,
            "state": state,
        }])
        pred = float(model.predict(row)[0])
        pred = max(100.0, round(pred, 2))
        band = round(mae * (1.0 + 0.08 * step), 2)
        forecasts.append({
            "forecast_date": target_dt.isoformat(),
            "predicted_modal_price_inr": pred,
            "lower_bound_inr": round(max(50.0, pred - band), 2),
            "upper_bound_inr": round(pred + band, 2),
            "price_type": "FORECASTED_FUTURE_PRICE",
            "model_version": artifact["version"],
        })
        series.append(pred)
    return forecasts


if __name__ == "__main__":
    res = train_price_forecasting()
    print(f"Best Price Model: {res['selected_model']} -> {res['model_comparison'][res['selected_model']]}")
