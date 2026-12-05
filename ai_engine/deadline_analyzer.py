"""Deadline-aware intelligence module with injectable current date."""

from datetime import date, datetime


def resolve_current_date(current_date=None):
    """Resolve an injectable date (date, datetime, or YYYY-MM-DD string) safely."""
    if current_date is None:
        return date.today()
    if isinstance(current_date, datetime):
        return current_date.date()
    if isinstance(current_date, date):
        return current_date
    if isinstance(current_date, str) and current_date.strip():
        return date.fromisoformat(current_date.strip()[:10])
    raise ValueError(f"Unsupported current_date value: {current_date!r}")


def parse_deadline(deadline_value):
    """Parse an opportunity deadline string safely without inventing dates."""
    if isinstance(deadline_value, datetime):
        return deadline_value.date()
    if isinstance(deadline_value, date):
        return deadline_value
    if not isinstance(deadline_value, str) or not deadline_value.strip():
        return None

    cleaned = deadline_value.strip()
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(cleaned[:10], fmt).date()
        except ValueError:
            continue

    try:
        return datetime.fromisoformat(cleaned.replace("Z", "+00:00")).date()
    except ValueError:
        return None


def analyze_deadline(
    deadline_value,
    current_date=None,
    estimated_learning_hours=None,
    daily_learning_hours=2.0,
    upcoming_window_days=14,
):
    """Analyze deadline timing, remaining days, and preparation feasibility."""
    ref_date = resolve_current_date(current_date)
    daily_hours = max(0.25, float(daily_learning_hours or 2.0))

    if deadline_value is None or (isinstance(deadline_value, str) and not deadline_value.strip()):
        return {
            "deadline": "",
            "status": "missing",
            "days_remaining": None,
            "is_expired": False,
            "is_upcoming": False,
            "preparation_time_available_hours": None,
            "fits_available_time": None,
        }

    parsed = parse_deadline(deadline_value)
    if parsed is None:
        return {
            "deadline": str(deadline_value),
            "status": "invalid",
            "days_remaining": None,
            "is_expired": False,
            "is_upcoming": False,
            "preparation_time_available_hours": None,
            "fits_available_time": None,
        }

    days_remaining = (parsed - ref_date).days
    is_expired = days_remaining < 0
    is_upcoming = 0 <= days_remaining <= upcoming_window_days
    prep_hours = round(max(0, days_remaining) * daily_hours, 1) if not is_expired else 0.0

    fits_time = None
    if not is_expired and estimated_learning_hours is not None:
        try:
            fits_time = float(estimated_learning_hours) <= prep_hours
        except (TypeError, ValueError):
            fits_time = None

    return {
        "deadline": parsed.isoformat(),
        "status": "expired" if is_expired else "valid",
        "days_remaining": days_remaining,
        "is_expired": is_expired,
        "is_upcoming": is_upcoming,
        "preparation_time_available_hours": prep_hours,
        "fits_available_time": fits_time,
    }


def analyze_catalogue_deadlines(
    opportunities,
    current_date=None,
    daily_learning_hours=2.0,
    upcoming_window_days=14,
):
    """Summarize deadlines across an opportunity catalogue."""
    ref_date = resolve_current_date(current_date)
    expired = []
    upcoming = []
    missing = []
    invalid = []

    for opp in (opportunities or []):
        if not isinstance(opp, dict):
            continue
        info = analyze_deadline(
            opp.get("deadline"),
            current_date=ref_date,
            daily_learning_hours=daily_learning_hours,
            upcoming_window_days=upcoming_window_days,
        )
        entry = {
            "opportunity_id": opp.get("id", opp.get("opportunity_id")),
            "title": opp.get("title", ""),
            **info,
        }
        if info["status"] == "expired":
            expired.append(entry)
        elif info["status"] == "missing":
            missing.append(entry)
        elif info["status"] == "invalid":
            invalid.append(entry)
        elif info["is_upcoming"]:
            upcoming.append(entry)

    upcoming.sort(key=lambda item: item["days_remaining"])

    return {
        "reference_date": ref_date.isoformat(),
        "daily_learning_hours": float(daily_learning_hours or 2.0),
        "expired_count": len(expired),
        "upcoming_count": len(upcoming),
        "missing_deadline_count": len(missing),
        "invalid_deadline_count": len(invalid),
        "upcoming_deadlines": upcoming,
        "expired_opportunities": expired,
    }
