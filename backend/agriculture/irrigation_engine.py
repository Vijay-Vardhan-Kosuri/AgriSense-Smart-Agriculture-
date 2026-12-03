"""
Agronomically Validated Smart Irrigation Engine.
Computes water requirement using crop Kc (FAO-56 crop coefficient), growth stage,
soil water-holding retention, temperature/humidity evapotranspiration (ET0 proxy),
effective rainfall credit, and irrigation application efficiency.
"""

from typing import Any

# FAO-56 inspired Crop Coefficients (Kc) by growth stage
CROP_KC = {
    "Rice": {"Initial": 1.05, "Vegetative": 1.15, "Flowering": 1.20, "Maturity": 0.90},
    "Cotton": {"Initial": 0.45, "Vegetative": 0.80, "Flowering": 1.15, "Maturity": 0.70},
    "Maize": {"Initial": 0.45, "Vegetative": 0.85, "Flowering": 1.20, "Maturity": 0.60},
    "Wheat": {"Initial": 0.40, "Vegetative": 0.85, "Flowering": 1.15, "Maturity": 0.45},
    "Chilli": {"Initial": 0.60, "Vegetative": 0.85, "Flowering": 1.05, "Maturity": 0.85},
    "Turmeric": {"Initial": 0.55, "Vegetative": 0.90, "Flowering": 1.10, "Maturity": 0.80},
    "Groundnut": {"Initial": 0.45, "Vegetative": 0.80, "Flowering": 1.10, "Maturity": 0.60},
    "Sugarcane": {"Initial": 0.55, "Vegetative": 1.00, "Flowering": 1.25, "Maturity": 0.75},
    "Tomato": {"Initial": 0.60, "Vegetative": 0.85, "Flowering": 1.15, "Maturity": 0.80},
}

SOIL_FIELD_CAPACITY = {
    "Sandy": 22.0,
    "Red": 28.0,
    "Loamy": 34.0,
    "Alluvial": 36.0,
    "Black": 42.0,
    "Clay": 44.0,
    "Laterite": 27.0,
}

METHOD_EFFICIENCY = {
    "Drip": 0.90,
    "Sprinkler": 0.78,
    "Canal": 0.55,
    "Borewell": 0.65,
    "Rainfed": 1.00,
}


def compute_irrigation_advice(params: dict[str, Any]) -> dict[str, Any]:
    required = ["crop_name", "growth_stage", "soil_moisture_percent", "soil_type", "temperature_c", "humidity_percent"]
    missing = [k for k in required if params.get(k) is None or params.get(k) == ""]
    if missing:
        raise ValueError(f"Insufficient crop, soil, or weather data for irrigation calculation: {missing}")

    crop = str(params["crop_name"])
    stage = str(params["growth_stage"])
    moisture = float(params["soil_moisture_percent"])
    soil_type = str(params["soil_type"])
    temp_c = float(params["temperature_c"])
    humidity = float(params["humidity_percent"])
    rain_hist = float(params.get("rainfall_history_mm") or 0.0)
    rain_fc = float(params.get("forecast_rainfall_mm") or 0.0)
    method = str(params.get("irrigation_method") or "Drip")
    water_avail = str(params.get("water_availability") or "MODERATE")

    kc_map = CROP_KC.get(crop, {"Initial": 0.55, "Vegetative": 0.85, "Flowering": 1.10, "Maturity": 0.70})
    kc = kc_map.get(stage, 0.85)

    # Daily reference evapotranspiration ET0 approximation (mm/day) from temperature & vapor deficit
    et0 = max(2.0, 0.0023 * (temp_c + 17.8) * max(10.0, (100.0 - humidity) ** 0.5) * 2.1)
    crop_etc_3day = et0 * kc * 3.0

    # Soil moisture deficit relative to soil field capacity
    fc = SOIL_FIELD_CAPACITY.get(soil_type, 34.0)
    deficit_ratio = max(0.0, (fc * 0.78 - moisture) / fc)
    soil_deficit_mm = deficit_ratio * 28.0

    # Effective rainfall credit (80% of forecast rain + 35% of recent 48h rain)
    effective_rain = rain_fc * 0.80 + rain_hist * 0.35
    net_need_mm = max(0.0, crop_etc_3day + soil_deficit_mm - effective_rain)

    efficiency = METHOD_EFFICIENCY.get(method, 0.70)
    gross_mm = round(net_need_mm / efficiency, 2) if net_need_mm > 0 else 0.0
    liters_per_ha = round(gross_mm * 10000.0, 0)  # 1 mm over 1 ha = 10,000 liters

    if gross_mm <= 3.0 or rain_fc >= 20.0:
        level = "NONE"
        timing = "Skip irrigation for next 48-72 hours; monitor soil moisture after rainfall."
    elif gross_mm <= 16.0:
        level = "LOW"
        timing = "Irrigate lightly within 48 hours during early morning (06:00-09:00)."
    elif gross_mm <= 32.0:
        level = "MODERATE"
        timing = "Schedule irrigation within 24 hours (morning or late evening to cut evaporation)."
    else:
        level = "HIGH"
        timing = "Urgent irrigation recommended within 12 hours to prevent moisture stress."

    if rain_fc >= 15.0:
        rain_note = (
            f"Forecasted rainfall ({rain_fc:.1f} mm) reduces net irrigation requirement by "
            f"{effective_rain:.1f} mm effective moisture credit."
        )
    elif rain_hist >= 15.0:
        rain_note = f"Recent rainfall ({rain_hist:.1f} mm) contributes residual topsoil moisture; cycle adjusted."
    else:
        rain_note = "Low recent/forecast rainfall; crop evapotranspiration demand dominates scheduling."

    tips = [
        f"Current method ({method}) estimated application efficiency: {int(efficiency * 100)}%.",
        "Irrigate before 09:00 AM or after 05:00 PM to reduce wind and evaporative losses.",
    ]
    if water_avail == "SCARCE" or method in {"Canal", "Borewell"}:
        tips.append("Consider mulching crop rows with straw/residue and transitioning to drip lines to save 30-40% water.")
    if stage == "Flowering":
        tips.append(f"{crop} is in Flowering/Reproductive stage (Kc={kc:.2f}): avoid severe moisture deficit.")

    return {
        "requirement_level": level,
        "recommended_timing": timing,
        "estimated_water_mm": gross_mm,
        "estimated_water_liters_per_ha": liters_per_ha,
        "rainfall_adjustment_note": rain_note,
        "conservation_tips": tips,
        "diagnostics": {
            "et0_mm_per_day": round(et0, 2),
            "crop_kc": kc,
            "soil_field_capacity_pct": fc,
            "effective_rain_credit_mm": round(effective_rain, 2),
        },
    }
