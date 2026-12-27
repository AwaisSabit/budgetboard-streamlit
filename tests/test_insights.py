from budgetboard.insights import category_change, detect_recurring, generate_insights
from budgetboard.parsing import load_transactions
from budgetboard.sample_data import sample_transactions

TEXT = """date,description,category,amount,type
2025-10-03,House rent,Housing,40000,expense
2025-11-03,House rent,Housing,40000,expense
2025-12-03,House rent,Housing,40000,expense
2025-10-01,Salary,Salary,100000,income
2025-11-01,Salary,Salary,100000,income
2025-12-01,Salary,Salary,100000,income
2025-12-09,Dinner,Dining,5000,expense
2025-11-09,Dinner,Dining,3000,expense
"""


def test_detect_recurring_finds_rent_and_salary():
    recurring = detect_recurring(load_transactions(TEXT))
    descriptions = set(recurring["description"])
    assert {"House rent", "Salary"} <= descriptions
    rent = recurring[recurring["description"] == "House rent"].iloc[0]
    assert rent["occurrences"] == 3
    assert rent["typical_amount"] == 40000
    assert 38000 < rent["estimated_monthly"] < 42000


def test_detect_recurring_min_occurrences():
    recurring = detect_recurring(load_transactions(TEXT), min_occurrences=4)
    assert recurring.empty


def test_detect_recurring_on_sample():
    recurring = detect_recurring(sample_transactions())
    assert "House rent" in set(recurring["description"])


def test_category_change_latest_vs_previous():
    change = category_change(load_transactions(TEXT))
    dining = change[change["category"] == "Dining"].iloc[0]
    assert dining["previous"] == 3000
    assert dining["latest"] == 5000
    assert dining["change"] == 2000


def test_generate_insights_mentions_top_category():
    insights = generate_insights(load_transactions(TEXT))
    assert any("Housing" in line for line in insights)
    assert any("savings rate" in line for line in insights)


def test_generate_insights_empty():
    import pandas as pd
    empty = pd.DataFrame(columns=["date", "description", "category", "amount", "type"])
    assert "nothing to analyse" in generate_insights(empty)[0]


def test_generate_insights_on_sample():
    insights = generate_insights(sample_transactions())
    assert len(insights) >= 3
