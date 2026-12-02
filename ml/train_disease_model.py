"""
AgriSense Intelligence - Plant Leaf Disease Computer Vision Training & Evaluation Pipeline
Supports:
- Standard PlantVillage directory layout (<root>/<Crop___Disease>/*.jpg|png)
- Built-in calibrated botanical leaf specimen dataset in datasets/leaf_samples/

Extracts 52-dimensional multi-scale visual features:
- RGB & HSV channel statistics (mean, std, quantiles)
- Excess Green Index (ExG = 2G - R - B) vegetation ratio & chlorophyll index
- Necrotic brown / chlorotic yellow lesion pixel fractions
- Spatial 3x3 grid color distribution
- Edge density & Laplacian focus / blurriness score for image-quality gating

Trains and compares:
1. Neural Network Classifier (MLPClassifier / PyTorch CNN when torch installed)
2. RandomForestClassifier
"""

from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import joblib
import numpy as np
from PIL import Image
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import LabelEncoder, StandardScaler

from ml.pipeline import ARTIFACTS_DIR, DATASETS_DIR, save_json


def _rgb_to_hsv_arrays(arr: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    norm = arr.astype(np.float32) / 255.0
    r, g, b = norm[:, :, 0], norm[:, :, 1], norm[:, :, 2]
    cmax = np.max(norm, axis=2)
    cmin = np.min(norm, axis=2)
    delta = cmax - cmin

    h = np.zeros_like(cmax)
    mask = delta > 1e-5
    r_m = mask & (cmax == r)
    g_m = mask & (cmax == g)
    b_m = mask & (cmax == b)
    h[r_m] = (60.0 * (((g[r_m] - b[r_m]) / delta[r_m]) % 6.0))
    h[g_m] = (60.0 * (((b[g_m] - r[g_m]) / delta[g_m]) + 2.0))
    h[b_m] = (60.0 * (((r[b_m] - g[b_m]) / delta[b_m]) + 4.0))
    h = h / 360.0

    s = np.where(cmax > 1e-5, delta / cmax, 0.0)
    v = cmax
    return h, s, v


def assess_image_quality(img: Image.Image) -> dict[str, Any]:
    """Compute resolution, sharpness (Laplacian variance), and vegetation-like chromatic presence."""
    width, height = img.size
    rgb = img.convert("RGB").resize((128, 128))
    arr = np.asarray(rgb, dtype=np.float32)
    gray = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]

    # Discrete Laplacian for blur/sharpness check
    lap = (
        gray[:-2, 1:-1]
        + gray[2:, 1:-1]
        + gray[1:-1, :-2]
        + gray[1:-1, 2:]
        - 4.0 * gray[1:-1, 1:-1]
    )
    sharpness = float(np.var(lap))

    # Vegetation / botanical pigment mask (green or yellow-brown plant tissue vs pure gray/blue/white)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    exg = 2.0 * g - r - b
    green_fraction = float(np.mean(exg > 15.0))
    warm_plant_fraction = float(np.mean((r > b + 12.0) & (g > b * 0.85)))
    plant_fraction = max(green_fraction, warm_plant_fraction * 0.7)

    warnings = []
    if width < 64 or height < 64:
        warnings.append("Image resolution is very low (< 64px); upload a clearer leaf photo.")
    if sharpness < 18.0:
        warnings.append("Image appears blurry or low-contrast; focus closely on the leaf surface.")
    if green_fraction < 0.06 and plant_fraction < 0.10:
        warnings.append("Low green/plant tissue detected; ensure the leaf fills the frame.")

    return {
        "width": int(width),
        "height": int(height),
        "sharpness_laplacian": round(sharpness, 2),
        "green_tissue_ratio": round(green_fraction, 4),
        "is_low_quality": len(warnings) > 0,
        "quality_warnings": warnings,
    }


