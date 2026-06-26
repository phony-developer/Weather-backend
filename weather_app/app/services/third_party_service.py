"""
Third-party API integrations: YouTube Data v3, Google Maps / Static Maps.
"""
import requests
from flask import current_app


# ── YouTube ────────────────────────────────────────────────────────────────────

def get_youtube_videos(location: str, max_results: int = 5) -> list[dict]:
    """
    Returns YouTube videos related to the given location.
    Requires a YouTube Data API v3 key.
    """
    key = current_app.config.get("YOUTUBE_API_KEY", "")
    if not key:
        return [{"error": "YouTube API key not configured"}]

    query = f"{location} travel weather tourism"
    r = requests.get(
        "https://www.googleapis.com/youtube/v3/search",
        params={
            "part": "snippet",
            "q": query,
            "type": "video",
            "maxResults": max_results,
            "key": key,
        },
        timeout=8,
    )
    if r.status_code != 200:
        return [{"error": f"YouTube API error {r.status_code}"}]

    videos = []
    for item in r.json().get("items", []):
        snip = item.get("snippet", {})
        vid_id = item.get("id", {}).get("videoId")
        videos.append({
            "video_id": vid_id,
            "title": snip.get("title"),
            "description": snip.get("description"),
            "thumbnail": snip.get("thumbnails", {}).get("medium", {}).get("url"),
            "url": f"https://www.youtube.com/watch?v={vid_id}",
            "channel": snip.get("channelTitle"),
            "published_at": snip.get("publishedAt"),
        })
    return videos


# ── Google Maps ────────────────────────────────────────────────────────────────

def get_map_embed_url(lat: float, lon: float, location_name: str = "") -> dict:
    """
    Returns a Google Maps embed URL and a static map image URL.
    Requires a Google Maps API key.
    """
    key = current_app.config.get("GOOGLE_MAPS_API_KEY", "")
    query = location_name or f"{lat},{lon}"

    embed_url = (
        f"https://www.google.com/maps/embed/v1/place"
        f"?key={key}&q={requests.utils.quote(query)}"
        f"&center={lat},{lon}&zoom=12"
    ) if key else None

    static_url = (
        f"https://maps.googleapis.com/maps/api/staticmap"
        f"?center={lat},{lon}&zoom=12&size=600x300"
        f"&maptype=roadmap"
        f"&markers=color:red%7C{lat},{lon}"
        f"&key={key}"
    ) if key else None

    return {
        "embed_url": embed_url,
        "static_map_url": static_url,
        "google_maps_link": f"https://www.google.com/maps?q={lat},{lon}",
        "latitude": lat,
        "longitude": lon,
    }


# ── Open-Meteo (free historical weather — no key needed) ─────────────────────

def get_historical_weather(lat: float, lon: float, start: str, end: str) -> list[dict]:
    """
    Pull historical daily weather from Open-Meteo (free, no API key).
    start / end: "YYYY-MM-DD"
    """
    r = requests.get(
        "https://archive-api.open-meteo.com/v1/archive",
        params={
            "latitude": lat,
            "longitude": lon,
            "start_date": start,
            "end_date": end,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,windspeed_10m_max",
            "timezone": "auto",
        },
        timeout=10,
    )
    if r.status_code != 200:
        return []

    d = r.json().get("daily", {})
    dates = d.get("time", [])
    records = []
    for i, date in enumerate(dates):
        records.append({
            "date": date,
            "temp_max_c": d.get("temperature_2m_max", [None])[i],
            "temp_min_c": d.get("temperature_2m_min", [None])[i],
            "precipitation_mm": d.get("precipitation_sum", [None])[i],
            "wind_speed_max_kmh": d.get("windspeed_10m_max", [None])[i],
        })
    return records
