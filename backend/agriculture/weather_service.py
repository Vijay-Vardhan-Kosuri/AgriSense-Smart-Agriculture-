"""
Weather Intelligence Service.
Connects to OpenWeatherMap when WEATHER_API_KEY is configured in environment variables.
When no external API key is configured or network is unreachable, explicitly returns
labeled DEMO_MODE regional seasonal reference data (never disguised as live weather).
"""

from __future__ import annotations

from datetime import date, timedelta
from typing import Any

import requests
from django.conf import settings
from django.utils import timezone

from agriculture.models import WeatherRecord

# Regional coordinates & baseline seasonal climate profiles for Indian agricultural hubs
DISTRICT_CLIMATE_REF = {
    "Warangal": {"state": "Telangana", "lat": 17.9689, "lon": 79.5941, "temp": 28.4, "hum": 64, "rain": 4.2, "wind": 11.5, "cond": "Partly Cloudy"},
    "Khammam": {"state": "Telangana", "lat": 17.2473, "lon": 80.1514, "temp": 29.1, "hum": 66, "rain": 5.0, "wind": 10.2, "cond": "Humid Breeze"},
    "Nizamabad": {"state": "Telangana", "lat": 18.6725, "lon": 78.0941, "temp": 27.6, "hum": 60, "rain": 2.4, "wind": 9.8, "cond": "Clear Sky"},
    "Guntur": {"state": "Andhra Pradesh", "lat": 16.3067, "lon": 80.4365, "temp": 30.2, "hum": 68, "rain": 6.5, "wind": 14.0, "cond": "Scattered Clouds"},
    "Kurnool": {"state": "Andhra Pradesh", "lat": 15.8281, "lon": 78.0373, "temp": 31.0, "hum": 54, "rain": 1.2, "wind": 15.2, "cond": "Warm & Breezy"},
    "Nashik": {"state": "Maharashtra", "lat": 19.9975, "lon": 73.7898, "temp": 25.8, "hum": 58, "rain": 1.8, "wind": 12.1, "cond": "Pleasant Clear"},
    "Ludhiana": {"state": "Punjab", "lat": 30.9010, "lon": 75.8573, "temp": 21.4, "hum": 55, "rain": 0.5, "wind": 8.4, "cond": "Mild Sunshine"},
    "Indore": {"state": "Madhya Pradesh", "lat": 22.7196, "lon": 75.8577, "temp": 24.9, "hum": 52, "rain": 0.8, "wind": 10.6, "cond": "Clear Sky"},
    "Hubballi": {"state": "Karnataka", "lat": 15.3647, "lon": 75.1240, "temp": 26.7, "hum": 61, "rain": 3.1, "wind": 13.4, "cond": "Light Clouds"},
    "Erode": {"state": "Tamil Nadu", "lat": 11.3410, "lon": 77.7172, "temp": 29.6, "hum": 70, "rain": 7.4, "wind": 11.0, "cond": "Coastal Moisture"},
}


