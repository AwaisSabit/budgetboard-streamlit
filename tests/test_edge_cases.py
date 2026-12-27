import pandas as pd
import pytest

from budgetboard.aggregation import category_breakdown, monthly_trend, summary
from budgetboard.budgets import budget_vs_actual
from budgetboard.insights import detect_recurring, generate_insights
from budgetboard.parsing import (
    TransactionDataError, empty_transactions, load_transactions,
)


def test_empty_frame_flows_through_logic():
    empty = empty_transactions()
    assert summary(empty)["net"] == 0
    assert category_breakdown(empty).empty
    assert monthly_trend(empty).empty
    assert detect_recurring(empty).empty
    assert budget_vs_actual(empty, {"Food": 1000}).iloc[0]["actual"] == 0
    assert generate_insights(empty)


def test_many_bad_rows_are_capped_in_message():
    rows = "\n".join(f"bad-{i},Thing,Food,100,expense" for i in range(15))
    with pytest.raises(TransactionDataError) as exc:
        load_transactions("date,description,category,amount,type\n" + rows + "\n")
    assert "more problem" in str(exc.value)


def test_expense_only_savings_rate_is_zero():
    df = load_transactions("date,description,category,amount,type\n2025-12-01,Rent,Housing,100,expense\n")
    assert summary(df)["savings_rate"] == 0
    assert summary(df)["net"] == -100


def test_category_case_is_normalised():
    df = load_transactions("date,description,category,amount,type\n2025-12-01,Food shop,GROCERIES,100,expense\n")
    assert df.iloc[0]["category"] == "Groceries"


def test_logic_modules_do_not_import_streamlit():
    import subprocess
    import sys
    code = (
        "import sys; import budgetboard.parsing, budgetboard.aggregation, "
        "budgetboard.budgets, budgetboard.insights, budgetboard.sample_data; "
        "assert 'streamlit' not in sys.modules"
    )
    result = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
