# src/database_loader.py

import pandas as pd
from pathlib import Path
from models import LabResult
from loinc_loader import load_loinc_dictionary


def load_database(excel_path: str | None = None) -> list[LabResult]:
    """
    טוען בסיס נתונים מקובץ Excel.
    אם לא ניתן נתיב - טוען את קובץ ברירת המחדל.
    """
    base_dir = Path(__file__).resolve().parent.parent

    if excel_path is None:
        # ברירת מחדל
        excel_path = base_dir / "data" / "project_db_2025.xlsx"
    else:
        excel_path = Path(excel_path)

    # בדיקה שהקובץ קיים
    if not excel_path.exists():
        raise FileNotFoundError(f"הקובץ לא נמצא: {excel_path}")

    # טוענים את מילון ה-LOINC פעם אחת
    loinc_dict = load_loinc_dictionary()

    df = pd.read_excel(excel_path)

    results: list[LabResult] = []

    for _, row in df.iterrows():
        loinc_num = str(row["LOINC-NUM"])

        lab = LabResult(
            first_name=row["First name"],
            last_name=row["Last name"],
            loinc_num=loinc_num,
            value=row["Value"],
            unit=row.get("Unit"),
            valid_start=row["Valid start time"],
            transaction_time=row["Transaction time"],
            is_deleted=False,
            long_common_name=loinc_dict.get(loinc_num)
        )
        results.append(lab)

    return results