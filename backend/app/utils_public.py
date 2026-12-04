"""Small non-secret display helpers."""
from __future__ import annotations


def inr_text(value) -> str:
    try:
        return f"INR {int(float(value or 0)):,}"
    except (TypeError, ValueError):
        return "INR 0"
