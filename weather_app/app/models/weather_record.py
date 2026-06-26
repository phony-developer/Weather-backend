from datetime import datetime
from app.database import db


class WeatherRecord(db.Model):
    __tablename__ = "weather_records"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)

    # Location info
    location_query = db.Column(db.String(255), nullable=False)  # raw user input
    resolved_location = db.Column(db.String(255))               # city, country
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    country = db.Column(db.String(10))
    timezone = db.Column(db.String(100))

    # Date range
    date_from = db.Column(db.Date, nullable=False)
    date_to = db.Column(db.Date, nullable=False)

    # Weather data (current snapshot at time of query)
    temperature_c = db.Column(db.Float)
    feels_like_c = db.Column(db.Float)
    temp_min_c = db.Column(db.Float)
    temp_max_c = db.Column(db.Float)
    humidity = db.Column(db.Integer)
    wind_speed_ms = db.Column(db.Float)
    wind_direction_deg = db.Column(db.Integer)
    weather_main = db.Column(db.String(100))
    weather_description = db.Column(db.String(255))
    weather_icon = db.Column(db.String(50))
    pressure_hpa = db.Column(db.Integer)
    visibility_m = db.Column(db.Integer)
    uv_index = db.Column(db.Float)
    cloudiness_pct = db.Column(db.Integer)

    # 5-day forecast stored as JSON text
    forecast_json = db.Column(db.Text)

    # Notes (user editable)
    notes = db.Column(db.Text)

    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(
        db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )

    def to_dict(self):
        import json
        return {
            "id": self.id,
            "location_query": self.location_query,
            "resolved_location": self.resolved_location,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "country": self.country,
            "timezone": self.timezone,
            "date_from": str(self.date_from),
            "date_to": str(self.date_to),
            "weather": {
                "temperature_c": self.temperature_c,
                "feels_like_c": self.feels_like_c,
                "temp_min_c": self.temp_min_c,
                "temp_max_c": self.temp_max_c,
                "humidity": self.humidity,
                "wind_speed_ms": self.wind_speed_ms,
                "wind_direction_deg": self.wind_direction_deg,
                "main": self.weather_main,
                "description": self.weather_description,
                "icon": self.weather_icon,
                "pressure_hpa": self.pressure_hpa,
                "visibility_m": self.visibility_m,
                "uv_index": self.uv_index,
                "cloudiness_pct": self.cloudiness_pct,
            },
            "forecast": json.loads(self.forecast_json) if self.forecast_json else [],
            "notes": self.notes,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }
