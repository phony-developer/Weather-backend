"""
OpenWeatherMap service layer.
Handles geocoding (location validation + fuzzy match),
current weather, and 5-day forecast.
"""
import requests
from flask import current_app


BASE_GEO = "https://api.openweathermap.org/geo/1.0"
BASE_WEATHER = "https://api.openweathermap.org/data/2.5"
BASE_ONE = "https://api.openweathermap.org/data/3.0/onecall"  # needs OWM 3.0 sub


def _key():
    return current_app.config["OPENWEATHER_API_KEY"]


# ── Geocoding ──────────────────────────────────────────────────────────────────

def geocode_location(query: str) -> dict:
    """
    Resolve any user input (city name, zip, coordinates, landmark) to lat/lon.
    Returns dict with lat, lon, name, country, state or raises ValueError.
    """
    query = query.strip()

    # 1. Try coordinate string  "lat,lon"
    if "," in query:
        parts = query.split(",")
        if len(parts) == 2:
            try:
                lat = float(parts[0])
                lon = float(parts[1])
                name = _reverse_geocode(lat, lon)
                return {"lat": lat, "lon": lon, "name": name, "country": "", "state": ""}
            except ValueError:
                pass

    # 2. Try zip/postal code  "10001,US"  or just  "10001"
    zip_result = _geocode_by_zip(query)
    if zip_result:
        return zip_result

    # 3. Fuzzy city / landmark name search
    city_results = _geocode_by_name(query)
    if city_results:
        return city_results[0]  # best match

    raise ValueError(f"Location '{query}' could not be resolved. Please try a different query.")


def _geocode_by_zip(query: str) -> dict | None:
    try:
        r = requests.get(
            f"{BASE_GEO}/zip",
            params={"zip": query, "appid": _key()},
            timeout=5,
        )
        if r.status_code == 200:
            d = r.json()
            return {
                "lat": d["lat"], "lon": d["lon"],
                "name": d.get("name", query),
                "country": d.get("country", ""),
                "state": "",
            }
    except Exception:
        pass
    return None


def _geocode_by_name(query: str) -> list[dict]:
    r = requests.get(
        f"{BASE_GEO}/direct",
        params={"q": query, "limit": 5, "appid": _key()},
        timeout=5,
    )
    if r.status_code != 200 or not r.json():
        return []
    results = []
    for item in r.json():
        results.append({
            "lat": item["lat"],
            "lon": item["lon"],
            "name": item.get("name", ""),
            "country": item.get("country", ""),
            "state": item.get("state", ""),
        })
    return results


def _reverse_geocode(lat: float, lon: float) -> str:
    r = requests.get(
        f"{BASE_GEO}/reverse",
        params={"lat": lat, "lon": lon, "limit": 1, "appid": _key()},
        timeout=5,
    )
    if r.status_code == 200 and r.json():
        d = r.json()[0]
        return f"{d.get('name', '')}, {d.get('country', '')}"
    return f"{lat}, {lon}"


# ── Current Weather ────────────────────────────────────────────────────────────

def get_current_weather(lat: float, lon: float) -> dict:
    r = requests.get(
        f"{BASE_WEATHER}/weather",
        params={"lat": lat, "lon": lon, "appid": _key(), "units": "metric"},
        timeout=8,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Weather API error {r.status_code}: {r.text}")
    return _parse_current(r.json())


def _parse_current(d: dict) -> dict:
    w = d.get("weather", [{}])[0]
    main = d.get("main", {})
    wind = d.get("wind", {})
    return {
        "temperature_c": main.get("temp"),
        "feels_like_c": main.get("feels_like"),
        "temp_min_c": main.get("temp_min"),
        "temp_max_c": main.get("temp_max"),
        "humidity": main.get("humidity"),
        "pressure_hpa": main.get("pressure"),
        "wind_speed_ms": wind.get("speed"),
        "wind_direction_deg": wind.get("deg"),
        "weather_main": w.get("main"),
        "weather_description": w.get("description"),
        "weather_icon": w.get("icon"),
        "visibility_m": d.get("visibility"),
        "cloudiness_pct": d.get("clouds", {}).get("all"),
        "timezone": d.get("timezone"),
        "uv_index": None,  # needs One Call API or separate endpoint
    }


# ── 5-Day Forecast ─────────────────────────────────────────────────────────────

def get_forecast(lat: float, lon: float) -> list[dict]:
    """Returns up to 5 daily buckets from the free 3-hour forecast endpoint."""
    r = requests.get(
        f"{BASE_WEATHER}/forecast",
        params={"lat": lat, "lon": lon, "appid": _key(), "units": "metric"},
        timeout=8,
    )
    if r.status_code != 200:
        raise RuntimeError(f"Forecast API error {r.status_code}: {r.text}")
    return _parse_forecast(r.json())


def _parse_forecast(data: dict) -> list[dict]:
    from collections import defaultdict
    daily: dict = defaultdict(list)
    for item in data.get("list", []):
        day = item["dt_txt"].split(" ")[0]
        daily[day].append(item)

    result = []
    for day, slots in list(sorted(daily.items()))[:5]:
        temps = [s["main"]["temp"] for s in slots]
        w = slots[len(slots) // 2].get("weather", [{}])[0]
        result.append({
            "date": day,
            "temp_min_c": round(min(temps), 1),
            "temp_max_c": round(max(temps), 1),
            "avg_temp_c": round(sum(temps) / len(temps), 1),
            "humidity": slots[0]["main"].get("humidity"),
            "weather_main": w.get("main"),
            "weather_description": w.get("description"),
            "weather_icon": w.get("icon"),
            "wind_speed_ms": slots[0].get("wind", {}).get("speed"),
        })
    return result
