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

def category_breakdown(df, txn_type="expense"):
    """Total, share and count per category for one transaction type."""
    columns = ["category", "amount", "share", "count"]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    rows = df[df["type"] == txn_type]
    if rows.empty:
        return pd.DataFrame(columns=columns)
    grouped = (
        rows.groupby("category")["amount"]
        .agg(amount="sum", count="count")
        .reset_index()
        .sort_values("amount", ascending=False)
        .reset_index(drop=True)
    )
    total = grouped["amount"].sum()
    grouped["share"] = grouped["amount"] / total if total else 0.0
    return grouped[columns]


def monthly_trend(df):
    """One row per month with income, expenses and net (zero-filled)."""
    columns = ["month", "income", "expenses", "net"]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    work = df.assign(month=df["date"].dt.to_period("M").astype(str))
    pivot = work.pivot_table(
        index="month", columns="type", values="amount",
        aggfunc="sum", fill_value=0.0,
    ).reset_index()
    for column in ("income", "expense"):
        if column not in pivot.columns:
            pivot[column] = 0.0
    pivot = pivot.rename(columns={"expense": "expenses"})
    pivot["net"] = pivot["income"] - pivot["expenses"]
    return pivot[columns].sort_values("month").reset_index(drop=True)


def top_expenses(df, limit=10):
    """The largest expense rows, biggest first."""
    if df is None or df.empty or limit <= 0:
        return df.iloc[0:0].copy() if df is not None else pd.DataFrame()
    expenses = df[df["type"] == "expense"]
    return expenses.nlargest(limit, "amount").reset_index(drop=True)


def spending_by_weekday(df):
    """Average expense total per weekday, Monday first."""
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    result = pd.DataFrame({"weekday": days, "amount": [0.0] * 7})
    if df is None or df.empty:
        return result
    expenses = df[df["type"] == "expense"].copy()
    if expenses.empty:
        return result
    expenses["weekday"] = expenses["date"].dt.day_name()
    totals = expenses.groupby("weekday")["amount"].sum()
    result["amount"] = result["weekday"].map(totals).fillna(0.0)
    return result


def to_csv_bytes(df):
    """Export transactions as CSV bytes in the documented format."""
    if df is None or df.empty:
        return b"date,description,category,amount,type\n"
    export = df.sort_values(["date", "description"]).copy()
    export["date"] = export["date"].dt.strftime("%Y-%m-%d")
    export["amount"] = export["amount"].round(2)
    return export[["date", "description", "category", "amount", "type"]].to_csv(index=False).encode("utf-8")
