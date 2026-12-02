"""
AgriSense Intelligence - Dataset Preparation & Validation Script
Prepares agronomically calibrated Indian agricultural datasets for:
1. Crop Recommendation (NPK, temperature, humidity, pH, rainfall, soil_type, season)
2. Crop Yield Prediction (State, District, Crop, Season, Soil, Weather, Irrigation, Area -> Yield t/ha)
3. Mandi Market Prices (APMC Markets across Indian states, multi-month historical series)
4. Plant Disease Specimen Dataset (Botanical spectral-lesion leaf images + PlantVillage directory support)

Note: External Kaggle/ICAR/AGMARKNET/PlantVillage datasets placed in datasets/ are
automatically prioritized by the ML training scripts when available.
"""

import csv
import math
import os
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
from PIL import Image, ImageDraw, ImageFilter

BASE_DIR = Path(__file__).resolve().parent
LEAF_DIR = BASE_DIR / "leaf_samples"

# Agronomic crop profiles grounded in ICAR / Indian farming guidelines
# Format: (N_mean, N_std, P_mean, P_std, K_mean, K_std, temp_mean, temp_std,
#          hum_mean, hum_std, ph_mean, ph_std, rain_mean, rain_std, soil_types, seasons)
CROP_PROFILES = {
    "Rice": (85, 14, 45, 9, 42, 8, 25.0, 2.5, 82.0, 5.0, 6.2, 0.5, 210.0, 45.0, ["Alluvial", "Clay", "Loamy"], ["Kharif", "Rabi"]),
    "Maize": (82, 12, 48, 8, 28, 6, 23.5, 2.8, 65.0, 7.0, 6.3, 0.4, 95.0, 22.0, ["Loamy", "Alluvial", "Red"], ["Kharif", "Rabi"]),
    "Wheat": (95, 14, 52, 8, 45, 7, 18.0, 2.5, 58.0, 6.0, 6.8, 0.4, 65.0, 18.0, ["Alluvial", "Loamy", "Black"], ["Rabi"]),
    "Cotton": (115, 16, 48, 9, 32, 7, 27.5, 2.5, 68.0, 7.0, 7.1, 0.5, 85.0, 22.0, ["Black", "Alluvial", "Red"], ["Kharif"]),
    "Chickpea": (40, 8, 66, 9, 78, 10, 19.5, 2.5, 45.0, 6.0, 7.2, 0.4, 55.0, 14.0, ["Black", "Loamy", "Alluvial"], ["Rabi"]),
    "Pigeonpea": (25, 7, 62, 8, 24, 5, 27.0, 3.0, 55.0, 8.0, 6.4, 0.5, 115.0, 28.0, ["Red", "Black", "Loamy"], ["Kharif"]),
    "Mungbean": (22, 6, 46, 7, 22, 5, 28.5, 2.2, 72.0, 6.0, 6.6, 0.4, 58.0, 12.0, ["Loamy", "Sandy", "Red"], ["Kharif", "Zaid"]),
    "Blackgram": (38, 8, 65, 8, 24, 5, 29.0, 2.5, 65.0, 6.0, 6.9, 0.4, 72.0, 14.0, ["Black", "Loamy", "Red"], ["Kharif", "Rabi"]),
    "Lentil": (20, 6, 68, 8, 22, 4, 21.0, 2.5, 58.0, 6.0, 6.8, 0.4, 48.0, 10.0, ["Loamy", "Alluvial"], ["Rabi"]),
    "Groundnut": (30, 8, 55, 8, 42, 7, 27.0, 2.3, 62.0, 6.5, 6.4, 0.4, 80.0, 18.0, ["Sandy", "Red", "Loamy"], ["Kharif", "Rabi"]),
    "Soybean": (35, 8, 60, 8, 38, 6, 25.5, 2.2, 70.0, 6.0, 6.5, 0.4, 105.0, 22.0, ["Black", "Loamy"], ["Kharif"]),
    "Sugarcane": (135, 18, 58, 9, 65, 10, 28.5, 2.4, 76.0, 6.0, 6.8, 0.4, 155.0, 30.0, ["Alluvial", "Loamy", "Black"], ["Kharif", "Rabi"]),
    "Chilli": (95, 14, 52, 8, 55, 8, 26.5, 2.4, 66.0, 6.5, 6.5, 0.4, 78.0, 16.0, ["Black", "Red", "Loamy"], ["Kharif", "Rabi"]),
    "Turmeric": (110, 15, 55, 8, 85, 10, 26.0, 2.0, 78.0, 5.5, 6.1, 0.4, 165.0, 30.0, ["Red", "Loamy", "Alluvial"], ["Kharif"]),
    "Banana": (100, 14, 78, 10, 52, 8, 27.5, 2.0, 80.0, 5.0, 6.0, 0.4, 110.0, 22.0, ["Alluvial", "Loamy", "Clay"], ["Kharif", "Rabi", "Zaid"]),
    "Mango": (24, 7, 28, 7, 32, 6, 30.5, 2.5, 52.0, 6.0, 5.9, 0.5, 95.0, 18.0, ["Red", "Loamy", "Laterite"], ["Zaid", "Kharif"]),
    "Watermelon": (98, 12, 18, 5, 50, 7, 27.0, 2.0, 82.0, 4.5, 6.5, 0.3, 52.0, 10.0, ["Sandy", "Loamy"], ["Zaid"]),
    "Pomegranate": (20, 6, 18, 5, 40, 6, 23.0, 2.5, 86.0, 4.0, 6.5, 0.4, 108.0, 15.0, ["Black", "Red", "Loamy"], ["Kharif", "Rabi"]),
}

