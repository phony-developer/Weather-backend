"""
/api/records  —  CRUD for WeatherRecord
  POST   /           CREATE: fetch weather for location+date range and save
  GET    /           READ ALL: list all records (with optional filters)
  GET    /<id>       READ ONE: get single record
  PUT    /<id>       UPDATE: update mutable fields
  DELETE /<id>       DELETE: remove a record
"""
import json
from flask import Blueprint, request, jsonify
from app.database import db
from app.models.weather_record import WeatherRecord
from app.services import (
    geocode_location,
    get_current_weather,
    get_forecast,
    get_historical_weather,
    validate_date_range,
    validate_notes,
)

records_bp = Blueprint("records", __name__)


# ── CREATE ─────────────────────────────────────────────────────────────────────

@records_bp.route("/", methods=["POST"])
def create_record():
    """
    Body (JSON):
      location   (required)  — any format
      date_from  (required)  — YYYY-MM-DD
      date_to    (required)  — YYYY-MM-DD
      notes      (optional)
    """
    body = request.get_json(silent=True) or {}

    location_query = (body.get("location") or "").strip()
    date_from_str = (body.get("date_from") or "").strip()
    date_to_str = (body.get("date_to") or "").strip()
    notes_raw = body.get("notes")

    errors = {}
    if not location_query:
        errors["location"] = "Required."
    if not date_from_str:
        errors["date_from"] = "Required (YYYY-MM-DD)."
    if not date_to_str:
        errors["date_to"] = "Required (YYYY-MM-DD)."
    if errors:
        return jsonify({"errors": errors}), 422

    # Validate date range
    try:
        date_from, date_to = validate_date_range(date_from_str, date_to_str)
    except ValueError as e:
        return jsonify({"error": str(e)}), 422

    try:
        notes = validate_notes(notes_raw)
    except ValueError as e:
        return jsonify({"error": str(e)}), 422

    # Resolve location
    try:
        geo = geocode_location(location_query)
    except ValueError as e:
        return jsonify({"error": str(e)}), 422

    resolved = f"{geo['name']}, {geo.get('country', '')}".strip(", ")

    # Fetch current weather
    try:
        weather = get_current_weather(geo["lat"], geo["lon"])
    except RuntimeError as e:
        return jsonify({"error": f"Weather fetch failed: {e}"}), 502

    # Fetch forecast
    try:
        forecast = get_forecast(geo["lat"], geo["lon"])
    except RuntimeError:
        forecast = []

    record = WeatherRecord(
        location_query=location_query,
        resolved_location=resolved,
        latitude=geo["lat"],
        longitude=geo["lon"],
        country=geo.get("country", ""),
        timezone=str(weather.get("timezone", "")),
        date_from=date_from,
        date_to=date_to,
        temperature_c=weather.get("temperature_c"),
        feels_like_c=weather.get("feels_like_c"),
        temp_min_c=weather.get("temp_min_c"),
        temp_max_c=weather.get("temp_max_c"),
        humidity=weather.get("humidity"),
        wind_speed_ms=weather.get("wind_speed_ms"),
        wind_direction_deg=weather.get("wind_direction_deg"),
        weather_main=weather.get("weather_main"),
        weather_description=weather.get("weather_description"),
        weather_icon=weather.get("weather_icon"),
        pressure_hpa=weather.get("pressure_hpa"),
        visibility_m=weather.get("visibility_m"),
        uv_index=weather.get("uv_index"),
        cloudiness_pct=weather.get("cloudiness_pct"),
        forecast_json=json.dumps(forecast),
        notes=notes,
    )

    db.session.add(record)
    db.session.commit()

    return jsonify({
        "message": "Record created successfully.",
        "record": record.to_dict(),
    }), 201


# ── READ ALL ───────────────────────────────────────────────────────────────────

