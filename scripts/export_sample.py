"""Regenerate data/sample_transactions.csv from the sample-data module."""

import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from budgetboard.sample_data import sample_csv_text

if __name__ == "__main__":
    target = pathlib.Path(__file__).resolve().parent.parent / "data" / "sample_transactions.csv"
    target.parent.mkdir(exist_ok=True)
    target.write_text(sample_csv_text(), encoding="utf-8")
    print(f"Wrote {target}")