def extract_leaf_features(img: Image.Image) -> np.ndarray:
    """Extract deterministic 52-D botanical color, lesion, texture, and spatial grid features."""
    rgb = img.convert("RGB").resize((128, 128))
    arr = np.asarray(rgb, dtype=np.float32)
    r, g, b = arr[:, :, 0], arr[:, :, 1], arr[:, :, 2]
    h, s, v = _rgb_to_hsv_arrays(arr)

    # Plant foreground mask (separates leaf from bright/neutral background)
    exg = 2.0 * g - r - b
    leaf_mask = (exg > 8.0) | ((r > b + 18.0) & (v < 0.82))
    if np.sum(leaf_mask) < 50:
        leaf_mask = np.ones((128, 128), dtype=bool)

    feats: list[float] = []

    # 1. Global & leaf-masked RGB stats (12 features)
    for ch in (r, g, b):
        vals = ch[leaf_mask]
        feats.extend([float(np.mean(vals)) / 255.0, float(np.std(vals)) / 255.0])
    for ch in (r, g, b):
        vals = ch[leaf_mask]
        feats.extend([float(np.percentile(vals, 15)) / 255.0, float(np.percentile(vals, 85)) / 255.0])

    # 2. HSV stats on leaf region (6 features)
    for ch in (h, s, v):
        vals = ch[leaf_mask]
        feats.extend([float(np.mean(vals)), float(np.std(vals))])

    # 3. Agronomic lesion & chlorosis indicators (8 features)
    leaf_h = h[leaf_mask]
    leaf_s = s[leaf_mask]
    leaf_v = v[leaf_mask]
    leaf_exg = exg[leaf_mask]

    healthy_green = float(np.mean((leaf_h >= 0.20) & (leaf_h <= 0.45) & (leaf_s > 0.22)))
    chlorotic_yellow = float(np.mean((leaf_h >= 0.10) & (leaf_h < 0.20) & (leaf_s > 0.25)))
    necrotic_brown = float(np.mean((leaf_h >= 0.02) & (leaf_h < 0.12) & (leaf_v < 0.65)))
    dark_spot = float(np.mean(leaf_v < 0.30))
    pale_mildew = float(np.mean((leaf_s < 0.18) & (leaf_v > 0.65)))
    mean_exg = float(np.mean(leaf_exg)) / 255.0
    std_exg = float(np.std(leaf_exg)) / 255.0
    leaf_coverage = float(np.mean(leaf_mask))
    feats.extend([
        healthy_green, chlorotic_yellow, necrotic_brown, dark_spot,
        pale_mildew, mean_exg, std_exg, leaf_coverage,
    ])

    # 4. Texture / gradient energy on grayscale leaf (5 features)
    gray = (0.299 * r + 0.587 * g + 0.114 * b) / 255.0
    gx = np.abs(np.diff(gray, axis=1, prepend=gray[:, :1]))
    gy = np.abs(np.diff(gray, axis=0, prepend=gray[:1, :]))
    grad = np.sqrt(gx ** 2 + gy ** 2)
    grad_leaf = grad[leaf_mask]
    feats.extend([
        float(np.mean(grad_leaf)),
        float(np.std(grad_leaf)),
        float(np.percentile(grad_leaf, 90)),
        float(np.mean(grad_leaf > 0.08)),
        float(np.mean(grad_leaf > 0.16)),
    ])

    # 5. Spatial 3x3 grid greenness & darkness (18 features)
    step = 42
    for row_i in range(3):
        for col_i in range(3):
            patch_exg = exg[row_i * step:(row_i + 1) * step, col_i * step:(col_i + 1) * step]
            patch_v = v[row_i * step:(row_i + 1) * step, col_i * step:(col_i + 1) * step]
            feats.append(float(np.mean(patch_exg)) / 255.0)
            feats.append(float(np.mean(patch_v < 0.38)))

    # 6. Hue histogram (3 coarse bins: brown/red, yellow/olive, green)
    feats.append(float(np.mean((leaf_h < 0.11))))
    feats.append(float(np.mean((leaf_h >= 0.11) & (leaf_h < 0.22))))
    feats.append(float(np.mean((leaf_h >= 0.22) & (leaf_h <= 0.48))))

    return np.array(feats, dtype=np.float32)
