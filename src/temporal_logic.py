from datetime import datetime, time
from typing import Optional, List
from models import LabResult


def parse_date(date_str: str) -> datetime.date:
    """Parses a date in format dd/mm/yyyy and returns a date object."""
    return datetime.strptime(date_str, "%d/%m/%Y").date()


def parse_time(time_str: str) -> time:
    """Parses a time in format HH:MM and returns a time object."""
    return datetime.strptime(time_str, "%H:%M").time()


def combine_date_time(date_str: str, time_str: str) -> datetime:
    """Combines date + time strings and returns a datetime object."""
    d = parse_date(date_str)
    t = parse_time(time_str)
    return datetime.combine(d, t)


def make_datetime(date_str: str, time_str: Optional[str], default_to_end_of_day: bool = False) -> datetime:
    """
    Creates a datetime from date and optional time.
    If time_str=None:
      - If default_to_end_of_day=True -> 23:59:59
      - Otherwise -> 00:00:00
    """
    d = parse_date(date_str)
    if time_str:
        t = parse_time(time_str)
    else:
        if default_to_end_of_day:
            t = time(23, 59, 59)
        else:
            t = time(0, 0, 0)
    return datetime.combine(d, t)


def get_last_measurement_same_day(records: List[LabResult], date_str: str) -> Optional[datetime]:
    """
    Returns the last measurement time (valid_start) on the same day,
    or None if no measurements exist on that day.
    """
    day = parse_date(date_str)
    same_day_records = [r for r in records if r.valid_start.date() == day]

    if not same_day_records:
        return None

    latest = max(same_day_records, key=lambda r: r.valid_start)
    return latest.valid_start