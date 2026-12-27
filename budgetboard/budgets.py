"""Monthly category budgets and budget-vs-actual comparison."""

import pandas as pd

DEFAULT_BUDGETS = {
    "Housing": 60000, "Groceries": 35000, "Utilities": 20000,
    "Transport": 22000, "Dining": 15000, "Health": 10000,
    "Education": 8000, "Entertainment": 6000, "Household": 8000,
    "Shopping": 12000, "Giving": 6000,
}

NEAR_LIMIT_RATIO = 0.8


def validate_budgets(budgets):
    """Clean a {category: amount} mapping; raise ValueError on bad values."""
    cleaned = {}
    for category, amount in dict(budgets or {}).items():
        name = str(category).strip()
        if not name:
            continue
        try:
            value = float(amount)
        except (TypeError, ValueError):
            raise ValueError(f"Budget for '{name}' is not a number: {amount!r}")
        if value < 0:
            raise ValueError(f"Budget for '{name}' cannot be negative.")
        cleaned[name] = value
    return cleaned


def budget_status(budget, actual):
    if budget <= 0:
        return "No budget" if actual > 0 else "Under budget"
    ratio = actual / budget
    if ratio > 1:
        return "Over budget"
    if ratio >= NEAR_LIMIT_RATIO:
        return "Near limit"
    return "Under budget"


def budget_vs_actual(df, budgets):
    """Compare expense totals per category against monthly budgets.

    Note: actuals are the totals in the (already filtered) data, so filter
    to one month for a true monthly comparison.
    """
    budgets = validate_budgets(budgets)
    columns = ["category", "budget", "actual", "remaining", "percent_used", "status"]
    actuals = {}
    if df is not None and not df.empty:
        expenses = df[df["type"] == "expense"]
        actuals = expenses.groupby("category")["amount"].sum().to_dict()
    categories = sorted(set(budgets) | set(actuals))
    rows = []
    for category in categories:
        budget = float(budgets.get(category, 0.0))
        actual = float(actuals.get(category, 0.0))
        rows.append({
            "category": category, "budget": budget, "actual": actual,
            "remaining": budget - actual,
            "percent_used": (actual / budget) if budget > 0 else 0.0,
            "status": budget_status(budget, actual),
        })
    result = pd.DataFrame(rows, columns=columns)
    if not result.empty:
        result = result.sort_values(
            ["percent_used", "actual"], ascending=False
        ).reset_index(drop=True)
    return result


def budget_summary(comparison):
    """Totals for a budget_vs_actual frame."""
    if comparison is None or comparison.empty:
        return {"total_budget": 0.0, "total_actual": 0.0, "total_remaining": 0.0,
                "over_budget_count": 0}
    return {
        "total_budget": float(comparison["budget"].sum()),
        "total_actual": float(comparison["actual"].sum()),
        "total_remaining": float(comparison["remaining"].sum()),
        "over_budget_count": int((comparison["status"] == "Over budget").sum()),
    }

def available_months(df):
    """Sorted 'YYYY-MM' month labels present in the data, oldest first."""
    if df is None or df.empty:
        return []
    return sorted(df["date"].dt.strftime("%Y-%m").unique())


def filter_to_month(df, month):
    """Rows whose date falls in the given 'YYYY-MM' month.

    Budgets are monthly figures, so the budget comparison runs on one
    month at a time instead of every month in the current filter.
    """
    if df is None or df.empty:
        return df
    return df[df["date"].dt.strftime("%Y-%m") == month]


def savings_goal_progress(current_saved, goal_amount):
    """Progress towards a savings goal, with a capped bar fraction."""
    current = float(current_saved)
    goal = float(goal_amount)
    if goal <= 0:
        raise ValueError("Savings goal must be greater than zero.")
    if current < 0:
        raise ValueError("Amount saved cannot be negative.")
    fraction = current / goal
    return {
        "current": current, "goal": goal,
        "remaining": max(goal - current, 0.0),
        "percent": fraction,
        "progress_fraction": min(max(fraction, 0.0), 1.0),
        "reached": current >= goal,
    }


def required_monthly_saving(current_saved, goal_amount, months):
    """How much to save each month to reach the goal in the given time."""
    if int(months) <= 0:
        raise ValueError("Months must be at least 1.")
    remaining = max(float(goal_amount) - float(current_saved), 0.0)
    return remaining / int(months)
