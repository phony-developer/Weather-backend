"""
/api/weather routes
  GET  /current?location=<query>       — current weather
  GET  /forecast?location=<query>      — 5-day forecast
  GET  /historical?location=&from=&to= — historical via Open-Meteo
  GET  /youtube?location=<query>       — YouTube videos
  GET  /maps?location=<query>          — Google Maps data
"""
from flask import Blueprint, request, jsonify
from app.services import (
    geocode_location,
    get_current_weather,
    get_forecast,
    get_youtube_videos,
    get_map_embed_url,
    get_historical_weather,
    validate_date_range,
)

weather_bp = Blueprint("weather", __name__)


def _get_required_param(name: str) -> str:
    val = request.args.get(name, "").strip()
    if not val:
        raise ValueError(f"Missing required query parameter: '{name}'")
    return val


@weather_bp.errorhandler(ValueError)
def handle_value_error(e):
    return jsonify({"error": str(e)}), 400


# ── Current Weather ────────────────────────────────────────────────────────────

@weather_bp.route("/current")
def current_weather():
    try:
        location_query = _get_required_param("location")
        geo = geocode_location(location_query)
        weather = get_current_weather(geo["lat"], geo["lon"])
        return jsonify({
            "location": {
                "query": location_query,
                "name": geo["name"],
                "country": geo.get("country"),
                "latitude": geo["lat"],
                "longitude": geo["lon"],
            },
            "weather": weather,
        })
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400


# ── 5-Day Forecast ─────────────────────────────────────────────────────────────

@weather_bp.route("/forecast")
def forecast():
    try:
        location_query = _get_required_param("location")
        geo = geocode_location(location_query)
        forecast_data = get_forecast(geo["lat"], geo["lon"])
        return jsonify({
            "location": {
                "query": location_query,
                "name": geo["name"],
                "country": geo.get("country"),
                "latitude": geo["lat"],
                "longitude": geo["lon"],
            },
            "forecast": forecast_data,
        })
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400


# ── Historical Weather ─────────────────────────────────────────────────────────

@weather_bp.route("/historical")
def historical():
    try:
        location_query = _get_required_param("location")
        date_from_str = _get_required_param("from")
        date_to_str = _get_required_param("to")

        date_from, date_to = validate_date_range(date_from_str, date_to_str)
        geo = geocode_location(location_query)
        historical_data = get_historical_weather(
            geo["lat"], geo["lon"],
            str(date_from), str(date_to)
        )
        return jsonify({
            "location": {
                "query": location_query,
                "name": geo["name"],
                "country": geo.get("country"),
                "latitude": geo["lat"],
                "longitude": geo["lon"],
            },
            "date_from": str(date_from),
            "date_to": str(date_to),
            "historical": historical_data,
        })
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400


# ── YouTube ────────────────────────────────────────────────────────────────────

@weather_bp.route("/youtube")
def youtube():
    try:
        location_query = _get_required_param("location")
        max_results = min(int(request.args.get("max_results", 5)), 10)
        videos = get_youtube_videos(location_query, max_results=max_results)
        return jsonify({"location": location_query, "videos": videos})
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400


# ── Google Maps ────────────────────────────────────────────────────────────────

@weather_bp.route("/maps")
def maps():
    try:
        location_query = _get_required_param("location")
        geo = geocode_location(location_query)
        map_data = get_map_embed_url(geo["lat"], geo["lon"], location_name=geo["name"])
        return jsonify({
            "location": {
                "query": location_query,
                "name": geo["name"],
                "country": geo.get("country"),
            },
            "maps": map_data,
        })
    except (ValueError, RuntimeError) as e:
        return jsonify({"error": str(e)}), 400
