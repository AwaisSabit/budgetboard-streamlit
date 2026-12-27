from budgetboard.parsing import load_transactions, validate_transactions
from budgetboard.sample_data import sample_csv_text, sample_transactions


def test_sample_loads_and_validates():
    df = sample_transactions()
    assert len(df) >= 80
    assert validate_transactions(df) == []


def test_sample_covers_six_months_both_types():
    df = sample_transactions()
    assert df["date"].dt.to_period("M").nunique() == 6
    assert set(df["type"]) == {"income", "expense"}


def test_sample_csv_round_trips_through_parser():
    df = load_transactions(sample_csv_text())
    assert len(df) == len(sample_transactions())


def test_sample_amounts_positive():
    assert (sample_transactions()["amount"] > 0).all()
