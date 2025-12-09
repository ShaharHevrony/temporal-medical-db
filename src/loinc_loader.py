# src/loinc_loader.py
import pandas as pd
from pathlib import Path

# Global dictionaries (loaded once)
_loinc_to_name: dict[str, str] = {}
_name_to_loinc: dict[str, str] = {}


def load_loinc_dictionary(path: str | None = None) -> dict[str, str]:
    """
    Loads the official LOINC dictionary and returns a mapping:
    loinc_num (as string) -> LONG_COMMON_NAME

    Also populates the reverse mapping for name-to-code lookups.
    """
    global _loinc_to_name, _name_to_loinc

    if path is None:
        # Default path relative to project base
        base_dir = Path(__file__).resolve().parent.parent
        path = base_dir / "data" / "LoincTableCore.csv"

    # Load only the two relevant columns to reduce memory usage
    df = pd.read_csv(
        path,
        usecols=["LOINC_NUM", "LONG_COMMON_NAME"],
        dtype={"LOINC_NUM": "string"}
    )

    # Primary mapping: LOINC_NUM -> LONG_COMMON_NAME
    _loinc_to_name = dict(zip(df["LOINC_NUM"], df["LONG_COMMON_NAME"]))

    # Reverse mapping: LONG_COMMON_NAME -> LOINC_NUM
    _name_to_loinc = dict(zip(df["LONG_COMMON_NAME"], df["LOINC_NUM"]))

    return _loinc_to_name


def get_loinc_by_name(name: str) -> str | None:
    """
    Returns the LOINC_NUM for a given LONG_COMMON_NAME.
    Returns None if not found.
    """
    return _name_to_loinc.get(name)


def resolve_loinc_input(user_input: str) -> str | None:
    """
    Smart resolver: determines if input is a LOINC code or a test name.

    - If input looks like a code (contains digits and hyphen) -> return as-is
    - If input is text -> look up in reverse mapping and return the code

    Returns the LOINC_NUM or None if not found.
    """
    user_input = user_input.strip()

    if not user_input:
        return None

    # Check if it looks like a LOINC code (e.g., "11218-5", "14743-9")
    # LOINC codes typically have format: digits + hyphen + digit(s)
    if any(char.isdigit() for char in user_input) and '-' in user_input:
        # It's a code - return as-is
        return user_input

    # It's a test name - look up in reverse mapping
    loinc_num = _name_to_loinc.get(user_input)

    return loinc_num