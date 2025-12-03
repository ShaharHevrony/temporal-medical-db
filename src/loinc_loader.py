# src/loinc_loader.py
import pandas as pd
from pathlib import Path

def load_loinc_dictionary(path: str | None = None) -> dict[str, str]:
    """
    Loads the official LOINC dictionary and returns a mapping:
    loinc_num (as string) -> LONG_COMMON_NAME
    """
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

    loinc_map = dict(zip(df["LOINC_NUM"], df["LONG_COMMON_NAME"]))
    return loinc_map