"""Recurring-payment detection and plain-language insights."""

import pandas as pd

from .aggregation import category_breakdown, monthly_trend, summary
from .formatting import format_percent, format_pkr


def detect_recurring(df, min_occurrences=3):
    """Descriptions that repeat at least min_occurrences times.

    Grouped by description, category and type, with the median amount,
    average gap in days and an estimated monthly cost.
    """
    columns = ["description", "category", "type", "occurrences",
               "typical_amount", "average_gap_days", "last_date", "estimated_monthly"]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    work = df.copy()
    work["key"] = work["description"].str.strip().str.lower()
    rows = []
    for (_, category, txn_type), group in work.groupby(["key", "category", "type"]):
        if len(group) < min_occurrences:
            continue
        dates = group["date"].sort_values()
        gaps = dates.diff().dt.days.dropna()
        average_gap = float(gaps.mean()) if len(gaps) else 30.0
        typical = float(group["amount"].median())
        rows.append({
            "description": group["description"].iloc[0],
            "category": category, "type": txn_type,
            "occurrences": int(len(group)),
            "typical_amount": typical,
            "average_gap_days": average_gap,
            "last_date": dates.max(),
            "estimated_monthly": typical * 30.0 / average_gap if average_gap > 0 else typical,
        })
    result = pd.DataFrame(rows, columns=columns)
    if not result.empty:
        result = result.sort_values(
            ["estimated_monthly", "occurrences"], ascending=False
        ).reset_index(drop=True)
    return result

def category_change(df):
    """Expense change per category: latest month versus the month before."""
    columns = ["category", "previous", "latest", "change", "change_percent"]
    if df is None or df.empty:
        return pd.DataFrame(columns=columns)
    expenses = df[df["type"] == "expense"].copy()
    if expenses.empty:
        return pd.DataFrame(columns=columns)
    expenses["month"] = expenses["date"].dt.to_period("M").astype(str)
    months = sorted(expenses["month"].unique())
    if len(months) < 2:
        return pd.DataFrame(columns=columns)
    latest, previous = months[-1], months[-2]
    latest_totals = expenses[expenses["month"] == latest].groupby("category")["amount"].sum()
    previous_totals = expenses[expenses["month"] == previous].groupby("category")["amount"].sum()
    rows = []
    for category in sorted(set(latest_totals.index) | set(previous_totals.index)):
        before = float(previous_totals.get(category, 0.0))
        now = float(latest_totals.get(category, 0.0))
        rows.append({
            "category": category, "previous": before, "latest": now,
            "change": now - before,
            "change_percent": ((now - before) / before) if before else 0.0,
        })
    return pd.DataFrame(rows, columns=columns).sort_values(
        "change", key=lambda s: s.abs(), ascending=False
    ).reset_index(drop=True)


def generate_insights(df):
    """Short, honest observations about the filtered transactions."""
    if df is None or df.empty:
        return ["No transactions in the current filter, so there is nothing to analyse yet."]
    stats = summary(df)
    insights = []
    if stats["income"] > 0:
        rate = stats["savings_rate"]
        if rate >= 0.2:
            verdict = "a healthy rate"
        elif rate >= 0:
            verdict = "positive, but below the common 20% guideline"
        else:
            verdict = "negative, spending is above income in this period"
        insights.append(
            f"You kept {format_pkr(stats['net'])} of {format_pkr(stats['income'])} income "
            f"({format_percent(rate)} savings rate), which is {verdict}."
        )
    breakdown = category_breakdown(df)
    if not breakdown.empty:
        top = breakdown.iloc[0]
        insights.append(
            f"{top['category']} is the biggest expense category at "
            f"{format_pkr(top['amount'])} ({format_percent(top['share'])} of all spending)."
        )
    trend = monthly_trend(df)
    if len(trend) >= 2:
        latest, previous = trend.iloc[-1], trend.iloc[-2]
        if previous["expenses"] > 0:
            change = (latest["expenses"] - previous["expenses"]) / previous["expenses"]
            direction = "up" if change > 0 else "down"
            insights.append(
                f"Spending in {latest['month']} was {format_pkr(latest['expenses'])}, "
                f"{direction} {format_percent(abs(change))} from {previous['month']}."
            )
    recurring = detect_recurring(df)
    if not recurring.empty:
        monthly = recurring[recurring["type"] == "expense"]["estimated_monthly"].sum()
        if monthly > 0:
            insights.append(
                f"{len(recurring)} recurring item(s) detected; recurring expenses "
                f"add up to about {format_pkr(monthly)} per month."
            )
    if stats["largest_expense"] > 0:
        insights.append(f"The single largest expense was {format_pkr(stats['largest_expense'])}.")
    return insights
