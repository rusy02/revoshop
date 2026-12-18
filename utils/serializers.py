"""Small helpers that turn database values into JSON-friendly values."""


def money(value):
    """Convert a Decimal amount to a float for JSON (None stays None)."""
    return float(value) if value is not None else None


def iso(value):
    """Convert a datetime to an ISO 8601 string (None stays None)."""
    return value.isoformat() if value is not None else None
