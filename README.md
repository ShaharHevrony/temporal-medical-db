Before running for the first time - run in terminal:
  python3 -m venv venv
  source venv/bin/activate
  pip install pandas
  source venv/bin/activate
  pip install openpyxl

src/
├── main.py              # Main menu and user interface
├── models.py            # Data model (LabResult)
├── database_loader.py   # Load data from Excel
├── loinc_loader.py      # Load LOINC dictionary
├── queries_engine.py    # Query logic (retrieve, update, delete)
└── temporal_logic.py    # Date/time helper functions












Data Model
Each lab result is stored as a LabResult object with the following fields:

Patient identification: first_name, last_name
Test identification: loinc_num, long_common_name
Measurement data: value, unit
Bi-temporal timestamps:

valid_start - when the measurement was taken
transaction_time - when it was recorded in the database

Deletion flag: is_deleted

Retrieve Query:

Filter by patient + LOINC code
Filter by transaction_time <= doctor's viewpoint
If no measurement time specified → select latest of that day
Return the latest version that is not deleted

History Query:

Filter by patient + LOINC code
Filter by valid_start within the requested range
Filter by transaction_time <= doctor's viewpoint
Return all matching records sorted by time

Key Features

LOINC Integration: Displays full test name from official LOINC dictionary
Flexible time handling: Supports queries with or without specific times
Database loading: Supports loading default or custom Excel files
Data persistence: New records are added to existing data (not replaced)