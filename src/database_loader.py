import pandas as pd
from models import LabResult

def load_database():
    path = "data/project_db_2025.xlsx";
    df = pd.read_excel(path)
    results = []

    for _, row in df.iterrows():
        results.append(
            LabResult(
                first_name=row['First name'],
                last_name=row['Last name'],
                loinc_num=str(row['LOINC-NUM']),
                value=str(row['Value']),
                unit=str(row['Unit']),
                valid_start=pd.to_datetime(row['Valid start time']),
                transaction_time=pd.to_datetime(row['Transaction time']),
                is_deleted=False
            )
        )

    return results