def fetch_weather_for_location(
    state: str = "Telangana",
    district: str = "Warangal",
    lat: float | None = None,
    lon: float | None = None,
) -> dict[str, Any]:
    api_key = getattr(settings, "WEATHER_API_KEY", "").strip()
    base_url = getattr(settings, "WEATHER_API_BASE_URL", "https://api.openweathermap.org/data/2.5").rstrip("/")
    ref = DISTRICT_CLIMATE_REF.get(district, DISTRICT_CLIMATE_REF["Warangal"])
    use_lat = lat if lat is not None else ref["lat"]
    use_lon = lon if lon is not None else ref["lon"]

    # Attempt real external API call when WEATHER_API_KEY is configured
    if api_key:
        try:
            curr_resp = requests.get(
                f"{base_url}/weather",
                params={"lat": use_lat, "lon": use_lon, "appid": api_key, "units": "metric"},
                timeout=6,
            )
            fc_resp = requests.get(
                f"{base_url}/forecast",
                params={"lat": use_lat, "lon": use_lon, "appid": api_key, "units": "metric", "cnt": 24},
                timeout=6,
            )
            if curr_resp.status_code == 200:
                c = curr_resp.json()
                main = c.get("main", {})
                wind = c.get("wind", {})
                rain_1h = c.get("rain", {}).get("1h", 0.0)
                cond = (c.get("weather") or [{}])[0].get("description", "Clear").title()
                forecast_list = []
                if fc_resp.status_code == 200:
                    for item in fc_resp.json().get("list", [])[:6]:
                        forecast_list.append({
                            "date": item.get("dt_txt", ""),
                            "temp_c": round(float(item["main"]["temp"]), 1),
                            "humidity": item["main"]["humidity"],
                            "rainfall_mm": round(float(item.get("rain", {}).get("3h", 0.0)), 1),
                            "condition": (item.get("weather") or [{}])[0].get("main", "Clear"),
                        })
                alerts = []
                if rain_1h >= 15:
                    alerts.append("Heavy rainfall detected: delay fertilizer spraying and inspect field drainage.")
                if main.get("temp", 25) >= 39:
                    alerts.append("Heat stress alert: schedule irrigation during early morning or evening.")

                rec = WeatherRecord.objects.create(
                    state=state,
                    district=district,
                    latitude=use_lat,
                    longitude=use_lon,
                    temp_c=round(float(main.get("temp", ref["temp"])), 1),
                    temp_min_c=round(float(main.get("temp_min", ref["temp"] - 4)), 1),
                    temp_max_c=round(float(main.get("temp_max", ref["temp"] + 4)), 1),
                    rainfall_mm=round(float(rain_1h), 1),
                    humidity_percent=round(float(main.get("humidity", ref["hum"])), 1),
                    wind_speed_kmh=round(float(wind.get("speed", 3.0)) * 3.6, 1),
                    condition=cond,
                    forecast_json=forecast_list,
                    alerts_json=alerts,
                    source_name="OpenWeatherMap Live API",
                    is_demo_mode=False,
                )
                return _serialize_weather_record(rec)
        except requests.RequestException:
            pass

    # Explicit, transparent Demo Mode fallback (never masquerades as live satellite feed)
    today = date.today()
    forecast = []
    rainfall_history = []
    for i in range(1, 6):
        dt = today + timedelta(days=i)
        forecast.append({
            "date": dt.isoformat(),
            "temp_c": round(ref["temp"] + ((i % 3) - 1) * 1.1, 1),
            "temp_min_c": round(ref["temp"] - 5.2 + (i % 2) * 0.6, 1),
            "temp_max_c": round(ref["temp"] + 4.4 + (i % 2) * 0.8, 1),
            "humidity": min(92, max(35, ref["hum"] + (i % 4) * 2 - 2)),
            "rainfall_mm": round(max(0.0, ref["rain"] * (0.6 + (i % 3) * 0.45)), 1),
            "condition": ref["cond"],
        })
    for m_idx, m_name in enumerate(["Jun", "Jul", "Aug", "Sep", "Oct", "Nov"]):
        seasonal_factor = [0.7, 1.4, 1.6, 1.3, 0.8, 0.3][m_idx]
        rainfall_history.append({
            "month": m_name,
            "rainfall_mm": round(max(12.0, ref["rain"] * 22.0 * seasonal_factor), 1),
        })

    alerts = []
    if ref["temp"] >= 30.0:
        alerts.append("DEMO ALERT: Daytime temperatures exceeding 30°C — prefer drip/morning irrigation.")
    if ref["rain"] >= 6.0:
        alerts.append("DEMO ALERT: Moderate coastal/monsoon shower potential — verify bund drainage.")

    rec = WeatherRecord.objects.create(
        state=state or ref["state"],
        district=district,
        latitude=use_lat,
        longitude=use_lon,
        temp_c=ref["temp"],
        temp_min_c=round(ref["temp"] - 5.0, 1),
        temp_max_c=round(ref["temp"] + 4.5, 1),
        rainfall_mm=ref["rain"],
        humidity_percent=ref["hum"],
        wind_speed_kmh=ref["wind"],
        condition=ref["cond"],
        forecast_json=forecast,
        rainfall_history_json=rainfall_history,
        alerts_json=alerts,
        source_name="DEMO MODE — Regional Seasonal Reference (Configure WEATHER_API_KEY for live feed)",
        is_demo_mode=True,
    )
    return _serialize_weather_record(rec)


def _serialize_weather_record(rec: WeatherRecord) -> dict[str, Any]:
    return {
        "id": rec.id,
        "state": rec.state,
        "district": rec.district,
        "latitude": rec.latitude,
        "longitude": rec.longitude,
        "temp_c": rec.temp_c,
        "temp_min_c": rec.temp_min_c,
        "temp_max_c": rec.temp_max_c,
        "rainfall_mm": rec.rainfall_mm,
        "humidity_percent": rec.humidity_percent,
        "wind_speed_kmh": rec.wind_speed_kmh,
        "condition": rec.condition,
        "forecast": rec.forecast_json,
        "rainfall_history": rec.rainfall_history_json,
        "alerts": rec.alerts_json,
        "source_name": rec.source_name,
        "is_demo_mode": rec.is_demo_mode,
        "last_updated": (rec.fetched_at or timezone.now()).isoformat(),
    }
