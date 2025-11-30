from typing import List, Optional

from database_loader import load_database
from models import LabResult
from queries_engine import retrieve_value, retrieve_history, update_value, delete_value


def prompt_optional(prompt: str) -> Optional[str]:
    s = input(prompt).strip()
    return s or None


def run_retrieve_query(db: List[LabResult]):
    if db is None:
        print("לא נטען בסיס נתונים עדיין. הריצי קודם LOAD.")
        return

    print("\n=== Retrieve query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    loinc_num = input("LOINC-NUM: ").strip()
    measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
    measure_time = prompt_optional("Measurement time (HH:MM) or ENTER for 'last in that day': ")
    view_date = prompt_optional("Doctor view date (dd/mm/yyyy) or ENTER for 'now': ")
    view_time = None
    if view_date is not None:
        view_time = prompt_optional("Doctor view time (HH:MM) or ENTER for 'now': ")

    result = retrieve_value(
        db,
        first_name=first_name,
        last_name=last_name,
        loinc_num=loinc_num,
        measure_date_str=measure_date,
        measure_time_str=measure_time,
        view_date_str=view_date,
        view_time_str=view_time,
    )

    if result is None:
        print("\nNo measurement found for the given parameters.\n")
    else:
        print("\nResult:")
        print(f"Patient: {result.first_name} {result.last_name}")
        print(f"LOINC:   {result.loinc_num}")
        print(f"Value:   {result.value}")
        print(f"Unit:    {result.unit}")
        print(f"Valid:   {result.valid_start}")
        print(f"Txn:     {result.transaction_time}\n")


def run_history_query(db: Optional[List[LabResult]]):
    if db is None:
        print("לא נטען בסיס נתונים עדיין. הריצי קודם LOAD.")
        return

    print("\n=== History query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    loinc_num = input("LOINC-NUM: ").strip()

    print("\n-- Valid time range --")
    from_date = prompt_optional("From date (dd/mm/yyyy) or ENTER for 01/01/1900: ")
    from_time = None
    if from_date:
        from_time = prompt_optional("From time (HH:MM) or ENTER for start of day: ")

    to_date = prompt_optional("To date (dd/mm/yyyy) or ENTER for 'now': ")
    to_time = None
    if to_date:
        to_time = prompt_optional("To time (HH:MM) or ENTER for end of day: ")

    print("\n-- Doctor viewpoint (transaction time) --")
    view_date = prompt_optional("View date (dd/mm/yyyy) or ENTER for 'now': ")
    view_time = None
    if view_date:
        view_time = prompt_optional("View time (HH:MM) or ENTER for 'now': ")

    results = retrieve_history(
        db,
        first_name=first_name,
        last_name=last_name,
        loinc_num=loinc_num,
        from_date_str=from_date,
        from_time_str=from_time,
        to_date_str=to_date,
        to_time_str=to_time,
        view_date_str=view_date,
        view_time_str=view_time,
    )

    if not results:
        print("\nNo history found for the given parameters.\n")
        return

    print(f"\nFound {len(results)} records:\n")
    for r in results:
        print(
            f"{r.valid_start}  |  value={r.value} {r.unit}  |  txn={r.transaction_time}"
        )
    print()


def run_update_query(db: Optional[List[LabResult]]):
    if db is None:
        print("לא נטען בסיס נתונים עדיין. הריצי קודם LOAD.")
        return

    print("\n=== Update query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    loinc_num = input("LOINC-NUM: ").strip()

    measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
    measure_time = prompt_optional("Measurement time (HH:MM) or ENTER for 'last in that day': ")

    new_value = input("New value: ").strip()

    print("\n-- Update transaction time --")
    update_date = prompt_optional("Update date (dd/mm/yyyy) or ENTER for 'now': ")
    update_time = None
    if update_date:
        update_time = prompt_optional("Update time (HH:MM) or ENTER for 00:00: ")

    result = update_value(
        db,
        first_name=first_name,
        last_name=last_name,
        loinc_num=loinc_num,
        measure_date_str=measure_date,
        measure_time_str=measure_time,
        new_value=new_value,
        update_date_str=update_date,
        update_time_str=update_time,
    )

    if result is None:
        print("\nNo matching measurement found to update.\n")
        return

    old_rec, new_rec = result

    print("\nUpdate performed.")
    print("Previous record (as seen before update):")
    print(
        f"{old_rec.valid_start}  |  value={old_rec.value} {old_rec.unit}  |  txn={old_rec.transaction_time}"
    )
    print("\nNew record (visible after update):")
    print(
        f"{new_rec.valid_start}  |  value={new_rec.value} {new_rec.unit}  |  txn={new_rec.transaction_time}"
    )
    print()


def run_delete_query(db: Optional[List[LabResult]]):
    if db is None:
        print("לא נטען בסיס נתונים עדיין. הריצי קודם LOAD.")
        return

    print("\n=== Delete query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()
    loinc_num = input("LOINC-NUM: ").strip()

    measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
    measure_time = prompt_optional("Measurement time (HH:MM) or ENTER for 'last in that day': ")

    print("\n-- Delete transaction time --")
    delete_date = prompt_optional("Delete date (dd/mm/yyyy) or ENTER for 'now': ")
    delete_time = None
    if delete_date:
        delete_time = prompt_optional("Delete time (HH:MM) or ENTER for 00:00: ")

    result = delete_value(
        db,
        first_name=first_name,
        last_name=last_name,
        loinc_num=loinc_num,
        measure_date_str=measure_date,
        measure_time_str=measure_time,
        delete_date_str=delete_date,
        delete_time_str=delete_time,
    )

    if result is None:
        print("\nNo matching measurement found to delete.\n")
        return

    old_rec, del_rec = result

    print("\nDelete performed.")
    print("Previous record (before delete):")
    print(
        f"{old_rec.valid_start}  |  value={old_rec.value} {old_rec.unit}  |  txn={old_rec.transaction_time}"
    )
    print("\nDelete tombstone record (visible after delete):")
    print(
        f"{del_rec.valid_start}  |  value={del_rec.value} {del_rec.unit}  |  txn={del_rec.transaction_time}  |  [DELETED]"
    )
    print()


def main():
    print("=== Temporal Medical DB ===")
    db: Optional[List[LabResult]] = None

    while True:
        print("Menu:")
        print(" 1) Load Excel database")
        print(" 2) Retrieve value")
        print(" 3) Retrieve history")
        print(" 4) Update value")
        print(" 5) Delete value")
        print(" 6) Exit")
        choice = input("Choose option: ").strip()

        if choice == "1":
            # path = input("Enter path to Excel file (e.g., data/project_db_2025.xlsx): ").strip()
            db = load_database()
            print(f"Loaded {len(db)} records.\n")

        elif choice == "2":
            run_retrieve_query(db)

        elif choice == "3":
            run_history_query(db)

        elif choice == "4":
            run_update_query(db)

        elif choice == "5":
            run_delete_query(db)

        elif choice == "6":
            print("Bye!")
            break

        else:
            print("Unknown option.\n")


if __name__ == "__main__":
    main()
