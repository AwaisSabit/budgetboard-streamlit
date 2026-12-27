import pytest

from budgetboard.parsing import (
    TransactionDataError, clean_amount, load_transactions, normalize_type,
    validate_transactions,
)

BASIC = """date,description,category,amount,type
2025-12-01,Monthly salary,Salary,185000,income
2025-12-03,House rent,Housing,55000,expense
2025-12-08,Groceries,Groceries,16800,expense
"""


def test_load_basic_csv():
    df = load_transactions(BASIC)
    assert len(df) == 3
    assert list(df.columns) == ["date", "description", "category", "amount", "type"]
    assert df.iloc[0]["type"] == "income"
    assert df["amount"].sum() == 256800


def test_load_sorts_by_date():
    text = "date,description,category,amount,type\n2025-12-08,B,Food,100,expense\n2025-12-01,A,Food,200,expense\n"
    df = load_transactions(text)
    assert list(df["description"]) == ["A", "B"]


def test_load_accepts_bytes():
    assert len(load_transactions(BASIC.encode())) == 3


def test_missing_amount_column_is_clear_error():
    with pytest.raises(TransactionDataError) as exc:
        load_transactions("date,description\n2025-12-01,Thing\n")
    assert "amount" in str(exc.value)


def test_header_only_is_error():
    with pytest.raises(TransactionDataError):
        load_transactions("date,description,category,amount,type\n")


def test_bad_date_reports_row():
    text = "date,description,category,amount,type\nnot-a-date,Thing,Food,100,expense\n"
    with pytest.raises(TransactionDataError) as exc:
        load_transactions(text)
    assert "Row 2" in str(exc.value)


def test_bad_amount_reports_row():
    text = "date,description,category,amount,type\n2025-12-01,Thing,Food,abc,expense\n"
    with pytest.raises(TransactionDataError) as exc:
        load_transactions(text)
    assert "not a number" in str(exc.value)


def test_zero_amount_rejected():
    text = "date,description,category,amount,type\n2025-12-01,Thing,Food,0,expense\n"
    with pytest.raises(TransactionDataError):
        load_transactions(text)


def test_unknown_type_rejected():
    text = "date,description,category,amount,type\n2025-12-01,Thing,Food,100,sideways\n"
    with pytest.raises(TransactionDataError):
        load_transactions(text)


def test_clean_amount_variants():
    assert clean_amount("Rs 1,500") == 1500
    assert clean_amount("PKR 2,000.50") == 2000.50
    assert clean_amount("(3,000)") == -3000
    assert clean_amount("-750") == -750
    assert clean_amount("nonsense") is None
    assert clean_amount("") is None


def test_normalize_type_aliases():
    assert normalize_type("Credit") == "income"
    assert normalize_type("debit") == "expense"
    assert normalize_type("", -100) == "expense"
    assert normalize_type("", 100) == "income"
    assert normalize_type("sideways", 100) is None


def test_flexible_column_names_and_defaults():
    text = "Transaction Date,Details,Value,Kind\n2025-12-01,Salary payment,\"Rs 185,000\",credit\n2025-12-03,Rent,\"(55,000)\",debit\n"
    df = load_transactions(text)
    assert list(df["type"]) == ["income", "expense"]
    assert list(df["amount"]) == [185000, 55000]
    assert set(df["category"]) == {"Uncategorized"}


def test_type_inferred_from_sign_when_column_missing():
    text = "date,description,amount\n2025-12-01,Salary,185000\n2025-12-03,Rent,-55000\n"
    df = load_transactions(text)
    assert list(df["type"]) == ["income", "expense"]
    assert list(df["amount"]) == [185000, 55000]


def test_validate_transactions_clean_and_dirty():
    assert validate_transactions(load_transactions(BASIC)) == []
    df = load_transactions(BASIC)
    df.loc[0, "amount"] = -5
    assert validate_transactions(df)
