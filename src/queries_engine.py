from datetime import datetime
from typing import List, Optional, Tuple
from models import LabResult

from temporal_logic import (
    parse_date,
    combine_date_time,
    get_last_measurement_same_day,
    make_datetime,
)


def retrieve_value(
        records: List[LabResult],
        first_name: str,
        last_name: str,
        loinc_num: str,
        measure_date_str: str,
        measure_time_str: Optional[str] = None,
        view_date_str: Optional[str] = None,
        view_time_str: Optional[str] = None,
) -> Optional[LabResult]:
    """
    Retrieve query:
    Returns the value of a test (patient + LOINC) at a specific valid time,
    as seen from a doctor's viewpoint at a specific transaction time.
    If no time is specified for the measurement - select the last measurement of that day
    that was not deleted at the view time.
    """

    # 1) Filter by patient + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
           and r.last_name == last_name
           and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) Determine query time (from doctor's viewpoint)
    if view_date_str and view_time_str:
        viewpoint_dt = combine_date_time(view_date_str, view_time_str)
    elif view_date_str and not view_time_str:
        # If only view date given - assume 00:00
        viewpoint_dt = combine_date_time(view_date_str, "00:00")
    else:
        viewpoint_dt = datetime.now()

    # === Case A: Measurement time was specified ===
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)

        # Versions of the same measurement, as seen at view time
        versions = [
            r for r in relevant
            if r.valid_start == measure_dt and r.transaction_time <= viewpoint_dt
        ]

        if not versions:
            return None

        latest = max(versions, key=lambda r: r.transaction_time)
        if latest.is_deleted:
            return None

        return latest

    # === Case B: No time specified - select last measurement of that day,
    #             based on what still exists at view time ===

    day = parse_date(measure_date_str)

    # All records of that day that entered the database by view time
    same_day = [
        r for r in relevant
        if r.valid_start.date() == day
           and r.transaction_time <= viewpoint_dt
    ]

    if not same_day:
        return None

    # Group by valid_start time (each "measurement" of the day)
    # and select the latest version of each measurement
    latest_per_measure_time: List[LabResult] = []
    seen_times = set()

    for r in sorted(same_day, key=lambda x: (x.valid_start, x.transaction_time)):
        if r.valid_start not in seen_times:
            seen_times.add(r.valid_start)

    # Build map valid_start -> relevant records
    for vs in seen_times:
        versions = [r for r in same_day if r.valid_start == vs]
        latest_version = max(versions, key=lambda r: r.transaction_time)
        latest_per_measure_time.append(latest_version)

    # Filter out measurements deleted at view time
    active_measurements = [r for r in latest_per_measure_time if not r.is_deleted]

    if not active_measurements:
        return None

    # Select the latest measurement of the day (latest valid_start)
    result = max(active_measurements, key=lambda r: r.valid_start)

    return result


def retrieve_history(
        records: List[LabResult],
        first_name: str,
        last_name: str,
        loinc_num: str,
        valid_date_str: Optional[str] = None,
        valid_time_str: Optional[str] = None,
        txn_from_date_str: Optional[str] = None,
        txn_from_time_str: Optional[str] = None,
        txn_to_date_str: Optional[str] = None,
        txn_to_time_str: Optional[str] = None,
) -> List[LabResult]:
    """
    Returns history records of a test (patient + LOINC).

    Parameters:
    - valid_date_str, valid_time_str: The valid time (when measurement was taken)
      If time not specified - returns all measurements of that day
      If date not specified - returns all measurements (any valid time)

    - txn_from/to: Transaction time range (when recorded in database)
      If not specified - uses max range (1.1.1900 to now)

    Logic:
    - Shows only the LATEST version of each measurement (by transaction_time)
    - Does NOT show deleted measurements
    """

    # 1) Filter by patient + LOINC code
    relevant = [
        r for r in records
        if r.first_name == first_name
           and r.last_name == last_name
           and r.loinc_num == loinc_num
    ]

    if not relevant:
        return []

    # 2) Filter by valid time (when measurement was taken)
    if valid_date_str and valid_date_str.strip():
        valid_day = parse_date(valid_date_str)

        if valid_time_str and valid_time_str.strip():
            # Specific date + time: filter by exact valid_start
            valid_dt = combine_date_time(valid_date_str, valid_time_str)
            relevant = [r for r in relevant if r.valid_start == valid_dt]
        else:
            # Only date: filter by that day (any time)
            relevant = [r for r in relevant if r.valid_start.date() == valid_day]

    if not relevant:
        return []

    # 3) Determine transaction time range
    if txn_from_date_str and txn_from_date_str.strip():
        txn_from_dt = make_datetime(txn_from_date_str, txn_from_time_str, default_to_end_of_day=False)
    else:
        txn_from_dt = datetime(1900, 1, 1, 0, 0, 0)

    if txn_to_date_str and txn_to_date_str.strip():
        txn_to_dt = make_datetime(txn_to_date_str, txn_to_time_str, default_to_end_of_day=True)
    else:
        txn_to_dt = datetime.now()

    # Filter by transaction_time within range
    in_txn_range = [
        r for r in relevant
        if txn_from_dt <= r.transaction_time <= txn_to_dt
    ]

    if not in_txn_range:
        return []

    # 4) For each unique valid_start, get only the LATEST version (by transaction_time)
    #    and exclude deleted records
    latest_per_valid_start: dict[datetime, LabResult] = {}

    for r in sorted(in_txn_range, key=lambda x: x.transaction_time):
        # Always update to get the latest version
        latest_per_valid_start[r.valid_start] = r

    # Filter out deleted records
    results = [r for r in latest_per_valid_start.values() if not r.is_deleted]

    # 5) Sort by valid_start
    results.sort(key=lambda r: r.valid_start)

    return results


