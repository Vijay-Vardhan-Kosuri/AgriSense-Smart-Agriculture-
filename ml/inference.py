"""
AgriSense Intelligence - Unified ML Runtime Inference Service
Loads trained .joblib artifacts from ml/artifacts/ (never hardcodes predictions).
Provides transparent confidence scores, feature contributions, input validation,
and uncertainty warnings.
"""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from PIL import Image

from ml.pipeline import ARTIFACTS_DIR
from ml.train_disease_model import assess_image_quality, extract_leaf_features
from ml.train_price_forecast import forecast_series  # re-exported


@lru_cache(maxsize=4)
def _load_artifact(filename: str) -> dict[str, Any]:
    path = ARTIFACTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(
            f"Trained model artifact '{filename}' not found at {path}. "
            "Run ml/train_*.py before requesting predictions."
        )
    return joblib.load(path)


def clear_artifact_cache() -> None:
    _load_artifact.cache_clear()


def get_evaluation_summary() -> dict[str, Any]:
    reports = {}
    for key, fname in [
        ("crop_recommendation", "crop_evaluation.json"),
        ("yield_prediction", "yield_evaluation.json"),
        ("plant_disease_detection", "disease_evaluation.json"),
        ("mandi_price_forecasting", "price_evaluation.json"),
    ]:
        fpath = ARTIFACTS_DIR / fname
        if fpath.exists():
            with open(fpath, "r", encoding="utf-8") as fh:
                reports[key] = json.load(fh)
    return reports


def predict_crop(params: dict[str, Any], top_k: int = 5) -> dict[str, Any]:
    artifact = _load_artifact("crop_recommender.joblib")
    model = artifact["model"]
    le = artifact["label_encoder"]

    required_num = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
    missing_fields = [f for f in required_num if params.get(f) is None]
    limitations = []
    if missing_fields:
        raise ValueError(f"Essential soil/weather parameters missing: {missing_fields}")

    soil_type = params.get("soil_type") or "Loamy"
    season = params.get("season") or "Kharif"
    if not params.get("soil_type"):
        limitations.append("Soil type not specified; defaulted to 'Loamy' for categorical encoding.")
    if not params.get("season"):
        limitations.append("Season not specified; defaulted to 'Kharif' for seasonal encoding.")

    row = pd.DataFrame([{
        "N": float(params["N"]),
        "P": float(params["P"]),
        "K": float(params["K"]),
        "temperature": float(params["temperature"]),
        "humidity": float(params["humidity"]),
        "ph": float(params["ph"]),
        "rainfall": float(params["rainfall"]),
        "soil_type": str(soil_type),
        "season": str(season),
    }])

    probs = model.predict_proba(row)[0]
    indices = np.argsort(probs)[::-1][:top_k]

    recommendations = []
    for rank, idx in enumerate(indices, start=1):
        crop_name = str(le.inverse_transform([idx])[0])
        confidence = round(float(probs[idx]) * 100.0, 2)
        recommendations.append({
            "rank": rank,
            "crop": crop_name,
            "confidence_percent": confidence,
            "suitability_band": (
                "High" if confidence >= 45 else "Moderate" if confidence >= 20 else "Low"
            ),
        })

    # Parameter explanation relative to input values
    explanations = [
        {"parameter": "Nitrogen (N)", "value": float(params["N"]), "unit": "kg/ha"},
        {"parameter": "Phosphorus (P)", "value": float(params["P"]), "unit": "kg/ha"},
        {"parameter": "Potassium (K)", "value": float(params["K"]), "unit": "kg/ha"},
        {"parameter": "Soil pH", "value": float(params["ph"]), "unit": "pH"},
        {"parameter": "Temperature", "value": float(params["temperature"]), "unit": "°C"},
        {"parameter": "Humidity", "value": float(params["humidity"]), "unit": "%"},
        {"parameter": "Rainfall", "value": float(params["rainfall"]), "unit": "mm"},
    ]

    return {
        "top_crop": recommendations[0]["crop"],
        "top_confidence_percent": recommendations[0]["confidence_percent"],
        "recommendations": recommendations,
        "contributing_features": artifact.get("feature_importance", [])[:6],
        "input_summary": explanations,
        "limitations": limitations,
        "model_name": artifact["model_name"],
        "model_version": artifact["version"],
    }


