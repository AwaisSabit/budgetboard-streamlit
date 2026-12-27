"""Currency and percentage formatting helpers (no Streamlit, no pandas)."""


def format_pkr(amount, decimals=0):
    """Format a number as Pakistani rupees, e.g. Rs 12,500 or -Rs 1,500."""
    if amount is None:
        return "Rs 0"
    value = float(amount)
    sign = "-" if value < 0 else ""
    return f"{sign}Rs {abs(value):,.{decimals}f}"


def format_percent(fraction, decimals=1):
    """Format a fraction such as 0.253 as '25.3%'."""
    if fraction is None:
        return "0.0%"
    return f"{float(fraction) * 100:.{decimals}f}%"


def format_compact_pkr(amount):
    """Short form for large amounts using lakh and crore, common in Pakistan."""
    if amount is None:
        return "Rs 0"
    value = float(amount)
    sign = "-" if value < 0 else ""
    magnitude = abs(value)
    if magnitude >= 10_000_000:
        return f"{sign}Rs {magnitude / 10_000_000:.2f} crore"
    if magnitude >= 100_000:
        return f"{sign}Rs {magnitude / 100_000:.2f} lakh"
    return format_pkr(value)


def signed_amount(amount, transaction_type):
    """Return amount with a sign: income positive, expense negative."""
    value = abs(float(amount))
    return value if str(transaction_type).lower() == "income" else -value
