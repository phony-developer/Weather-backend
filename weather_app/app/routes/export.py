"""
/api/export  —  Data export in multiple formats
  GET /json
  GET /csv
  GET /xml
  GET /markdown
  GET /pdf
  All accept optional ?ids=1,2,3 to export a subset.
"""
import csv
import io
import json
from datetime import datetime
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString

from flask import Blueprint, Response, request, jsonify
from app.database import db
from app.models.weather_record import WeatherRecord

export_bp = Blueprint("export", __name__)


def _get_records() -> list[WeatherRecord]:
    ids_param = request.args.get("ids", "").strip()
    if ids_param:
        try:
            ids = [int(i) for i in ids_param.split(",") if i.strip()]
        except ValueError:
            return []
        return WeatherRecord.query.filter(WeatherRecord.id.in_(ids)).order_by(WeatherRecord.id).all()
    return WeatherRecord.query.order_by(WeatherRecord.id).all()


def _timestamp():
    return datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")


# ── JSON ───────────────────────────────────────────────────────────────────────

@export_bp.route("/json")
def export_json():
    records = _get_records()
    data = {
        "exported_at": datetime.utcnow().isoformat(),
        "total": len(records),
        "records": [r.to_dict() for r in records],
    }
    payload = json.dumps(data, indent=2, default=str)
    return Response(
        payload,
        mimetype="application/json",
        headers={"Content-Disposition": f'attachment; filename="weather_export_{_timestamp()}.json"'},
    )


# ── CSV ────────────────────────────────────────────────────────────────────────

@export_bp.route("/csv")
def export_csv():
    records = _get_records()
    output = io.StringIO()
    writer = csv.writer(output)

    headers = [
        "id", "location_query", "resolved_location", "country",
        "latitude", "longitude", "date_from", "date_to",
        "temperature_c", "feels_like_c", "temp_min_c", "temp_max_c",
        "humidity", "pressure_hpa", "wind_speed_ms", "wind_direction_deg",
        "weather_main", "weather_description", "weather_icon",
        "visibility_m", "cloudiness_pct", "uv_index",
        "notes", "created_at", "updated_at",
    ]
    writer.writerow(headers)

    for r in records:
        writer.writerow([
            r.id, r.location_query, r.resolved_location, r.country,
            r.latitude, r.longitude, r.date_from, r.date_to,
            r.temperature_c, r.feels_like_c, r.temp_min_c, r.temp_max_c,
            r.humidity, r.pressure_hpa, r.wind_speed_ms, r.wind_direction_deg,
            r.weather_main, r.weather_description, r.weather_icon,
            r.visibility_m, r.cloudiness_pct, r.uv_index,
            r.notes, r.created_at, r.updated_at,
        ])

    csv_data = output.getvalue()
    return Response(
        csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="weather_export_{_timestamp()}.csv"'},
    )


# ── XML ────────────────────────────────────────────────────────────────────────

@export_bp.route("/xml")
def export_xml():
    records = _get_records()
    root = Element("WeatherExport")
    root.set("exported_at", datetime.utcnow().isoformat())
    root.set("total", str(len(records)))

    for r in records:
        rec_el = SubElement(root, "Record", id=str(r.id))
        fields = {
            "LocationQuery": r.location_query,
            "ResolvedLocation": r.resolved_location,
            "Country": r.country,
            "Latitude": str(r.latitude),
            "Longitude": str(r.longitude),
            "DateFrom": str(r.date_from),
            "DateTo": str(r.date_to),
            "TemperatureC": str(r.temperature_c),
            "FeelsLikeC": str(r.feels_like_c),
            "TempMinC": str(r.temp_min_c),
            "TempMaxC": str(r.temp_max_c),
            "Humidity": str(r.humidity),
            "WeatherMain": str(r.weather_main),
            "WeatherDescription": str(r.weather_description),
            "WindSpeedMs": str(r.wind_speed_ms),
            "PressureHpa": str(r.pressure_hpa),
            "Notes": str(r.notes or ""),
            "CreatedAt": r.created_at.isoformat() if r.created_at else "",
        }
        for tag, val in fields.items():
            child = SubElement(rec_el, tag)
            child.text = val if val != "None" else ""

    raw_xml = tostring(root, encoding="unicode")
    pretty_xml = parseString(raw_xml).toprettyxml(indent="  ")
    return Response(
        pretty_xml,
        mimetype="application/xml",
        headers={"Content-Disposition": f'attachment; filename="weather_export_{_timestamp()}.xml"'},
    )


