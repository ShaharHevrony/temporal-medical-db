from datetime import datetime, time
from typing import Optional, List
from models import LabResult


def parse_date(date_str: str) -> datetime.date:
    """Gets a date in the format dd/mm/yyyy, and returns a date object"""
    return datetime.strptime(date_str, "%d/%m/%Y").date()


def parse_time(time_str: str) -> datetime.time:
    """קולט שעה בפורמט HH:MM ומחזיר time."""
    return datetime.strptime(time_str, "%H:%M").time()


def combine_date_time(date_str: str, time_str: str) -> datetime:
    """מאחד תאריך + שעה למחרוזות ומחזיר datetime."""
    d = parse_date(date_str)
    t = parse_time(time_str)
    return datetime.combine(d, t)


def get_last_measurement_same_day(records: List[LabResult], date_str: str) -> Optional[datetime]:
    """
    מחזיר את זמן המדידה האחרון (valid_start) באותו יום,
    או None אם אין מדידות באותו יום.
    """
    day = parse_date(date_str)
    same_day_records = [r for r in records if r.valid_start.date() == day]

    if not same_day_records:
        return None

    latest = max(same_day_records, key=lambda r: r.valid_start)
    return latest.valid_start


def parse_date(date_str: str) -> datetime.date:
    return datetime.strptime(date_str, "%d/%m/%Y").date()


def parse_time(time_str: str) -> time:
    return datetime.strptime(time_str, "%H:%M").time()


def combine_date_time(date_str: str, time_str: str) -> datetime:
    d = parse_date(date_str)
    t = parse_time(time_str)
    return datetime.combine(d, t)


def make_datetime(date_str: str, time_str: Optional[str], default_to_end_of_day: bool = False) -> datetime:
    """
    יוצר datetime מתאריך ושעה אופציונלית.
    אם time_str=None:
      - אם default_to_end_of_day=True → 23:59:59
      - אחרת → 00:00:00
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
    day = parse_date(date_str)
    same_day_records = [r for r in records if r.valid_start.date() == day]

    if not same_day_records:
        return None

    latest = max(same_day_records, key=lambda r: r.valid_start)
    return latest.valid_start