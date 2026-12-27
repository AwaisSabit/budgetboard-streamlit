# BudgetBoard

A personal-finance dashboard built with Streamlit and pandas. Upload a CSV of
your transactions (or explore the built-in sample data) and see income,
spending, category breakdowns, monthly trends, budgets, recurring payments
and a savings goal, all in Pakistani rupees.

Built as part of a 30-day portfolio challenge, Nov–Dec 2026.

## Features

- CSV upload with flexible parsing: common column aliases, amounts like
  `Rs 1,500` or `(2,000)`, and type labels such as credit/debit are accepted.
  Bad rows are reported by line number with a plain-language reason.
- Built-in sample data: six months for a salaried person in Lahore, so the
  dashboard works before you upload anything. Downloadable as a template CSV.
- KPI cards: income, expenses, net and savings rate.
- Filters: date range, categories, income/expense type and text search.
- Charts (Streamlit native): expenses by category, monthly income vs
  expenses vs net, spending by weekday, budget vs actual.
- Editable monthly budget per category with under / near-limit / over-budget
  status. Filter to one month for a fair monthly comparison.
- Recurring-payment detection (descriptions repeating three or more times,
  with typical amount, average gap and estimated monthly cost).
- Plain-language insights and category change, latest month vs previous.
- Savings-goal progress bar with the monthly saving needed to reach it.
- Top expenses table, full filtered table, and CSV export of filtered data.
- PKR formatting throughout, including lakh/crore short forms.

## CSV format

```csv
date,description,category,amount,type
2025-12-01,Monthly salary,Salary,185000,income
2025-12-03,House rent,Housing,55000,expense
2025-12-08,Groceries at local store,Groceries,16800,expense
```

- `date`: `YYYY-MM-DD` is safest; other recognisable dates are parsed too.
- `amount`: a positive number; commas and an `Rs`/`PKR` prefix are fine.
  Brackets or a minus sign mean money out.
- `type`: `income` or `expense` (credit/debit and in/out also work).
  If the column is missing, the sign of the amount decides.
- `category` and `description` are optional; missing values become
  `Uncategorized` and `Transaction`. Only `date` and `amount` are required.

See `data/sample_transactions.csv` for a full example and
`docs/csv-format.md` for the format in detail.

## Run it

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open the local address Streamlit prints (usually http://localhost:8501).

## Tests

```bash
pip install pytest
pytest -q
```

The logic lives in the `budgetboard` package (`parsing`, `aggregation`,
`budgets`, `insights`, `formatting`, `sample_data`) and is tested without
importing Streamlit; `app.py` is a thin UI layer on top.

## Project layout

```
app.py                    Streamlit dashboard (UI only)
budgetboard/
  parsing.py              CSV loading, aliases, validation
  aggregation.py          KPIs, filters, breakdowns, trends, export
  budgets.py              budget vs actual, savings goals
  insights.py             recurring detection, plain-language insights
  formatting.py           PKR and percentage formatting
  sample_data.py          built-in sample transactions
data/sample_transactions.csv
tests/                    pytest suite for the logic package
```

## Limits

- One currency (PKR) and one user; no accounts, database or bank sync.
  Uploaded data lives only in the browser session.
- Budgets are monthly figures. The budget section compares against one
  month at a time and starts on the latest month in the current filter;
  pick another month there to compare that month instead.
- Recurring detection matches repeated descriptions; it cannot tell a
  subscription from a habit with the same wording.
- Charts use Streamlit's built-in charting to keep dependencies light,
  so styling options are limited compared with a dedicated chart library.
- Sample data is illustrative and is not financial advice.

## License

MIT, see `LICENSE`.
