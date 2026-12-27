"""BudgetBoard: a personal-finance dashboard built with Streamlit.

Run with:  streamlit run app.py
All calculations live in the budgetboard package; this file is only UI.
"""

import pandas as pd
import streamlit as st

from budgetboard.aggregation import (
    category_breakdown, filter_transactions, monthly_trend, spending_by_weekday,
    summary, to_csv_bytes, top_expenses,
)
from budgetboard.budgets import (
    DEFAULT_BUDGETS, available_months, budget_summary, budget_vs_actual,
    filter_to_month, required_monthly_saving, savings_goal_progress,
)
from budgetboard.formatting import format_compact_pkr, format_percent, format_pkr
from budgetboard.insights import category_change, detect_recurring, generate_insights
from budgetboard.parsing import TransactionDataError, load_transactions
from budgetboard.sample_data import sample_csv_text, sample_transactions


@st.cache_data(show_spinner=False)
def parse_uploaded(file_bytes):
    return load_transactions(file_bytes)


def load_data():
    """Sidebar data source: uploaded CSV or the built-in sample."""
    st.sidebar.header("Data")
    uploaded = st.sidebar.file_uploader(
        "Upload transactions CSV",
        type=["csv"],
        help="Columns: date, description, category, amount, type (income or expense).",
    )
    if uploaded is not None:
        try:
            df = parse_uploaded(uploaded.getvalue())
        except TransactionDataError as exc:
            st.error("That CSV could not be read:")
            for problem in exc.errors:
                st.write(f"- {problem}")
            st.info("Fix the rows above, or clear the upload to use the sample data.")
            return sample_transactions(), "sample data (upload had errors)"
        return df, uploaded.name
    st.sidebar.caption("No upload yet, so the built-in sample data is shown.")
    st.sidebar.download_button(
        "Download sample CSV",
        data=sample_csv_text().encode("utf-8"),
        file_name="budgetboard-sample.csv",
        mime="text/csv",
    )
    return sample_transactions(), "built-in sample data"


def show_kpis(df):
    stats = summary(df)
    columns = st.columns(4)
    columns[0].metric("Income", format_pkr(stats["income"]))
    columns[1].metric("Expenses", format_pkr(stats["expenses"]))
    columns[2].metric("Net", format_pkr(stats["net"]))
    columns[3].metric("Savings rate", format_percent(stats["savings_rate"]))
    st.caption(
        f"{stats['transaction_count']} transactions "
        f"({stats['income_count']} income, {stats['expense_count']} expenses). "
        f"Average expense {format_pkr(stats['average_expense'])}, "
        f"largest {format_pkr(stats['largest_expense'])}."
    )



def apply_filters(df):
    """Sidebar filters: date range, category, type and search text."""
    st.sidebar.header("Filters")
    if df.empty:
        return df
    min_date, max_date = df["date"].min().date(), df["date"].max().date()
    chosen = st.sidebar.date_input(
        "Date range", value=(min_date, max_date),
        min_value=min_date, max_value=max_date,
    )
    if isinstance(chosen, (list, tuple)) and len(chosen) == 2:
        start, end = chosen
    else:
        start, end = min_date, max_date
    categories = st.sidebar.multiselect(
        "Categories", sorted(df["category"].unique()),
        default=sorted(df["category"].unique()),
    )
    types = st.sidebar.multiselect(
        "Types", ["income", "expense"], default=["income", "expense"],
    )
    search = st.sidebar.text_input("Search description or category", "")
    return filter_transactions(
        df, start=start, end=end, categories=categories, types=types, search=search,
    )


def show_charts(df):
    left, right = st.columns(2)
    with left:
        st.subheader("Expenses by category")
        breakdown = category_breakdown(df)
        if breakdown.empty:
            st.info("No expenses in the current filter.")
        else:
            st.bar_chart(breakdown.set_index("category")["amount"])
            display = breakdown.copy()
            display["amount"] = display["amount"].map(format_pkr)
            display["share"] = display["share"].map(format_percent)
            st.dataframe(display, hide_index=True, width="stretch")
    with right:
        st.subheader("Monthly income vs expenses")
        trend = monthly_trend(df)
        if trend.empty:
            st.info("No monthly data in the current filter.")
        else:
            st.line_chart(trend.set_index("month")[["income", "expenses", "net"]])
            display = trend.copy()
            for column in ("income", "expenses", "net"):
                display[column] = display[column].map(format_pkr)
            st.dataframe(display, hide_index=True, width="stretch")
    st.subheader("Spending by weekday")
    weekday = spending_by_weekday(df)
    st.bar_chart(weekday.set_index("weekday")["amount"])