# ── Markdown ───────────────────────────────────────────────────────────────────

@export_bp.route("/markdown")
def export_markdown():
    records = _get_records()
    lines = [
        "# Weather Records Export",
        f"> Exported at: {datetime.utcnow().isoformat()} UTC  ",
        f"> Total records: {len(records)}",
        "",
    ]

    for r in records:
        lines += [
            f"## Record #{r.id} — {r.resolved_location}",
            "",
            f"| Field | Value |",
            f"|---|---|",
            f"| Location Query | `{r.location_query}` |",
            f"| Resolved | {r.resolved_location} |",
            f"| Country | {r.country} |",
            f"| Coordinates | {r.latitude}, {r.longitude} |",
            f"| Date Range | {r.date_from} → {r.date_to} |",
            f"| Temperature | {r.temperature_c} °C (feels like {r.feels_like_c} °C) |",
            f"| Min / Max | {r.temp_min_c} °C / {r.temp_max_c} °C |",
            f"| Humidity | {r.humidity}% |",
            f"| Pressure | {r.pressure_hpa} hPa |",
            f"| Wind | {r.wind_speed_ms} m/s @ {r.wind_direction_deg}° |",
            f"| Condition | {r.weather_main} — {r.weather_description} |",
            f"| Cloudiness | {r.cloudiness_pct}% |",
            f"| Visibility | {r.visibility_m} m |",
            f"| Notes | {r.notes or '—'} |",
            f"| Created | {r.created_at} |",
            "",
        ]

    md = "\n".join(lines)
    return Response(
        md,
        mimetype="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="weather_export_{_timestamp()}.md"'},
    )


# ── PDF ────────────────────────────────────────────────────────────────────────

@export_bp.route("/pdf")
def export_pdf():
    """Generate a PDF report using reportlab."""
    try:
        from reportlab.lib.pagesizes import letter
        from reportlab.lib import colors
        from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
        from reportlab.lib.styles import getSampleStyleSheet
    except ImportError:
        return jsonify({"error": "reportlab not installed. Run: pip install reportlab"}), 500

    records = _get_records()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(buffer, pagesize=letter, rightMargin=36, leftMargin=36,
                            topMargin=54, bottomMargin=36)
    styles = getSampleStyleSheet()
    elements = []

    # Title
    elements.append(Paragraph("Weather Records Report", styles["Title"]))
    elements.append(Paragraph(
        f"Exported: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} | "
        f"Total: {len(records)} records",
        styles["Normal"]
    ))
    elements.append(Spacer(1, 12))

    # Table
    col_headers = ["ID", "Location", "Date Range", "Temp °C", "Humidity", "Condition"]
    table_data = [col_headers]
    for r in records:
        table_data.append([
            str(r.id),
            r.resolved_location or r.location_query,
            f"{r.date_from}\n{r.date_to}",
            f"{r.temperature_c}",
            f"{r.humidity}%",
            f"{r.weather_main}\n{r.weather_description}",
        ])

    col_widths = [30, 140, 80, 55, 55, 140]
    t = Table(table_data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2563EB")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#EFF6FF")]),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#BFDBFE")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    elements.append(t)

    elements.append(Spacer(1, 20))
    elements.append(Paragraph(
        "PM Accelerator — Empowering product managers through mentorship and real-world experience.",
        styles["Italic"]
    ))

    doc.build(elements)
    buffer.seek(0)

    return Response(
        buffer.read(),
        mimetype="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="weather_report_{_timestamp()}.pdf"'},
    )
