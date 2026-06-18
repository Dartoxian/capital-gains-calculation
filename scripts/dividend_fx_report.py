"""Build a per-currency dividend spreadsheet from a dividend CSV.

Reads dividend payments from a CSV file and joins each one to the HMRC monthly
average exchange rate that this repository already uses
(utils.exchange_rate.get_exchange_rate). The rate for a dividend is the rate for
the calendar MONTH of its payment date, matching the repo's lookup (which keys
only off month/year).

GBP equivalents use the same convention as main.py: amount_gbp = amount / rate
(HMRC rateNew is foreign-currency units per GBP).

Input CSV columns (header row required, case-insensitive):
    payment_date  -- dd/mm/yyyy
    stock_name    -- free text
    currency      -- 3-letter code, e.g. GBP / USD / EUR
    amount        -- net amount in the base (foreign) currency

See scripts/dividends_example.csv for a sample. Output is an xlsx with one
worksheet per currency.
"""
import argparse
import csv
import os
import sys
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from openpyxl import Workbook
from openpyxl.styles import Font

from utils.exchange_rate import get_exchange_rate

DEFAULT_OUTPUT = "dividend_fx_report.xlsx"

REQUIRED_COLUMNS = ["payment_date", "stock_name", "currency", "amount"]

HEADERS = [
    "Payment Date",
    "Stock Name",
    "Amount (base ccy)",
    "Currency",
    "Rate Month",
    "HMRC Monthly Rate",
    "Amount in GBP",
]


def read_dividends(path):
    """Return an ordered dict {currency: [(date_str, stock, amount), ...]}."""
    dividends = {}
    with open(path, newline="") as f:
        reader = csv.DictReader(f)
        if reader.fieldnames is None:
            raise SystemExit(f"{path} is empty")
        # normalise header names so the CSV is forgiving about case/spacing
        normalised = {name: name.strip().lower() for name in reader.fieldnames}
        missing = [c for c in REQUIRED_COLUMNS if c not in normalised.values()]
        if missing:
            raise SystemExit(
                f"{path} is missing required column(s): {', '.join(missing)}. "
                f"Expected columns: {', '.join(REQUIRED_COLUMNS)}"
            )
        for line_no, raw in enumerate(reader, start=2):
            row = {normalised[k]: (v.strip() if v else "") for k, v in raw.items()}
            if not any(row.get(c) for c in REQUIRED_COLUMNS):
                continue  # skip blank lines
            currency = row["currency"].upper()
            try:
                amount = float(row["amount"])
            except ValueError:
                raise SystemExit(
                    f"{path} line {line_no}: amount '{row['amount']}' is not a number"
                )
            dividends.setdefault(currency, []).append(
                (row["payment_date"], row["stock_name"], amount)
            )
    if not dividends:
        raise SystemExit(f"{path} contained no dividend rows")
    return dividends


def build(dividends, output):
    wb = Workbook()
    wb.remove(wb.active)
    bold = Font(bold=True)

    grand_gbp = 0.0
    for currency, rows in dividends.items():
        ws = wb.create_sheet(title=currency)
        for col, head in enumerate(HEADERS, start=1):
            cell = ws.cell(row=1, column=col, value=head)
            cell.font = bold

        total_base = 0.0
        total_gbp = 0.0
        r = 2
        for date_str, stock, amount in rows:
            on = datetime.strptime(date_str, "%d/%m/%Y")
            rate = get_exchange_rate(currency, on)
            amount_gbp = amount / rate
            ws.cell(row=r, column=1, value=date_str)
            ws.cell(row=r, column=2, value=stock)
            ws.cell(row=r, column=3, value=round(amount, 2))
            ws.cell(row=r, column=4, value=currency)
            ws.cell(row=r, column=5, value=on.strftime("%b %Y"))
            ws.cell(row=r, column=6, value=round(rate, 6))
            ws.cell(row=r, column=7, value=round(amount_gbp, 2))
            total_base += amount
            total_gbp += amount_gbp
            r += 1

        ws.cell(row=r, column=2, value="TOTAL").font = bold
        ws.cell(row=r, column=3, value=round(total_base, 2)).font = bold
        ws.cell(row=r, column=7, value=round(total_gbp, 2)).font = bold

        # widen columns for readability
        widths = [14, 42, 18, 10, 12, 19, 15]
        for col, w in enumerate(widths, start=1):
            ws.column_dimensions[ws.cell(row=1, column=col).column_letter].width = w

        grand_gbp += total_gbp
        print(f"{currency}: {len(rows)} dividends, "
              f"base total {total_base:,.2f} {currency}, "
              f"GBP total {total_gbp:,.2f}")

    wb.save(output)
    print(f"\nGrand total in GBP: {grand_gbp:,.2f}")
    print(f"Saved {output}")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--input", required=True,
        help="Path to the dividend CSV (see scripts/dividends_example.csv)",
    )
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT,
        help=f"Output xlsx path (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()
    if not os.path.exists(args.input):
        parser.error(f"{args.input} does not exist")
    build(read_dividends(args.input), args.output)


if __name__ == "__main__":
    main()
