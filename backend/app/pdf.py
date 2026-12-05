"""PDF export using ReportLab (no external service required)."""
from __future__ import annotations

import io

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from .utils_public import inr_text


def build_pdf(trip: dict) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, topMargin=16 * mm, bottomMargin=14 * mm, leftMargin=16 * mm, rightMargin=16 * mm)
    styles = getSampleStyleSheet()
    h1 = ParagraphStyle("H1", parent=styles["Heading1"], fontSize=21, textColor=colors.HexColor("#0f6e7d"))
    h2 = ParagraphStyle("H2", parent=styles["Heading2"], fontSize=13, textColor=colors.HexColor("#0b1b2b"))
    body = ParagraphStyle("Body", parent=styles["BodyText"], fontSize=9, leading=13)
    small = ParagraphStyle("Small", parent=body, fontSize=8, textColor=colors.HexColor("#64748b"))
    story = []

    it, req = trip.get("itinerary", {}), trip.get("request", {})
    story.append(Paragraph(f"{it.get('destination', 'Trip')} — AI Itinerary", h1))
    story.append(Paragraph(f"From {req.get('starting_location')} · {req.get('duration_days')} days · {req.get('travellers')} travellers · starts {req.get('travel_start_date')}", body))
    story.append(Paragraph(f"Estimated total: {inr_text(it.get('budget_breakdown', {}).get('total'))} · Stated budget: {inr_text(req.get('budget_inr'))}", body))
    verdict = it.get("budget_verdict", {})
    story.append(Paragraph(f"Budget verdict: {'Within estimate' if verdict.get('fits_budget') else 'OVER BUDGET'} — {verdict.get('message', '')}", body))
    story.append(Spacer(1, 6))

    story.append(Paragraph("Overview", h2))
    story.append(Paragraph(str(it.get("overview", "")), body))
    story.append(Spacer(1, 6))

    insights = it.get("budget_insights") or {}
    if insights:
        story.append(Paragraph(
            f"Per person: {inr_text(insights.get('per_person'))} · Per day: {inr_text(insights.get('per_day'))} · "
            f"Per person per day: {inr_text(insights.get('per_person_per_day'))}",
            body,
        ))
        story.append(Spacer(1, 4))

    story.append(Paragraph("Budget breakdown (estimates)", h2))
    breakdown = it.get("budget_breakdown", {})
    table_data = [["Category", "Estimated cost (INR)"]] + [
        [key.replace("_", " ").title(), inr_text(breakdown.get(key))]
        for key in ("transport", "accommodation", "food", "activities", "miscellaneous", "total")
    ]
    table = Table(table_data, colWidths=[110, 120])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f6e7d")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 9),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ]))
    story.append(table)
    story.append(Spacer(1, 8))

    story.append(Paragraph("Day-wise itinerary", h2))
    for day in it.get("daily_itinerary", []):
        story.append(Paragraph(f"Day {day.get('day')}: {day.get('title', '')}", h2))
        rows = [["Time", "Place", "Details", "Est. cost", "Travel"]]
        for a in day.get("activities", []):
            rows.append([
                str(a.get("time", "")),
                Paragraph(str(a.get("place", "")), small),
                Paragraph(str(a.get("description", "")), small),
                inr_text(a.get("estimated_cost")),
                Paragraph(str(a.get("travel_duration", "")), small),
            ])
        table = Table(rows, colWidths=[36, 100, 190, 62, 70])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#e2e8f0")),
            ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#cbd5e1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(table)
        story.append(Spacer(1, 6))

    route = it.get("route") or {}
    if route.get("available"):
        story.append(Paragraph("Estimated route", h2))
        story.append(Paragraph(
            f"{route.get('total_distance_km', 0)} km · about {int(route.get('estimated_minutes') or 0)} minutes "
            f"by {route.get('mode', 'Car')} (local legs). {route.get('note', '')}",
            body,
        ))
        for day_route in route.get("days") or []:
            story.append(Paragraph(
                f"Day {day_route.get('day')}: {' → '.join(day_route.get('optimized_order') or [])}",
                small,
            ))
        story.append(Spacer(1, 6))

    weather = trip.get("weather") or {}
    if weather.get("available"):
        story.append(Paragraph("Weather context", h2))
        story.append(Paragraph(
            f"{weather.get('summary', 'Forecast')} · {weather.get('temperature_2m', '—')}°C at {weather.get('location', it.get('destination', ''))}. "
            "Source: Open-Meteo. Confirm the forecast closer to departure.",
            body,
        ))
        story.append(Spacer(1, 6))

    recommendations = it.get("recommendations") or []
    if recommendations:
        model = it.get("recommendation_model") or {}
        story.append(Paragraph("Explainable recommendations", h2))
        story.append(Paragraph(
            f"Model: {model.get('version', 'content-tfidf-v1')} · content-based ranking, not live ratings or reviews.",
            small,
        ))
        for place in recommendations[:6]:
            reasons = "; ".join((place.get("reasons") or [])[:2])
            story.append(Paragraph(
                f"• {place.get('name')} — calculated score {place.get('score')}/100. {reasons}",
                body,
            ))
        story.append(Spacer(1, 6))

    for title, key in (("Travel tips", "travel_tips"), ("Packing", "packing_suggestions"), ("Alternatives", "alternative_activities")):
        story.append(Paragraph(title, h2))
        for item in it.get(key, []):
            story.append(Paragraph(f"• {item}", body))
        story.append(Spacer(1, 4))

    quality = trip.get("data_quality") or {}
    story.append(Paragraph("Generation and data-quality notes", h2))
    story.append(Paragraph(
        f"Mode: {trip.get('mode', 'mock')} · AI source: {trip.get('ai_source', 'local')} · "
        f"weather: {quality.get('weather', 'unavailable')} · places: {quality.get('places', 'unavailable')}.",
        small,
    ))
    for warning in trip.get("warnings") or []:
        story.append(Paragraph(f"• {warning}", small))

    story.append(Spacer(1, 8))
    story.append(Paragraph("Disclaimer: All prices, durations and suggestions are AI estimates. No availability, opening hours, weather conditions or bookings are verified by this application. Verify with official sources before travelling.", small))
    story.append(Paragraph(f"Generated by Wanderly · AI Travel Companion 2.0 in {trip.get('mode', 'mock')} mode.", small))

    doc.build(story)
    return buffer.getvalue()
