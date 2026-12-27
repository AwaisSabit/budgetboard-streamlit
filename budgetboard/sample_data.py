"""Built-in sample data: six months for a salaried person in Lahore.

Fully generic descriptions, no brand names. Deterministic, so tests and
screenshots stay stable.
"""

import pandas as pd

from .parsing import CANONICAL_COLUMNS

_MONTHS = [(2025, 7), (2025, 8), (2025, 9), (2025, 10), (2025, 11), (2025, 12)]


def _rows():
    rows = []
    for i, (year, month) in enumerate(_MONTHS):
        def add(day, description, category, amount, txn_type):
            rows.append({
                "date": pd.Timestamp(year, month, day),
                "description": description, "category": category,
                "amount": float(amount), "type": txn_type,
            })
        add(1, "Monthly salary", "Salary", 185000 + i * 1000, "income")
        if i % 2 == 0:
            add(14, "Freelance project payment", "Freelance", 42000 + i * 3500, "income")
        if i in (2, 5):
            add(20, "Online course sales", "Freelance", 18500 + i * 900, "income")
        add(3, "House rent", "Housing", 55000, "expense")
        add(5, "Electricity bill", "Utilities", 9800 + i * 650, "expense")
        add(6, "Internet bill", "Utilities", 3500, "expense")
        add(7, "Mobile phone bill", "Utilities", 1800 + (i % 3) * 150, "expense")
        add(8, "Groceries at local store", "Groceries", 16800 + i * 420, "expense")
        add(18, "Groceries at local store", "Groceries", 12400 + (i % 3) * 700, "expense")
        add(10, "Fuel for car", "Transport", 9000 + i * 300, "expense")
        add(22, "Fuel for car", "Transport", 7500 + (i % 2) * 900, "expense")
        add(12, "Family dinner out", "Dining", 6400 + i * 250, "expense")
        add(25, "Tea and snacks with friends", "Dining", 1600 + (i % 4) * 200, "expense")
        add(15, "Gym membership", "Health", 5000, "expense")
        add(16, "Pharmacy items", "Health", 2300 + (i % 3) * 450, "expense")
        add(9, "Books and learning material", "Education", 3200 + (i % 2) * 800, "expense")
        add(26, "Movie tickets", "Entertainment", 2400, "expense")
        add(27, "Household supplies", "Household", 4100 + i * 180, "expense")
        add(28, "Charity donation", "Giving", 5000, "expense")
        if i in (1, 4):
            add(11, "Car service", "Transport", 14500, "expense")
        if i == 3:
            add(19, "Winter clothes", "Shopping", 15800, "expense")
        if i == 5:
            add(21, "Gift for family", "Shopping", 9500, "expense")
    return rows


def sample_transactions():
    """Return the sample transactions as a clean DataFrame."""
    df = pd.DataFrame.from_records(_rows(), columns=CANONICAL_COLUMNS)
    return df.sort_values(["date", "description"]).reset_index(drop=True)


def sample_csv_text():
    """The sample data as CSV text in the documented upload format."""
    df = sample_transactions().copy()
    df["date"] = df["date"].dt.strftime("%Y-%m-%d")
    df["amount"] = df["amount"].astype(int)
    return df.to_csv(index=False)
