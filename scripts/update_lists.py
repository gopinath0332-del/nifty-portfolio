"""
scripts/update_lists.py
=======================
Refresh the stock lists of the live momentum strategy (MidSmallcap 400 and Microcap 250) from NSE. Run it before each monthly list:
NSE changes them mostly at the end of March and September, with single replacements in between.

  venv/bin/python scripts/update_lists.py

Shows what changed. A file that does not look right is not saved, and the old list stays in use.
"""

from __future__ import annotations

import io
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.config import BASE_DIR

SITE = "https://www.niftyindices.com/IndexConstituent/"
LISTS = {"data/niftymidsmallcap400.csv": ("ind_niftymidsmallcap400list.csv", 400), "data/niftymicrocap250.csv": ("ind_niftymicrocap250_list.csv", 250)}
COLUMNS = ["Company Name", "Industry", "Symbol", "Series", "ISIN Code"]


def problem(new: pd.DataFrame, size: int) -> str:
    """Why this is not a usable list, or an empty string."""
    if list(new.columns) != COLUMNS:
        return f"unexpected columns {list(new.columns)[:5]}"
    if new["Symbol"].isna().any() or new["Symbol"].duplicated().any():
        return "missing or repeated symbols"
    return "" if abs(len(new) - size) <= 5 else f"{len(new)} stocks instead of about {size}"


def main() -> None:
    failed = False
    for path, (name, size) in LISTS.items():
        # curl, not Python: this site's certificate chain fails Python's check
        got = subprocess.run(["curl", "-sfL", "--retry", "3", "-m", "40", "--compressed", "-A", "Mozilla/5.0", SITE + name], capture_output=True)
        try:
            new = pd.read_csv(io.BytesIO(got.stdout))
            wrong = f"curl error {got.returncode}" if got.returncode else problem(new, size)
        except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as e:
            wrong = f"not a CSV file ({e})"
        if wrong:
            failed = True
            print(f"{path}: NOT updated, {wrong}")
            continue
        file = BASE_DIR / path
        old = set(pd.read_csv(file)["Symbol"]) if file.exists() else set()
        added, removed = sorted(set(new["Symbol"]) - old), sorted(old - set(new["Symbol"]))
        part = file.with_suffix(".part")
        part.write_bytes(got.stdout)
        part.replace(file)
        print(f"{path}: {len(new)} stocks. Added: {', '.join(added) or 'none'}. Removed: {', '.join(removed) or 'none'}")
    sys.exit(failed)


if __name__ == "__main__":
    main()
