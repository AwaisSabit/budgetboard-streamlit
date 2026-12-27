# CSV format in detail

BudgetBoard reads one transaction per row.

| Column | Required | Notes |
| --- | --- | --- |
| date | yes | `YYYY-MM-DD` recommended |
| description | no | defaults to `Transaction` |
| category | no | defaults to `Uncategorized` |
| amount | yes | positive number; `Rs 1,500`, `(2,000)` and `-750` are understood |
| type | no | `income` / `expense`; credit/debit and in/out work; inferred from the amount sign when missing |

Column aliases such as `Transaction Date`, `Details`, `Value` and `Kind`
are accepted. Extra columns are ignored. Rows with an unrecognisable date,
a non-numeric or zero amount, or an unknown type are reported by line
number and the whole file is rejected until they are fixed, so totals are
never silently wrong.