def update_value(
        records: List[LabResult],
        first_name: str,
        last_name: str,
        loinc_num: str,
        measure_date_str: str,
        measure_time_str: Optional[str],
        new_value: str,
        update_date_str: Optional[str] = None,
        update_time_str: Optional[str] = None,
) -> Optional[Tuple[LabResult, LabResult]]:
    """
    Performs a bi-temporal update of a test value:
    - Locates a measurement of patient+LOINC at a specific measurement time (valid time)
    - Creates a new record with the same valid_start but new value and transaction_time of update time
    - Returns tuple: (previous record that was 'updated', new record)
    If no matching measurement found - returns None.
    """

    # 1) Filter by patient + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
           and r.last_name == last_name
           and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) Determine measurement time (valid time)
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)
    else:
        # If no time specified - update the last measurement of that day
        last_valid_start = get_last_measurement_same_day(relevant, measure_date_str)
        if last_valid_start is None:
            return None
        measure_dt = last_valid_start

    candidates_same_measure_time = [
        r for r in relevant
        if r.valid_start == measure_dt
    ]

    if not candidates_same_measure_time:
        # No measurement at requested time
        return None

    # 3) Determine update time (transaction time of the update)
    if update_date_str and update_time_str:
        update_dt = combine_date_time(update_date_str, update_time_str)
    elif update_date_str and not update_time_str:
        # If only update date given - assume 00:00
        update_dt = make_datetime(update_date_str, None, default_to_end_of_day=False)
    else:
        # If not specified when update was made - now
        update_dt = datetime.now()

    # 4) Select the "latest version before update" (or just the latest)
    before_update = [
        r for r in candidates_same_measure_time
        if r.transaction_time <= update_dt
    ]
    if before_update:
        # First try to select a non-deleted record
        non_deleted_before = [r for r in before_update if not r.is_deleted]
        if non_deleted_before:
            base_record = max(non_deleted_before, key=lambda r: r.transaction_time)
        else:
            # If only deleted records - take the latest from before_update
            base_record = max(before_update, key=lambda r: r.transaction_time)
    else:
        # Edge case - if no before_update at all, use all records at measurement time
        non_deleted_candidates = [r for r in candidates_same_measure_time if not r.is_deleted]
        if non_deleted_candidates:
            base_record = max(non_deleted_candidates, key=lambda r: r.transaction_time)
        else:
            base_record = max(candidates_same_measure_time, key=lambda r: r.transaction_time)

    # 5) Create new record with updated value and transaction_time of update
    new_record = LabResult(
        first_name=base_record.first_name,
        last_name=base_record.last_name,
        loinc_num=base_record.loinc_num,
        value=new_value,
        unit=base_record.unit,
        valid_start=base_record.valid_start,
        transaction_time=update_dt,
        is_deleted=False,
        long_common_name=base_record.long_common_name
    )

    # Add to database (the list)
    records.append(new_record)

    # Return both records: the old one (valid before update) and the new one
    return base_record, new_record


def delete_value(
        records: List[LabResult],
        first_name: str,
        last_name: str,
        loinc_num: str,
        measure_date_str: str,
        measure_time_str: Optional[str],
        delete_date_str: Optional[str] = None,
        delete_time_str: Optional[str] = None,
) -> Optional[Tuple[LabResult, LabResult]]:
    """
    Performs a bi-temporal delete:
    - Locates a measurement of patient+LOINC at a specific measurement time (valid time)
    - Adds a new record with is_deleted=True and transaction_time of delete time
    - Returns tuple: (previous record that was valid, delete tombstone record)
    If no matching measurement found - returns None.
    """

    # 1) Filter by patient + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
           and r.last_name == last_name
           and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) Determine measurement time (valid time)
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)
    else:
        # If no time specified - delete the last measurement of that day
        last_valid_start = get_last_measurement_same_day(relevant, measure_date_str)
        if last_valid_start is None:
            return None
        measure_dt = last_valid_start

    candidates_same_measure_time = [
        r for r in relevant
        if r.valid_start == measure_dt
    ]

    if not candidates_same_measure_time:
        # No measurement at requested time
        return None

    # 3) Determine delete time (transaction time of the delete)
    if delete_date_str and delete_time_str:
        delete_dt = combine_date_time(delete_date_str, delete_time_str)
    elif delete_date_str and not delete_time_str:
        # If only delete date given - assume 00:00
        delete_dt = make_datetime(delete_date_str, None, default_to_end_of_day=False)
    else:
        # If not specified when delete was made - now
        delete_dt = datetime.now()

    # 4) Select the latest version before delete (if exists)
    before_delete = [
        r for r in candidates_same_measure_time
        if r.transaction_time <= delete_dt
    ]
    if before_delete:
        base_record = max(before_delete, key=lambda r: r.transaction_time)
    else:
        # Edge case - if all transaction_time after delete_dt, just take the latest
        base_record = max(candidates_same_measure_time, key=lambda r: r.transaction_time)

    # 5) Create delete tombstone record
    delete_record = LabResult(
        first_name=base_record.first_name,
        last_name=base_record.last_name,
        loinc_num=base_record.loinc_num,
        value=base_record.value,
        unit=base_record.unit,
        valid_start=base_record.valid_start,
        transaction_time=delete_dt,
        is_deleted=True,
        long_common_name=base_record.long_common_name
    )

    records.append(delete_record)

    return base_record, delete_record