"""CSV parsing and validation for BudgetBoard transactions.

Canonical columns: date, description, category, amount, type
where type is "income" or "expense" and amount is a positive number.
Common aliases and messy amounts (commas, "Rs", brackets) are accepted.
Only date and amount are strictly required: a missing type is inferred
from the sign of the amount, a missing category becomes "Uncategorized"
and a missing description becomes "Transaction".
"""

import io
import re

import pandas as pd

CANONICAL_COLUMNS = ["date", "description", "category", "amount", "type"]

COLUMN_ALIASES = {
    "date": "date", "transaction date": "date", "txn date": "date", "day": "date",
    "description": "description", "desc": "description", "details": "description",
    "note": "description", "notes": "description", "title": "description",
    "name": "description", "particulars": "description",
    "category": "category", "cat": "category", "group": "category",
    "amount": "amount", "value": "amount", "total": "amount", "rs": "amount",
    "pkr": "amount", "money": "amount",
    "type": "type", "kind": "type", "direction": "type",
    "income/expense": "type", "transaction type": "type",
}

TYPE_ALIASES = {
    "income": "income", "in": "income", "credit": "income", "cr": "income",
    "earning": "income", "earnings": "income", "received": "income", "+": "income",
    "expense": "expense", "expenses": "expense", "out": "expense",
    "debit": "expense", "dr": "expense", "spending": "expense",
    "spent": "expense", "payment": "expense", "-": "expense",
}


class TransactionDataError(ValueError):
    """Raised when a CSV cannot be turned into clean transactions."""

    def __init__(self, errors):
        if isinstance(errors, str):
            errors = [errors]
        self.errors = list(errors)
        super().__init__("; ".join(self.errors))


def empty_transactions():
    """An empty DataFrame with the canonical columns and dtypes."""
    return pd.DataFrame({
        "date": pd.Series(dtype="datetime64[ns]"),
        "description": pd.Series(dtype="object"),
        "category": pd.Series(dtype="object"),
        "amount": pd.Series(dtype="float64"),
        "type": pd.Series(dtype="object"),
    })


def normalize_column_name(name):
    cleaned = re.sub(r"[^a-z0-9/ ]+", " ", str(name).strip().lower())
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return COLUMN_ALIASES.get(cleaned, cleaned)


def clean_amount(value):
    """Turn 'Rs 1,500', '(2,000)', '-750.50' etc. into a float, or None."""
    if value is None:
        return None
    if isinstance(value, (int, float)):
        return None if pd.isna(value) else float(value)
    text = str(value).strip()
    if not text or text.lower() in {"nan", "none", "-"}:
        return None
    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1]
    text = re.sub(r"(?i)\b(rs|pkr)\b\.?", "", text)
    text = text.replace(",", "").replace(" ", "").strip()
    if text.startswith("+"):
        text = text[1:]
    try:
        number = float(text)
    except ValueError:
        return None
    return -abs(number) if negative else number


def normalize_type(value, amount=None):
    """Map a type label to income/expense; infer from amount sign if blank."""
    if value is not None and not (isinstance(value, float) and pd.isna(value)):
        key = str(value).strip().lower()
        if key in TYPE_ALIASES:
            return TYPE_ALIASES[key]
        if key:
            return None
    if amount is not None:
        return "expense" if amount < 0 else "income"
    return None


def _read_raw(source):
    if isinstance(source, (bytes, bytearray)):
        text = bytes(source).decode("utf-8-sig", errors="replace")
        buffer = io.StringIO(text)
    elif isinstance(source, str):
        buffer = io.StringIO(source)
    else:  # file-like, e.g. an uploaded file object
        buffer = source
    try:
        return pd.read_csv(buffer, dtype=str, keep_default_na=False)
    except Exception as exc:  # pandas raises several error types here
        raise TransactionDataError(f"Could not read the CSV file: {exc}") from exc


def load_transactions(source):
    """Parse CSV text/bytes/file into a clean, date-sorted DataFrame.

    Raises TransactionDataError with plain-language, row-level messages.
    """
    raw = _read_raw(source)
    if raw.empty and len(raw.columns) == 0:
        raise TransactionDataError("The file is empty. Upload a CSV with a header row.")
    rename = {}
    seen = set()
    for column in raw.columns:
        canonical = normalize_column_name(column)
        if canonical in CANONICAL_COLUMNS and canonical not in seen:
            rename[column] = canonical
            seen.add(canonical)
    df = raw.rename(columns=rename)
    missing = [c for c in ("date", "amount") if c not in df.columns]
    if missing:
        found = ", ".join(str(c) for c in raw.columns) or "none"
        raise TransactionDataError(
            f"Missing required column(s): {', '.join(missing)}. "
            f"Expected columns date, description, category, amount, type; found: {found}."
        )
    if len(df) == 0:
        raise TransactionDataError("The CSV has a header but no transaction rows.")

    errors = []
    records = []
    for index, row in df.iterrows():
        line = int(index) + 2  # header is line 1
        raw_date = str(row.get("date", "")).strip()
        parsed_date = pd.to_datetime(raw_date, errors="coerce", dayfirst=False)
        if not raw_date or pd.isna(parsed_date):
            errors.append(f"Row {line}: date '{raw_date}' is not a recognisable date (use YYYY-MM-DD).")
            continue
        amount = clean_amount(row.get("amount", ""))
        if amount is None:
            errors.append(f"Row {line}: amount '{row.get('amount', '')}' is not a number.")
            continue
        if amount == 0:
            errors.append(f"Row {line}: amount is zero; every transaction needs a non-zero amount.")
            continue
        txn_type = normalize_type(row.get("type", ""), amount)
        if txn_type is None:
            errors.append(f"Row {line}: type '{row.get('type', '')}' must be income or expense.")
            continue
        description = str(row.get("description", "")).strip() or "Transaction"
        category = str(row.get("category", "")).strip() or "Uncategorized"
        records.append({
            "date": parsed_date.normalize(),
            "description": description,
            "category": category.title() if category.islower() or category.isupper() else category,
            "amount": abs(amount),
            "type": txn_type,
        })
    if errors:
        shown = errors[:10]
        if len(errors) > 10:
            shown.append(f"...and {len(errors) - 10} more problem row(s).")
        raise TransactionDataError(shown)
    result = pd.DataFrame.from_records(records, columns=CANONICAL_COLUMNS)
    result["date"] = pd.to_datetime(result["date"])
    result["amount"] = result["amount"].astype(float)
    return result.sort_values(["date", "description"]).reset_index(drop=True)


def validate_transactions(df):
    """Return a list of problems with an already-parsed DataFrame."""
    problems = []
    for column in CANONICAL_COLUMNS:
        if column not in df.columns:
            problems.append(f"Missing column: {column}")
    if problems:
        return problems
    if (df["amount"] <= 0).any():
        problems.append("Amounts must be positive; use type for direction.")
    bad_types = sorted(set(df["type"]) - {"income", "expense"})
    if bad_types:
        problems.append(f"Unknown type value(s): {', '.join(map(str, bad_types))}")
    if df["date"].isna().any():
        problems.append("Some dates are missing.")
    return problems
