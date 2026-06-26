# PM Accelerator — Weather App Backend (Tech Assessment #2)

Author: Hammad
Role Applied: Backend Intern  
Stack: Python 3.11 · Flask · MySQL · SQLAlchemy · OpenWeatherMap · YouTube API · Google Maps API

> **About PM Accelerator:**
> Product Manager Accelerator is a global community empowering aspiring and existing product managers with the skills, network, and opportunities to accelerate their PM careers through mentorship, real-world projects, and industry connections. [LinkedIn →](https://www.linkedin.com/company/product-manager-accelerator/)

---

##  What's Implemented

Requirement 

 Location input (city, zip, GPS, landmark) 
 Real-time current weather (OpenWeatherMap) 
 5-day forecast 
 Date range input + validation 
 Location validation + fuzzy geocoding 
 MySQL persistence (SQLAlchemy ORM) 
 **CREATE** — save weather + date range 
 **READ** — list all / get one, with pagination & filters
 **UPDATE** — edit date range, notes, re-fetch on location change 
 **DELETE** — remove a record
  YouTube API integration 
 Google Maps embed + static map 
 Open-Meteo historical data (free, no key) 
 Export to **JSON** 
 Export to **CSV** 
 Export to **XML** 
 Export to **Markdown** 
 Export to **PDF** (reportlab) 
 Error handling (validation, 404s, API failures) 

---

## Getting Started

### 1. Prerequisites
- Python 3.10+
- MySQL 8.x running locally (or Docker)
- API keys (see below)

### 2. Clone & install
```bash
git clone https://github.com/phony-developer/Weather-backend.git
cd weather-backend

python -m venv .venv
source .venv/bin/activate     
pip install -r requirements.txt
```

### 3. Create MySQL database
```bash
mysql -u root -p < init_db.sql
# or just create the DB; SQLAlchemy auto-creates the table on first run
mysql -u root -p -e "CREATE DATABASE weather_app CHARACTER SET utf8mb4;"
```

### 4. Configure environment
```bash
cp .env.example .env
# Edit .env and fill in your MySQL credentials + API keys
```

#### API Keys needed
 Service         | Where to get 
                 | 
 OpenWeatherMap  | https://openweathermap.org/api (free tier) 
 YouTube Data v3 | Google Cloud Console → APIs & Services 
 Google Maps     | Google Cloud Console → Maps Embed API + Static Maps API 

> Historical weather (Open-Meteo) requires **no API key**.

### 5. Run
```bash
python run.py
# Server starts on http://localhost:5000
```

---


### Weather (live, no DB)

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/weather/current?location=<query>` | Current weather |
| GET | `/api/weather/forecast?location=<query>` | 5-day forecast |
| GET | `/api/weather/historical?location=<q>&from=YYYY-MM-DD&to=YYYY-MM-DD` | Historical daily |
| GET | `/api/weather/youtube?location=<query>` | YouTube videos |
| GET | `/api/weather/maps?location=<query>` | Google Maps data |

**Location query** accepts: city name, zip code, `lat,lon` coordinates, or any landmark.

```bash
curl "http://localhost:5000/api/weather/current?location=New+York"
curl "http://localhost:5000/api/weather/current?location=10001"
curl "http://localhost:5000/api/weather/current?location=40.7128,-74.0060"
curl "http://localhost:5000/api/weather/forecast?location=London,UK"
curl "http://localhost:5000/api/weather/historical?location=Paris&from=2024-01-01&to=2024-01-07"
```

---

### Records (CRUD with MySQL)

#### CREATE
```bash
POST /api/records/
Content-Type: application/json

{
  "location": "Tokyo",
  "date_from": "2025-06-01",
  "date_to": "2025-06-07",
  "notes": "Summer vacation planning"
}
```

#### READ ALL
```bash
GET /api/records/?page=1&per_page=20
GET /api/records/?location=Tokyo
GET /api/records/?country=JP
```

#### READ ONE
```bash
GET /api/records/1
```

#### UPDATE
```bash
PUT /api/records/1
Content-Type: application/json

{
  "date_from": "2025-07-01",
  "date_to": "2025-07-10",
  "notes": "Updated trip dates",
  "location": "Osaka"    # optional — re-fetches weather
}
```

#### DELETE
```bash
DELETE /api/records/1
```

---

### Export

All export endpoints accept optional `?ids=1,2,3` to export a subset.

| Endpoint | Format |
|---|---|
| `GET /api/export/json` | JSON |
| `GET /api/export/csv` | CSV |
| `GET /api/export/xml` | XML |
| `GET /api/export/markdown` | Markdown |
| `GET /api/export/pdf` | PDF |

```bash
curl "http://localhost:5000/api/export/csv" -o weather_records.csv
curl "http://localhost:5000/api/export/pdf?ids=1,2,3" -o report.pdf
```

---

## Project Structure

```
weather_app/
├── run.py                    # Entry point
├── requirements.txt
├── .env.example
├── init_db.sql               # MySQL schema reference
└── app/
    ├── __init__.py           # App factory
    ├── config.py             # Configuration
    ├── database.py           # SQLAlchemy setup
    ├── models/
    │   └── weather_record.py # WeatherRecord ORM model
    ├── routes/
    │   ├── weather.py        # /api/weather (live endpoints)
    │   ├── records.py        # /api/records (CRUD)
    │   └── export.py         # /api/export (multi-format)
    └── services/
        ├── weather_service.py      # OWM geocoding + weather
        ├── third_party_service.py  # YouTube, Maps, Open-Meteo
        └── validators.py           # Input validation
```

---

##  Design Decisions

- **Fuzzy location resolution** — tries coordinate parse → zip code → city name in sequence, returning the best match from OWM's geocoding API
- **Date range validation** — rejects inverted ranges and ranges > 365 days
- **Immutable weather snapshot** — weather data reflects what was fetched; to refresh, update `location` which triggers a re-fetch
- **Pagination** — all list endpoints are paginated to handle large datasets
- **Historical data via Open-Meteo** — free, no API key, perfect complement to OWM for past data
- **PDF with reportlab** — no external service needed, pure Python

---

##  Validation Rules

Field                 | Rule 

`location`            | Must resolve via geocoding; error returned if not found 
`date_from / date_to` | `YYYY-MM-DD` format; from ≤ to; max 365-day span 
`notes`               | Max 1000 characters 

---

## Dependencies

```
flask             Web framework
flask-sqlalchemy  ORM
flask-cors        CORS headers
pymysql           MySQL driver
python-dotenv     .env loading
requests          HTTP calls
reportlab         PDF generation
```
