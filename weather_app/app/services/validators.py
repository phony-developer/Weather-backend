"""
Input validation utilities.
"""
from datetime import date, datetime


def validate_date_range(date_from_str: str, date_to_str: str) -> tuple[date, date]:
    """
    Parse and validate date range strings (YYYY-MM-DD).
    Returns (date_from, date_to) or raises ValueError.
    """
    try:
        date_from = datetime.strptime(date_from_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"Invalid date_from '{date_from_str}'. Expected format YYYY-MM-DD.")

    try:
        date_to = datetime.strptime(date_to_str, "%Y-%m-%d").date()
    except ValueError:
        raise ValueError(f"Invalid date_to '{date_to_str}'. Expected format YYYY-MM-DD.")

    if date_from > date_to:
        raise ValueError("date_from must be on or before date_to.")

    max_range_days = 365
    delta = (date_to - date_from).days
    if delta > max_range_days:
        raise ValueError(f"Date range too large ({delta} days). Max allowed: {max_range_days} days.")

    return date_from, date_to


def validate_notes(notes: str | None, max_len: int = 1000) -> str | None:
    if notes is None:
        return None
    notes = notes.strip()
    if len(notes) > max_len:
        raise ValueError(f"Notes must be {max_len} characters or fewer.")
    return notes or None