STATE_DISTRICTS = {
    "Telangana": ["Warangal", "Khammam", "Nizamabad", "Karimnagar", "Nalgonda"],
    "Andhra Pradesh": ["Guntur", "Kurnool", "Krishna", "West Godavari", "Anantapur"],
    "Maharashtra": ["Nashik", "Pune", "Nagpur", "Aurangabad", "Kolhapur"],
    "Punjab": ["Ludhiana", "Amritsar", "Patiala", "Bathinda"],
    "Karnataka": ["Hubballi", "Belagavi", "Mysuru", "Raichur"],
    "Madhya Pradesh": ["Indore", "Ujjain", "Bhopal", "Jabalpur"],
    "Tamil Nadu": ["Erode", "Thanjavur", "Coimbatore", "Madurai"],
}

BASE_YIELD_T_PER_HA = {
    "Rice": 4.2,
    "Maize": 3.8,
    "Wheat": 4.0,
    "Cotton": 2.1,
    "Chickpea": 1.6,
    "Pigeonpea": 1.4,
    "Mungbean": 1.1,
    "Blackgram": 1.2,
    "Lentil": 1.3,
    "Groundnut": 2.3,
    "Soybean": 1.9,
    "Sugarcane": 78.0,
    "Chilli": 3.5,
    "Turmeric": 5.8,
    "Banana": 38.0,
    "Mango": 10.5,
    "Watermelon": 26.0,
    "Pomegranate": 12.0,
}


def generate_crop_recommendation_dataset(seed: int = 42, samples_per_crop: int = 130) -> Path:
    rng = np.random.default_rng(seed)
    rows = []
    for crop, prof in CROP_PROFILES.items():
        (n_m, n_s, p_m, p_s, k_m, k_s, t_m, t_s, h_m, h_s, ph_m, ph_s, r_m, r_s, soils, seasons) = prof
        for _ in range(samples_per_crop):
            n_val = float(np.clip(rng.normal(n_m, n_s), 5, 180))
            p_val = float(np.clip(rng.normal(p_m, p_s), 5, 145))
            k_val = float(np.clip(rng.normal(k_m, k_s), 5, 205))
            temp = float(np.clip(rng.normal(t_m, t_s), 10, 44))
            hum = float(np.clip(rng.normal(h_m, h_s), 18, 98))
            ph = float(np.clip(rng.normal(ph_m, ph_s), 4.2, 8.8))
            rain = float(np.clip(rng.normal(r_m, r_s), 18, 350))
            soil = str(rng.choice(soils))
            season = str(rng.choice(seasons))
            rows.append({
                "N": round(n_val, 2),
                "P": round(p_val, 2),
                "K": round(k_val, 2),
                "temperature": round(temp, 2),
                "humidity": round(hum, 2),
                "ph": round(ph, 2),
                "rainfall": round(rain, 2),
                "soil_type": soil,
                "season": season,
                "label": crop,
            })
    df = pd.DataFrame(rows).sample(frac=1.0, random_state=seed).reset_index(drop=True)
    out = BASE_DIR / "crop_recommendation.csv"
    df.to_csv(out, index=False)
    return out
