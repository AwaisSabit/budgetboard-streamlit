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
