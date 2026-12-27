from budgetboard.formatting import (
    format_compact_pkr, format_percent, format_pkr, signed_amount,
)


def test_format_pkr_basic():
    assert format_pkr(12500) == "Rs 12,500"


def test_format_pkr_zero_and_none():
    assert format_pkr(0) == "Rs 0"
    assert format_pkr(None) == "Rs 0"


def test_format_pkr_negative():
    assert format_pkr(-1500) == "-Rs 1,500"


def test_format_pkr_decimals():
    assert format_pkr(1234.5, decimals=2) == "Rs 1,234.50"


def test_format_percent():
    assert format_percent(0.253) == "25.3%"
    assert format_percent(1) == "100.0%"
    assert format_percent(None) == "0.0%"


def test_format_compact_lakh():
    assert format_compact_pkr(250000) == "Rs 2.50 lakh"


def test_format_compact_crore_and_small():
    assert format_compact_pkr(25000000) == "Rs 2.50 crore"
    assert format_compact_pkr(9500) == "Rs 9,500"
    assert format_compact_pkr(-150000) == "-Rs 1.50 lakh"


def test_signed_amount():
    assert signed_amount(500, "income") == 500
    assert signed_amount(500, "expense") == -500
    assert signed_amount(-500, "expense") == -500
