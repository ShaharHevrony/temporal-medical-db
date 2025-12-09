from typing import List, Optional

from database_loader import load_database
from models import LabResult
from queries_engine import retrieve_value, retrieve_history, update_value, delete_value
from loinc_loader import resolve_loinc_input


def prompt_optional(prompt: str) -> Optional[str]:
    s = input(prompt).strip()
    return s or None


def startup_load_database() -> List[LabResult]:
    """
    Startup menu for selecting database file.
    Returns the list of loaded records.
    """
    print("=" * 50)
    print("=== Temporal Medical DB - Database Selection ===")
    print("=" * 50)
    print("\nSelect database loading option:")
    print(" 1) Load default file (project_db_2025.xlsx)")
    print(" 2) Load another file (enter path)")

    while True:
        choice = input("\nChoice (1/2): ").strip()

        if choice == "1":
            try:
                db = load_database()
                print(f"\n[OK] Loaded {len(db)} records from default file.\n")
                return db
            except FileNotFoundError as e:
                print(f"\n[ERROR] {e}")
                print("Try again or choose option 2 to enter a custom path.\n")

        elif choice == "2":
            path = input("Enter full path to Excel file: ").strip()
            try:
                db = load_database(path)
                print(f"\n[OK] Loaded {len(db)} records from: {path}\n")
                return db
            except FileNotFoundError as e:
                print(f"\n[ERROR] {e}")
                print("Try again.\n")
            except Exception as e:
                print(f"\n[ERROR] Failed to load file: {e}")
                print("Make sure the file is a valid Excel with the correct columns.\n")
        else:
            print("Invalid choice. Enter 1 or 2.")


def run_retrieve_query(db: List[LabResult]):
    if db is None:
        print("No database loaded yet.")
        return

    print("\n=== Retrieve query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()

    # Smart LOINC input - accepts code or test name
    loinc_input = input("LOINC-NUM or Test name: ").strip()
    loinc_num = resolve_loinc_input(loinc_input)

    if loinc_num is None:
        print(f"\nError: Could not find LOINC code for '{loinc_input}'.\n")
        return

    # Measurement date is required
    measure_date = ""
    while not measure_date:
        measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
        if not measure_date:
            print("Error: Measurement date is required.")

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
        if result.long_common_name:
            print(f"Test:    {result.long_common_name}")
        print(f"Value:   {result.value}")
        print(f"Unit:    {result.unit}")
        print(f"Valid:   {result.valid_start}")
        print(f"Txn:     {result.transaction_time}\n")


def run_history_query(db: Optional[List[LabResult]]):
    if db is None:
        print("No database loaded yet.")
        return

    print("\n=== History query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()

    # Smart LOINC input - accepts code or test name
    loinc_input = input("LOINC-NUM or Test name: ").strip()
    loinc_num = resolve_loinc_input(loinc_input)

    if loinc_num is None:
        print(f"\nError: Could not find LOINC code for '{loinc_input}'.\n")
        return

    print("\n-- Valid time (when measurement was taken) --")
    valid_date = prompt_optional("Measurement date (dd/mm/yyyy) or ENTER for all dates: ")
    valid_time = None
    if valid_date:
        valid_time = prompt_optional("Measurement time (HH:MM) or ENTER for all times that day: ")

    print("\n-- Transaction time range (when recorded in database) --")
    txn_from_date = prompt_optional("From date (dd/mm/yyyy) or ENTER for 01/01/1900: ")
    txn_from_time = None
    if txn_from_date:
        txn_from_time = prompt_optional("From time (HH:MM) or ENTER for start of day: ")

    txn_to_date = prompt_optional("To date (dd/mm/yyyy) or ENTER for 'now': ")
    txn_to_time = None
    if txn_to_date:
        txn_to_time = prompt_optional("To time (HH:MM) or ENTER for end of day: ")

    results = retrieve_history(
        db,
        first_name=first_name,
        last_name=last_name,
        loinc_num=loinc_num,
        valid_date_str=valid_date,
        valid_time_str=valid_time,
        txn_from_date_str=txn_from_date,
        txn_from_time_str=txn_from_time,
        txn_to_date_str=txn_to_date,
        txn_to_time_str=txn_to_time,
    )

    if not results:
        print("\nNo history found for the given parameters.\n")
        return

    print(f"\nFound {len(results)} records:")
    if results and results[0].long_common_name:
        print(f"Test: {results[0].long_common_name}\n")
    else:
        print()

    for r in results:
        print(
            f"{r.valid_start}  |  value={r.value} {r.unit}  |  txn={r.transaction_time}"
        )
    print()


def run_update_query(db: Optional[List[LabResult]]):
    if db is None:
        print("No database loaded yet.")
        return

    print("\n=== Update query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()

    # Smart LOINC input - accepts code or test name
    loinc_input = input("LOINC-NUM or Test name: ").strip()
    loinc_num = resolve_loinc_input(loinc_input)

    if loinc_num is None:
        print(f"\nError: Could not find LOINC code for '{loinc_input}'.\n")
        return

    # Measurement date is required
    measure_date = ""
    while not measure_date:
        measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
        if not measure_date:
            print("Error: Measurement date is required.")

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
        print("No database loaded yet.")
        return

    print("\n=== Delete query ===")
    first_name = input("First name: ").strip()
    last_name = input("Last name: ").strip()

    # Smart LOINC input - accepts code or test name
    loinc_input = input("LOINC-NUM or Test name: ").strip()
    loinc_num = resolve_loinc_input(loinc_input)

    if loinc_num is None:
        print(f"\nError: Could not find LOINC code for '{loinc_input}'.\n")
        return

    # Measurement date is required
    measure_date = ""
    while not measure_date:
        measure_date = input("Measurement date (dd/mm/yyyy): ").strip()
        if not measure_date:
            print("Error: Measurement date is required.")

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
    # Step 1: Load database at startup
    db = startup_load_database()

    # Step 2: Main menu
    print("=== Temporal Medical DB ===")

    while True:
        print("Menu:")
        print(" 1) Load another database (add to existing)")
        print(" 2) Retrieve value")
        print(" 3) Retrieve history")
        print(" 4) Update value")
        print(" 5) Delete value")
        print(" 6) Show database stats")
        print(" 7) Exit")
        choice = input("Choose option: ").strip()

        if choice == "1":
            print("\nSelect loading type:")
            print(" 1) Default file")
            print(" 2) Another file (enter path)")
            sub_choice = input("Choice: ").strip()

            try:
                if sub_choice == "1":
                    new_records = load_database()
                elif sub_choice == "2":
                    path = input("Enter path to file: ").strip()
                    new_records = load_database(path)
                else:
                    print("Invalid choice.\n")
                    continue

                db.extend(new_records)
                print(f"[OK] Added {len(new_records)} records. Total: {len(db)} records.\n")
            except Exception as e:
                print(f"[ERROR] {e}\n")

        elif choice == "2":
            run_retrieve_query(db)

        elif choice == "3":
            run_history_query(db)

        elif choice == "4":
            run_update_query(db)

        elif choice == "5":
            run_delete_query(db)

        elif choice == "6":
            print(f"\nDatabase Statistics:")
            print(f"   Total records: {len(db)}")
            patients = set((r.first_name, r.last_name) for r in db)
            print(f"   Number of patients: {len(patients)}")
            loincs = set(r.loinc_num for r in db)
            print(f"   Number of test types: {len(loincs)}\n")

        elif choice == "7":
            print("Bye!")
            break

        else:
            print("Unknown option.\n")


if __name__ == "__main__":
    main()