def show_budgets(df):
    st.subheader("Budget vs actual")
    months = available_months(df)
    month = st.selectbox(
        "Budget month", months, index=len(months) - 1,
        help="Budgets are monthly, so this section compares against one "
             "month at a time. It starts on the latest month in your filter.",
    )
    st.caption(
        f"Comparing {month} spending against monthly budgets. "
        "Edit any budget below and the table updates."
    )
    month_df = filter_to_month(df, month)
    expense_categories = sorted(
        month_df.loc[month_df["type"] == "expense", "category"].unique()
    )
    categories = sorted(set(DEFAULT_BUDGETS) | set(expense_categories))
    budgets = {}
    with st.expander("Edit monthly budgets (Rs)"):
        editor_columns = st.columns(3)
        for index, category in enumerate(categories):
            with editor_columns[index % 3]:
                budgets[category] = st.number_input(
                    category, min_value=0, step=1000,
                    value=int(DEFAULT_BUDGETS.get(category, 10000)),
                    key=f"budget-{category}",
                )
    comparison = budget_vs_actual(month_df, budgets)
    totals = budget_summary(comparison)
    columns = st.columns(3)
    columns[0].metric("Total budget", format_pkr(totals["total_budget"]))
    columns[1].metric("Total spent", format_pkr(totals["total_actual"]))
    columns[2].metric("Categories over budget", totals["over_budget_count"])
    if not comparison.empty:
        chart = comparison.set_index("category")[["budget", "actual"]]
        st.bar_chart(chart)
        display = comparison.copy()
        for column in ("budget", "actual", "remaining"):
            display[column] = display[column].map(format_pkr)
        display["percent_used"] = display["percent_used"].map(format_percent)
        st.dataframe(display, hide_index=True, width="stretch")


def show_savings_goal(df):
    st.subheader("Savings goal")
    stats = summary(df)
    columns = st.columns(3)
    with columns[0]:
        goal = st.number_input("Goal amount (Rs)", min_value=1000, step=10000, value=500000)
    with columns[1]:
        saved = st.number_input(
            "Already saved (Rs)", min_value=0, step=5000,
            value=int(max(stats["net"], 0)),
        )
    with columns[2]:
        months = st.number_input("Months to reach it", min_value=1, max_value=120, value=12)
    progress = savings_goal_progress(saved, goal)
    st.progress(progress["progress_fraction"])
    st.write(
        f"{format_pkr(progress['current'])} of {format_compact_pkr(progress['goal'])} "
        f"({format_percent(progress['percent'])}). "
        f"Remaining: {format_pkr(progress['remaining'])}. "
        f"Save {format_pkr(required_monthly_saving(saved, goal, months))} per month "
        f"for {int(months)} months to reach it."
    )
    if progress["reached"]:
        st.success("Goal reached. Time to set the next one.")



def show_insights(df):
    st.subheader("Insights")
    for line in generate_insights(df):
        st.write(f"- {line}")
    recurring = detect_recurring(df)
    st.subheader("Recurring items")
    if recurring.empty:
        st.info("No description repeats three or more times in this filter.")
    else:
        display = recurring.copy()
        display["typical_amount"] = display["typical_amount"].map(format_pkr)
        display["estimated_monthly"] = display["estimated_monthly"].map(format_pkr)
        display["average_gap_days"] = display["average_gap_days"].round(1)
        display["last_date"] = pd.to_datetime(display["last_date"]).dt.strftime("%Y-%m-%d")
        st.dataframe(display, hide_index=True, width="stretch")
    change = category_change(df)
    if not change.empty:
        st.subheader("Category change, latest month vs previous")
        display = change.copy()
        for column in ("previous", "latest", "change"):
            display[column] = display[column].map(format_pkr)
        display["change_percent"] = display["change_percent"].map(format_percent)
        st.dataframe(display, hide_index=True, width="stretch")


def show_tables(df):
    st.subheader("Top expenses")
    top = top_expenses(df, limit=10)
    if top.empty:
        st.info("No expenses in the current filter.")
    else:
        display = top.copy()
        display["date"] = display["date"].dt.strftime("%Y-%m-%d")
        display["amount"] = display["amount"].map(format_pkr)
        st.dataframe(display, hide_index=True, width="stretch")
    st.subheader("Transactions")
    display = df.copy()
    if not display.empty:
        display["date"] = display["date"].dt.strftime("%Y-%m-%d")
        display["amount"] = display["amount"].map(format_pkr)
    st.dataframe(display, hide_index=True, width="stretch")
    st.download_button(
        "Download filtered transactions as CSV",
        data=to_csv_bytes(df),
        file_name="budgetboard-filtered.csv",
        mime="text/csv",
    )


def main():
    st.set_page_config(page_title="BudgetBoard", page_icon="💰", layout="wide")
    st.title("BudgetBoard")
    st.caption("A personal-finance dashboard for income, spending, budgets and goals, in PKR.")
    df, source = load_data()
    st.caption(f"Showing: {source}")
    filtered = apply_filters(df)
    if filtered.empty:
        st.warning("No transactions match the current filters. Widen the date range or clear the search.")
        return
    show_kpis(filtered)
    show_charts(filtered)
    show_budgets(filtered)
    show_savings_goal(filtered)
    show_insights(filtered)
    show_tables(filtered)
    st.divider()
    st.caption("Amounts are in Pakistani rupees. Sample data is illustrative, not financial advice.")


if __name__ == "__main__":
    main()
