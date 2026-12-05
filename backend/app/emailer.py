"""Optional SMTP email delivery of the PDF itinerary."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage

from .config import settings
from .pdf import build_pdf


def configured() -> bool:
    return bool(settings.smtp_host and settings.smtp_user and settings.smtp_password)


def send_itinerary(trip: dict, recipient: str) -> str:
    if not configured():
        raise RuntimeError("Email delivery is not configured. Set SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD in backend/.env.")
    message = EmailMessage()
    destination = trip.get("itinerary", {}).get("destination", "your trip")
    message["Subject"] = f"Your AI travel itinerary: {destination}"
    message["From"] = settings.email_from
    message["To"] = recipient
    message.set_content(
        f"Hi,\n\nHere is your AI-generated itinerary for {destination}.\n\n"
        "All costs are estimates and no bookings have been made. Verify prices, weather and availability before travelling.\n\n"
        "Safe travels,\nWanderly · AI Travel Companion 2.0"
    )
    message.add_attachment(build_pdf(trip), maintype="application", subtype="pdf", filename=f"itinerary-{trip['id']}.pdf")
    if settings.smtp_port == 465:
        with smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    else:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=20) as smtp:
            smtp.starttls()
            smtp.login(settings.smtp_user, settings.smtp_password)
            smtp.send_message(message)
    return f"Itinerary emailed to {recipient}"