def predict_yield(params: dict[str, Any]) -> dict[str, Any]:
    artifact = _load_artifact("yield_predictor.joblib")
    model = artifact["model"]

    crop = str(params["crop"])
    area_ha = float(params.get("area_ha") or 1.0)
    hist_yield = params.get("historical_regional_yield")
    limitations = []
    if hist_yield is None:
        # Use conservative neutral baseline only when user didn't provide regional yield, and disclose it
        hist_yield = 3.0 if crop not in {"Sugarcane", "Banana", "Watermelon"} else 35.0
        limitations.append("Historical regional yield was not provided; used baseline crop reference.")

    row = pd.DataFrame([{
        "state": str(params.get("state") or "Telangana"),
        "crop": crop,
        "season": str(params.get("season") or "Kharif"),
        "soil_type": str(params.get("soil_type") or "Loamy"),
        "N": float(params["N"]),
        "P": float(params["P"]),
        "K": float(params["K"]),
        "ph": float(params["ph"]),
        "rainfall": float(params["rainfall"]),
        "temperature": float(params["temperature"]),
        "humidity": float(params["humidity"]),
        "irrigation_available": int(bool(params.get("irrigation_available", True))),
        "area_ha": area_ha,
        "historical_regional_yield": float(hist_yield),
    }])

    pred_per_ha = max(0.2, float(model.predict(row)[0]))
    rel_std = float(artifact.get("crop_relative_std", {}).get(crop, 0.12))
    margin = pred_per_ha * 1.645 * rel_std  # ~90% empirical interval
    ci_low = max(0.1, round(pred_per_ha - margin, 2))
    ci_high = round(pred_per_ha + margin, 2)
    total_production = round(pred_per_ha * area_ha, 2)

    if crop not in artifact.get("known_crops", []):
        limitations.append(f"Crop '{crop}' was outside training crop categories; estimate carries higher uncertainty.")

    return {
        "crop": crop,
        "predicted_yield_t_per_ha": round(pred_per_ha, 2),
        "estimated_total_production_tonnes": total_production,
        "area_ha": round(area_ha, 2),
        "confidence_interval_90_t_per_ha": [ci_low, ci_high],
        "historical_regional_yield_t_per_ha": round(float(hist_yield), 2),
        "variance_vs_historical_percent": round(((pred_per_ha - float(hist_yield)) / max(float(hist_yield), 0.1)) * 100.0, 2),
        "influencing_factors": artifact.get("feature_importance", [])[:6],
        "limitations": limitations,
        "disclaimer": "Estimate only based on historical training data and supplied parameters — not a guaranteed harvest outcome.",
        "model_name": artifact["model_name"],
        "model_version": artifact["version"],
    }


def predict_disease(image_path: Path) -> dict[str, Any]:
    artifact = _load_artifact("disease_classifier.joblib")
    model = artifact["model"]
    le = artifact["label_encoder"]

    with Image.open(image_path) as im:
        quality = assess_image_quality(im)
        feats = extract_leaf_features(im).reshape(1, -1)

    probs = model.predict_proba(feats)[0]
    top_indices = np.argsort(probs)[::-1][:3]

    top_predictions = []
    for idx in top_indices:
        raw_cls = str(le.inverse_transform([idx])[0])
        parts = raw_cls.split("___")
        crop_name = parts[0] if len(parts) > 0 else "Unknown"
        cond_name = parts[1].replace("_", " ") if len(parts) > 1 else raw_cls
        top_predictions.append({
            "class_key": raw_cls,
            "crop": crop_name,
            "condition": cond_name,
            "probability_percent": round(float(probs[idx]) * 100.0, 2),
        })

    best = top_predictions[0]
    low_confidence = best["probability_percent"] < 60.0
    uncertainty_warning = None
    if quality["is_low_quality"] or low_confidence:
        reasons = list(quality["quality_warnings"])
        if low_confidence:
            reasons.append(
                f"Model confidence is moderate/low ({best['probability_percent']}%). "
                "Request an Agronomist review before applying chemical treatments."
            )
        uncertainty_warning = " ".join(reasons)

    return {
        "detected_crop": best["crop"],
        "possible_condition": best["condition"],
        "is_healthy": best["condition"].lower() == "healthy",
        "confidence_percent": best["probability_percent"],
        "top_predictions": top_predictions,
        "image_quality": quality,
        "uncertainty_warning": uncertainty_warning,
        "requires_expert_review": bool(uncertainty_warning or best["condition"].lower() != "healthy"),
        "disclaimer": "Automated computer-vision screening result only — never treat as a definitive laboratory diagnosis.",
        "model_name": artifact["model_name"],
        "model_version": artifact["version"],
        "dataset_source": artifact.get("dataset_source", "PlantVillage-Calibrated"),
    }
