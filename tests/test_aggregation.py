import pandas as pd
import pytest

from budgetboard.aggregation import (
    category_breakdown, filter_transactions, monthly_trend, spending_by_weekday,
    summary, to_csv_bytes, top_expenses,
)
from budgetboard.parsing import load_transactions
from budgetboard.sample_data import sample_transactions

TEXT = """date,description,category,amount,type
2025-11-01,Salary,Salary,100000,income
2025-11-03,Rent,Housing,40000,expense
2025-11-08,Groceries,Groceries,10000,expense
2025-12-01,Salary,Salary,100000,income
2025-12-03,Rent,Housing,40000,expense
2025-12-09,Dinner,Dining,5000,expense
"""


@pytest.fixture()
def df():
    return load_transactions(TEXT)


def test_summary_kpis(df):
    stats = summary(df)
    assert stats["income"] == 200000
    assert stats["expenses"] == 95000
    assert stats["net"] == 105000
    assert stats["savings_rate"] == pytest.approx(0.525)
    assert stats["transaction_count"] == 6
    assert stats["largest_expense"] == 40000


def test_summary_empty():
    stats = summary(pd.DataFrame(columns=["date", "description", "category", "amount", "type"]))
    assert stats["income"] == 0 and stats["savings_rate"] == 0


def test_filter_by_category_and_type(df):
    assert len(filter_transactions(df, categories=["Housing"])) == 2
    assert len(filter_transactions(df, types=["income"])) == 2


def test_filter_by_date_range(df):
    result = filter_transactions(df, start="2025-12-01", end="2025-12-31")
    assert len(result) == 3


def test_filter_by_search(df):
    assert len(filter_transactions(df, search="rent")) == 2
    assert len(filter_transactions(df, search="DINING")) == 1
    assert len(filter_transactions(df, search="nothing-matches")) == 0


def test_category_breakdown(df):
    breakdown = category_breakdown(df)
    assert breakdown.iloc[0]["category"] == "Housing"
    assert breakdown.iloc[0]["amount"] == 80000
    assert breakdown["share"].sum() == pytest.approx(1.0)


def test_category_breakdown_income(df):
    breakdown = category_breakdown(df, txn_type="income")
    assert list(breakdown["category"]) == ["Salary"]


def test_monthly_trend(df):
    trend = monthly_trend(df)
    assert list(trend["month"]) == ["2025-11", "2025-12"]
    assert list(trend["net"]) == [50000, 55000]


def test_monthly_trend_single_type_month():
    only = load_transactions("date,description,category,amount,type\n2025-12-01,Salary,Salary,100,income\n")
    trend = monthly_trend(only)
    assert trend.iloc[0]["expenses"] == 0
    assert trend.iloc[0]["net"] == 100


def test_top_expenses(df):
    top = top_expenses(df, limit=2)
    assert list(top["amount"]) == [40000, 40000]
    assert top_expenses(df, limit=0).empty


def test_spending_by_weekday_shape(df):
    result = spending_by_weekday(df)
    assert len(result) == 7
    assert result["amount"].sum() == 95000


def test_export_round_trip(df):
    exported = to_csv_bytes(df)
    assert load_transactions(exported)["amount"].sum() == df["amount"].sum()


def test_sample_summary_is_positive():
    stats = summary(sample_transactions())
    assert stats["income"] > stats["expenses"] > 0
    assert 0 < stats["savings_rate"] < 1
