# capital-gains-calculation

Tools for working out UK capital gains and dividend figures from interactive
investor exports, using the HMRC monthly average exchange rates that
`utils/exchange_rate.py` fetches and caches under `cache/`.

## Capital gains (`main.py`)

```bash
python main.py --path path/to/transactions.csv
```

This reads an interactive investor transaction CSV and writes
`*-processed.csv` files alongside it.

## Dividend FX report (`scripts/dividend_fx_report.py`)

Builds a spreadsheet of dividends with one worksheet per currency. Each
dividend is joined to the HMRC monthly average exchange rate for the calendar
month of its payment date, and converted to GBP using the repo's convention
(`amount_gbp = amount / rate`, since HMRC quotes foreign-currency units per
GBP).

### Install

```bash
pip install openpyxl
```

### Run

```bash
python scripts/dividend_fx_report.py --input path/to/dividends.csv
# optional: choose the output filename (defaults to dividend_fx_report.xlsx)
python scripts/dividend_fx_report.py --input dividends.csv --output report.xlsx
```

On first run for a given month, the exchange rate for that month is fetched
from HMRC and cached under `cache/`; subsequent runs reuse the cache.

### Input file shape

A CSV with a header row and the following columns (column names are
case-insensitive):

| Column         | Description                                            |
| -------------- | ------------------------------------------------------ |
| `payment_date` | Dividend payment date in `dd/mm/yyyy` format           |
| `stock_name`   | Free-text name of the holding                          |
| `currency`     | 3-letter currency code, e.g. `GBP`, `USD`, `EUR`       |
| `amount`       | Net dividend amount in its own (base) currency         |

Example (`scripts/dividends_example.csv`):

```csv
payment_date,stock_name,currency,amount
25/06/2025,Example FTSE 100 ETF GBP,GBP,100.00
25/06/2025,Example S&P 500 ETF USD,USD,150.00
02/07/2025,Example Europe ETF EUR,EUR,90.25
```

The generated `.xlsx` (and any CSV containing your own financial data) is not
tracked in this repository — keep those files outside version control.
