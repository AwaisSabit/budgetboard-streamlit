"""Filtering and headline numbers for a transactions DataFrame."""

import pandas as pd


def filter_transactions(df, start=None, end=None, categories=None, types=None, search=""):
    """Return the rows matching every given filter (all optional)."""
    result = df.copy()
    if result.empty:
        return result
    if start is not None:
        result = result[result["date"] >= pd.Timestamp(start)]
    if end is not None:
        result = result[result["date"] <= pd.Timestamp(end)]
    if categories:
        result = result[result["category"].isin(list(categories))]
    if types:
        result = result[result["type"].isin(list(types))]
    if search and str(search).strip():
        needle = str(search).strip().lower()
        mask = (
            result["description"].str.lower().str.contains(needle, regex=False)
            | result["category"].str.lower().str.contains(needle, regex=False)
        )
        result = result[mask]
    return result.sort_values(["date", "description"]).reset_index(drop=True)


def summary(df):
    """Headline KPIs: income, expenses, net, savings rate and counts."""
    if df is None or df.empty:
        return {
            "income": 0.0, "expenses": 0.0, "net": 0.0, "savings_rate": 0.0,
            "transaction_count": 0, "income_count": 0, "expense_count": 0,
            "largest_expense": 0.0, "average_expense": 0.0,
        }
    income_rows = df[df["type"] == "income"]
    expense_rows = df[df["type"] == "expense"]
    income = float(income_rows["amount"].sum())
    expenses = float(expense_rows["amount"].sum())
    net = income - expenses
    return {
        "income": income,
        "expenses": expenses,
        "net": net,
        "savings_rate": (net / income) if income > 0 else 0.0,
        "transaction_count": int(len(df)),
        "income_count": int(len(income_rows)),
        "expense_count": int(len(expense_rows)),
        "largest_expense": float(expense_rows["amount"].max()) if len(expense_rows) else 0.0,
        "average_expense": float(expense_rows["amount"].mean()) if len(expense_rows) else 0.0,
    }
