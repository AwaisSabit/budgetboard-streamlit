import pytest

from budgetboard.budgets import (
    budget_status, budget_summary, budget_vs_actual, validate_budgets,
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