@records_bp.route("/", methods=["GET"])
def list_records():
    """
    Query params: page, per_page, location (search), country
    """
    page = max(1, int(request.args.get("page", 1)))
    per_page = min(100, max(1, int(request.args.get("per_page", 20))))
    location_filter = request.args.get("location", "").strip()
    country_filter = request.args.get("country", "").strip().upper()

    query = WeatherRecord.query

    if location_filter:
        query = query.filter(
            WeatherRecord.resolved_location.ilike(f"%{location_filter}%")
        )
    if country_filter:
        query = query.filter(WeatherRecord.country == country_filter)

    query = query.order_by(WeatherRecord.created_at.desc())
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    return jsonify({
        "total": pagination.total,
        "pages": pagination.pages,
        "page": pagination.page,
        "per_page": pagination.per_page,
        "records": [r.to_dict() for r in pagination.items],
    })


# ── READ ONE ───────────────────────────────────────────────────────────────────

@records_bp.route("/<int:record_id>", methods=["GET"])
def get_record(record_id: int):
    record = WeatherRecord.query.get_or_404(record_id, description=f"Record {record_id} not found.")
    return jsonify(record.to_dict())


# ── UPDATE ─────────────────────────────────────────────────────────────────────

@records_bp.route("/<int:record_id>", methods=["PUT"])
def update_record(record_id: int):
    """
    Updatable fields:
      date_from, date_to, notes, location (re-geocodes + re-fetches weather)
    Weather snapshot fields are intentionally NOT user-editable (they reflect
    what was fetched — update location to refresh them).
    """
    record = WeatherRecord.query.get_or_404(record_id, description=f"Record {record_id} not found.")
    body = request.get_json(silent=True) or {}

    # Update date range
    new_from = body.get("date_from")
    new_to = body.get("date_to")
    if new_from or new_to:
        try:
            date_from, date_to = validate_date_range(
                new_from or str(record.date_from),
                new_to or str(record.date_to),
            )
            record.date_from = date_from
            record.date_to = date_to
        except ValueError as e:
            return jsonify({"error": str(e)}), 422

    # Update notes
    if "notes" in body:
        try:
            record.notes = validate_notes(body["notes"])
        except ValueError as e:
            return jsonify({"error": str(e)}), 422

    # Re-geocode + re-fetch weather if location changes
    if "location" in body:
        new_loc = (body["location"] or "").strip()
        if not new_loc:
            return jsonify({"error": "location cannot be empty."}), 422
        try:
            geo = geocode_location(new_loc)
        except ValueError as e:
            return jsonify({"error": str(e)}), 422

        try:
            weather = get_current_weather(geo["lat"], geo["lon"])
            forecast = get_forecast(geo["lat"], geo["lon"])
        except RuntimeError as e:
            return jsonify({"error": f"Weather re-fetch failed: {e}"}), 502

        record.location_query = new_loc
        record.resolved_location = f"{geo['name']}, {geo.get('country', '')}".strip(", ")
        record.latitude = geo["lat"]
        record.longitude = geo["lon"]
        record.country = geo.get("country", "")
        record.temperature_c = weather.get("temperature_c")
        record.feels_like_c = weather.get("feels_like_c")
        record.temp_min_c = weather.get("temp_min_c")
        record.temp_max_c = weather.get("temp_max_c")
        record.humidity = weather.get("humidity")
        record.wind_speed_ms = weather.get("wind_speed_ms")
        record.wind_direction_deg = weather.get("wind_direction_deg")
        record.weather_main = weather.get("weather_main")
        record.weather_description = weather.get("weather_description")
        record.weather_icon = weather.get("weather_icon")
        record.pressure_hpa = weather.get("pressure_hpa")
        record.visibility_m = weather.get("visibility_m")
        record.cloudiness_pct = weather.get("cloudiness_pct")
        record.forecast_json = json.dumps(forecast)

    db.session.commit()
    return jsonify({
        "message": "Record updated successfully.",
        "record": record.to_dict(),
    })


# ── DELETE ─────────────────────────────────────────────────────────────────────

@records_bp.route("/<int:record_id>", methods=["DELETE"])
def delete_record(record_id: int):
    record = WeatherRecord.query.get_or_404(record_id, description=f"Record {record_id} not found.")
    db.session.delete(record)
    db.session.commit()
    return jsonify({"message": f"Record {record_id} deleted successfully."})
