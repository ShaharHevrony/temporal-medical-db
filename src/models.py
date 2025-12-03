from dataclasses import dataclass
from datetime import datetime

@dataclass
class LabResult:
    first_name: str
    last_name: str
    loinc_num: str
    value: str
    unit: str | None
    valid_start: datetime
    transaction_time: datetime
    is_deleted: bool = False

    long_common_name: str | None = None