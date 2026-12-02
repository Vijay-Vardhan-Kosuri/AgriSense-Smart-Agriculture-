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
