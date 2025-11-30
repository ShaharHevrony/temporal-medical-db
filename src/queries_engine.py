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
    שאילתת אחזור:
    מחזירה את הערך של בדיקה (חולה + LOINC) בזמן valid מסוים,
    כפי שנראה מנקודת מבט של רופא בזמן view (transaction time).
    אם לא ניתנת שעה למדידה – נבחר את המדידה האחרונה באותו יום
    שעוד לא נמחקה בזמן ה-view.
    """

    # 1) סינון לפי חולה + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
        and r.last_name == last_name
        and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) קביעת זמן השאילתה (מנקודת מבט של הרופא)
    if view_date_str and view_time_str:
        viewpoint_dt = combine_date_time(view_date_str, view_time_str)
    elif view_date_str and not view_time_str:
        # אם נתנו רק תאריך view – נניח 00:00
        viewpoint_dt = combine_date_time(view_date_str, "00:00")
    else:
        viewpoint_dt = datetime.now()

    # === מקרה א': נתנו גם שעה של המדידה ===
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)

        # גרסאות של אותה מדידה, כפי שהן נראות בזמן ה-view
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

    # === מקרה ב': לא נתנו שעה → צריך לבחור את המדידה האחרונה באותו יום,
    #               לפי מה שעדיין קיים בזמן ה-view ===

    day = parse_date(measure_date_str)

    # כל הרשומות של אותו יום שנכנסו למסד עד זמן ה-view
    same_day = [
        r for r in relevant
        if r.valid_start.date() == day
        and r.transaction_time <= viewpoint_dt
    ]

    if not same_day:
        return None

    # מקבצים לפי זמן valid_start (כל "מדידה" ביום)
    # ובוחרים את הגרסה האחרונה של כל מדידה
    latest_per_measure_time: List[LabResult] = []
    seen_times = set()

    for r in sorted(same_day, key=lambda x: (x.valid_start, x.transaction_time)):
        if r.valid_start not in seen_times:
            # נאסוף מאוחר יותר – נעדכן תמיד לגרסה האחרונה
            seen_times.add(r.valid_start)

    # נבנה מפה valid_start -> הרשומות הרלוונטיות
    for vs in seen_times:
        versions = [r for r in same_day if r.valid_start == vs]
        latest_version = max(versions, key=lambda r: r.transaction_time)
        latest_per_measure_time.append(latest_version)

    # מסננים מדידות שמחוקות בזמן ה-view
    active_measurements = [r for r in latest_per_measure_time if not r.is_deleted]

    if not active_measurements:
        return None

    # בוחרים את המדידה המאוחרת ביותר ביום (valid_start הכי מאוחר)
    result = max(active_measurements, key=lambda r: r.valid_start)

    return result


def retrieve_history(
    records: List[LabResult],
    first_name: str,
    last_name: str,
    loinc_num: str,
    from_date_str: Optional[str] = None,
    from_time_str: Optional[str] = None,
    to_date_str: Optional[str] = None,
    to_time_str: Optional[str] = None,
    view_date_str: Optional[str] = None,
    view_time_str: Optional[str] = None,
) -> List[LabResult]:
    """
    מחזירה את כל רשומות ההיסטוריה של בדיקה (חולה + LOINC)
    בטווח valid time מסוים, כפי שנראות מנקודת מבט (transaction time) של הרופא.
    """

    # 1) סינון לפי חולה + קוד
    relevant = [
        r for r in records
        if r.first_name == first_name
        and r.last_name == last_name
        and r.loinc_num == loinc_num
    ]

    if not relevant:
        return []

    # 2) קביעת טווח ה-valid time
    # אם לא הוגדר from_date → 1/1/1900
    if from_date_str is None or from_date_str.strip() == "":
        from_dt = datetime(1900, 1, 1, 0, 0, 0)
    else:
        from_dt = make_datetime(from_date_str, from_time_str, default_to_end_of_day=False)

    # אם לא הוגדר to_date → עכשיו
    if to_date_str is None or to_date_str.strip() == "":
        to_dt = datetime.now()
    else:
        to_dt = make_datetime(to_date_str, to_time_str, default_to_end_of_day=True)

    # סינון לפי valid_start בטווח
    in_valid_range = [
        r for r in relevant
        if from_dt <= r.valid_start <= to_dt
    ]

    if not in_valid_range:
        return []

    # 3) קביעת זמן השאילתה (מנקודת מבט של הרופא)
    if view_date_str and view_time_str:
        viewpoint_dt = combine_date_time(view_date_str, view_time_str)
    else:
        viewpoint_dt = datetime.now()

    # סינון לפי transaction_time ≤ זמן השאילתה
    visible_to_doctor = [
        r for r in in_valid_range
        if r.transaction_time <= viewpoint_dt
    ]

    # 4) מיון לפי valid_start ואז transaction_time (כדי לראות יפה את ההיסטוריה)
    visible_to_doctor.sort(key=lambda r: (r.valid_start, r.transaction_time))

    return visible_to_doctor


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
    מבצע עדכון ערך בדיקה באופן בי-טמפורלי:
    - מאתר מדידה של חולה+LOINC בזמן מדידה מסוים (valid time)
    - יוצר רשומה חדשה עם אותו valid_start אבל עם value חדש ו-transaction_time של זמן העדכון
    - מחזיר זוג: (הרשומה הקודמת שנחשבת 'עודכנה', הרשומה החדשה)
    אם לא נמצאה מדידה מתאימה – מחזיר None.
    """

    # 1) סינון לפי חולה + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
        and r.last_name == last_name
        and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) קביעת זמן המדידה (valid time)
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)
    else:
        # אם לא ציינו שעה – נעדכן את המדידה האחרונה באותו יום
        last_valid_start = get_last_measurement_same_day(relevant, measure_date_str)
        if last_valid_start is None:
            return None
        measure_dt = last_valid_start

    candidates_same_measure_time = [
        r for r in relevant
        if r.valid_start == measure_dt
    ]

    if not candidates_same_measure_time:
        # אין בכלל מדידה בזמן המבוקש
        return None

    # 3) קביעת זמן העדכון (transaction time של העדכון)
    if update_date_str and update_time_str:
        update_dt = combine_date_time(update_date_str, update_time_str)
    elif update_date_str and not update_time_str:
        # אם נתנו רק תאריך לעדכון – נניח שעה 00:00
        update_dt = make_datetime(update_date_str, None, default_to_end_of_day=False)
    else:
        # אם לא ציינו מתי העדכון נעשה – עכשיו
        update_dt = datetime.now()

    # 4) בוחרים את הגרסה "האחרונה לפני העדכון" (או בכלל האחרונה)
    # אם רוצים להיות מאוד קפדנים:
    before_update = [
        r for r in candidates_same_measure_time
        if r.transaction_time <= update_dt
    ]
    if before_update:
        # קודם מנסים לבחור רשומה שאינה מחוקה
        non_deleted_before = [r for r in before_update if not r.is_deleted]
        if non_deleted_before:
            base_record = max(non_deleted_before, key=lambda r: r.transaction_time)
        else:
            # אם מכל סיבה יש רק מחוקות – ניקח את המאוחרת מכל before_update
            base_record = max(before_update, key=lambda r: r.transaction_time)
    else:
        # במקרה קצה – אם אין before_update בכלל, מתבססים על כל הרשומות בזמן המדידה
        non_deleted_candidates = [r for r in candidates_same_measure_time if not r.is_deleted]
        if non_deleted_candidates:
            base_record = max(non_deleted_candidates, key=lambda r: r.transaction_time)
        else:
            base_record = max(candidates_same_measure_time, key=lambda r: r.transaction_time)

    # 5) יצירת רשומה חדשה עם value מעודכן ו-transaction_time של העדכון
    new_record = LabResult(
        first_name=base_record.first_name,
        last_name=base_record.last_name,
        loinc_num=base_record.loinc_num,
        value=new_value,
        unit=base_record.unit,
        valid_start=base_record.valid_start,
        transaction_time=update_dt,
        is_deleted=False
    )

    # מוסיפים למסד הנתונים (הרשימה)
    records.append(new_record)

    # מחזירים את שתי הרשומות: הישנה (שעד העדכון הייתה בתוקף) והחדשה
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
    מבצע מחיקה בי-טמפורלית:
    - מאתר מדידה של חולה+LOINC בזמן מדידה מסוים (valid time)
    - מוסיף רשומה חדשה עם is_deleted=True ו-transaction_time של זמן המחיקה
    - מחזיר זוג: (הרשומה הקודמת שהייתה בתוקף, רשומת המחיקה)
    אם לא נמצאה מדידה מתאימה – מחזיר None.
    """

    # 1) סינון לפי חולה + LOINC
    relevant = [
        r for r in records
        if r.first_name == first_name
        and r.last_name == last_name
        and r.loinc_num == loinc_num
    ]

    if not relevant:
        return None

    # 2) קביעת זמן המדידה (valid time)
    if measure_time_str:
        measure_dt = combine_date_time(measure_date_str, measure_time_str)
    else:
        # אם לא ציינו שעה – נבטל את המדידה האחרונה באותו יום
        last_valid_start = get_last_measurement_same_day(relevant, measure_date_str)
        if last_valid_start is None:
            return None
        measure_dt = last_valid_start

    candidates_same_measure_time = [
        r for r in relevant
        if r.valid_start == measure_dt
    ]

    if not candidates_same_measure_time:
        # אין בכלל מדידה בזמן המבוקש
        return None

    # 3) קביעת זמן המחיקה (transaction time של המחיקה)
    if delete_date_str and delete_time_str:
        delete_dt = combine_date_time(delete_date_str, delete_time_str)
    elif delete_date_str and not delete_time_str:
        # אם נתנו רק תאריך למחיקה – נניח 00:00
        delete_dt = make_datetime(delete_date_str, None, default_to_end_of_day=False)
    else:
        # אם לא ציינו מתי המחיקה נעשית – עכשיו
        delete_dt = datetime.now()

    # 4) בוחרים את הגרסה האחרונה לפני המחיקה (אם יש כזו)
    before_delete = [
        r for r in candidates_same_measure_time
        if r.transaction_time <= delete_dt
    ]
    if before_delete:
        base_record = max(before_delete, key=lambda r: r.transaction_time)
    else:
        # מקרה קצה – אם כל ה-transaction_time אחרי delete_dt, ניקח פשוט את המאוחרת ביותר
        base_record = max(candidates_same_measure_time, key=lambda r: r.transaction_time)

    # 5) יצירת רשומת מחיקה (tombstone)
    delete_record = LabResult(
        first_name=base_record.first_name,
        last_name=base_record.last_name,
        loinc_num=base_record.loinc_num,
        value=base_record.value,
        unit=base_record.unit,
        valid_start=base_record.valid_start,
        transaction_time=delete_dt,
        is_deleted=True
    )

    records.append(delete_record)

    return base_record, delete_record