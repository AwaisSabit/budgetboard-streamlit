import pytest

from budgetboard.budgets import (
    available_months, budget_status, budget_summary, budget_vs_actual,
    filter_to_month, required_monthly_saving, savings_goal_progress,
    validate_budgets,
)
from budgetboard.parsing import load_transactions

TEXT = """date,description,category,amount,type
2025-12-01,Salary,Salary,100000,income
2025-12-03,Rent,Housing,40000,expense
2025-12-08,Groceries,Groceries,12000,expense
2025-12-09,Dinner,Dining,9000,expense
"""


def test_validate_budgets_cleans_values():
    assert validate_budgets({" Food ": "5000"}) == {"Food": 5000.0}


def test_validate_budgets_rejects_negative_and_text():
    with pytest.raises(ValueError):
        validate_budgets({"Food": -1})
    with pytest.raises(ValueError):
        validate_budgets({"Food": "lots"})


def test_budget_status_thresholds():
    assert budget_status(10000, 5000) == "Under budget"
    assert budget_status(10000, 8500) == "Near limit"
    assert budget_status(10000, 11000) == "Over budget"
    assert budget_status(0, 500) == "No budget"


def test_budget_vs_actual_rows():
    df = load_transactions(TEXT)
    result = budget_vs_actual(df, {"Housing": 45000, "Groceries": 10000, "Travel": 8000})
    by_category = result.set_index("category")
    assert by_category.loc["Housing", "remaining"] == 5000
    assert by_category.loc["Groceries", "status"] == "Over budget"
    assert by_category.loc["Dining", "status"] == "No budget"
    assert by_category.loc["Travel", "actual"] == 0


def test_budget_summary_totals():
    df = load_transactions(TEXT)
    totals = budget_summary(budget_vs_actual(df, {"Housing": 45000, "Groceries": 10000}))
    assert totals["total_budget"] == 55000
    assert totals["over_budget_count"] == 1

def test_savings_goal_progress():
    progress = savings_goal_progress(75000, 300000)
    assert progress["percent"] == pytest.approx(0.25)
    assert progress["remaining"] == 225000
    assert progress["reached"] is False


def test_savings_goal_reached_caps_bar():
    progress = savings_goal_progress(400000, 300000)
    assert progress["reached"] is True
    assert progress["progress_fraction"] == 1.0
    assert progress["remaining"] == 0


def test_savings_goal_invalid_values():
    with pytest.raises(ValueError):
        savings_goal_progress(100, 0)
    with pytest.raises(ValueError):
        savings_goal_progress(-5, 100)


def test_required_monthly_saving():
    assert required_monthly_saving(60000, 300000, 12) == 20000
    assert required_monthly_saving(300000, 300000, 12) == 0
    with pytest.raises(ValueError):
        required_monthly_saving(0, 100, 0)


MULTI_MONTH = """date,description,category,amount,type
2025-11-03,Rent,Housing,40000,expense
2025-11-08,Groceries,Groceries,10000,expense
2025-12-01,Salary,Salary,100000,income
2025-12-03,Rent,Housing,42000,expense
2025-12-08,Groceries,Groceries,12000,expense
"""


def test_available_months_oldest_first():
    df = load_transactions(MULTI_MONTH)
    assert available_months(df) == ["2025-11", "2025-12"]
    assert available_months(df.iloc[0:0]) == []


def test_filter_to_month_keeps_one_month():
    df = load_transactions(MULTI_MONTH)
    december = filter_to_month(df, "2025-12")
    assert len(december) == 3
    assert december["date"].dt.strftime("%Y-%m").unique().tolist() == ["2025-12"]


def test_budget_comparison_defaults_to_latest_month_not_all_months():
    # Regression: monthly budgets must not be compared against several
    # months of spending added together.
    df = load_transactions(MULTI_MONTH)
    latest = available_months(df)[-1]
    result = budget_vs_actual(
        filter_to_month(df, latest), {"Housing": 45000, "Groceries": 10000}
    )
    by_category = result.set_index("category")
    assert by_category.loc["Housing", "actual"] == 42000
    assert by_category.loc["Groceries", "actual"] == 12000
