"""slack_report_v1 — Sprint 2 assignment.

Read an orders CSV -> validate rows -> convert amounts -> aggregate paid
orders per day -> format a Slack-style daily summary -> print it.

stdlib only (csv, decimal, sys, logging). No pandas, dotenv & requests libs, added try/except and logging
(Sprint 2). Fill every # TODO body YOURSELF — zero LLM code.
Pseudocode: practice/sprint01/pseudocode.md (approved by the Council 2026-11-27).
"""

import csv
from decimal import Decimal
import sys
import logging
import requests
import os
from dotenv import load_dotenv

def read_orders(csv_path):
    """Read the CSV file into a list of row dicts.
    Input:  csv_path (str) — path to orders_sample.csv
    Output: list[dict] — one dict per row, keys = column names
    """  
    with open(csv_path, newline='', encoding='utf-8') as csvfile:
        reader = csv.DictReader(csvfile)
        rows = list(reader)
        fieldnames = reader.fieldnames
        required_fields = {'created_at', 'amount', 'status'}
        if fieldnames:
            if not required_fields.issubset(fieldnames):
                missing_fields = required_fields.difference(fieldnames)
                raise ValueError(f"{missing_fields} fields are missing in the provided csv file. Please, check!")
    return rows


def validate_rows(rows):
    """Flag each row as valid or malformed (add a 'Valid' boolean).

    Input:  list[dict] — raw rows from read_orders
    Output: list[dict] — same rows, each with row['Valid'] = True/False
    Rules (explicit checks, NO try/except):
      - amount: 0 or 1 '.'; if present, not the first/last char; the remaining
        chars all digits (isdigit on the string with the dot removed); non-empty.
      - status: one of paid / pending / refunded.
      - created_at: YYYY-MM-DD (4-2-2 digits, '-' at the 5th and 8th chars), non-empty.
    """
    for row in rows:
        amount = row['amount']
        status = row['status']
        date = row['created_at']
        amount_ok = (
            isinstance(amount, str)
            and amount.replace('.','').isdigit()
            and not amount.startswith('.')
            and not amount.endswith('.')
            and amount.count('.') <= 1
        )
        status_ok =  (
            isinstance(status, str) 
            and status in ('paid', 'pending', 'refunded')
        )
        date_ok = (
            isinstance(date, str)
            and len(date) == 10
            and date.replace('-','').isdigit()
            and date[4] == '-'
            and date[7] == '-'
        )
        row['Valid'] = amount_ok and status_ok and date_ok
    return rows

 
def convert_amounts(rows):
    """Convert amount strings to Decimal for VALID rows only.

    Input:  list[dict] — rows with 'Valid' flags
    Output: list[dict] — valid rows now hold row['amount'] as a Decimal
    """
    for row in rows:
        if row['Valid']:
            row['amount'] = Decimal(row['amount'])
    return rows


def count_malformed(rows):
    """Count rows flagged as malformed.

    Input:  list[dict] — rows with 'Valid' flags
    Output: int — number of rows where Valid is False
    """
    i = 0
    for row in rows:   
        if not row['Valid']:
            i+=1
    return i
    

def aggregate_daily(rows):
    """Aggregate PAID, VALID orders per day.

    Input:  list[dict] — rows with 'Valid' flags and Decimal amounts
    Output: per-day records sorted by date ascending; each record holds the
            date, the count of paid orders, and the sum of their amounts.
    """
    groups = {}
    for row in rows:
        if row['Valid'] and row['status'] == 'paid':
            key = row['created_at']
            if key not in groups:
                groups[key] = {'count': 0, 'total': Decimal('0')}
            groups[key]['count'] += 1
            groups[key]['total'] += row['amount']

    sorted_dates = sorted(groups)
    records = []
    for date in sorted_dates:
        records.append(
            {'date': date,
            'count': groups[date]['count'],
            'total': groups[date]['total']}
            )
    return records


def format_report(daily, malformed_count):
    """Build the full Slack-style message text.

    Input:  daily — sorted per-day records from aggregate_daily
            malformed_count (int) — from count_malformed
    Output: str — header (date range) + one line per day + footer (skipped count)
    """
    footer = f"Skipped malformed rows: {malformed_count}"
    if daily:
        first_date = daily[0]['date']
        last_date = daily[-1]['date']
        header = f"Daily paid orders summary ({first_date}..{last_date})"
        lines = []
        for item in daily:
            lines.append(f"{item['date']} — {item['count']} paid orders, ${item['total']:.2f}")
        body = "\n".join(lines)
        message = f"{header}\n{body}\n{footer}"
    else:
        message = f"There are no paid orders for the period\n{footer}"
    return message


def main():
    """Orchestrate the pipeline and print the report to stdout."""
    logger = logging.getLogger(__name__)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[logging.FileHandler("run.log"), logging.StreamHandler()],
        )
    try:
        rows = read_orders('data/orders_sample.csv')
        logger.info(f'{len(rows)} rows have been read successfully')
    except FileNotFoundError:
        logger.exception("File not found!")
        sys.exit("File not found! Please, check the path!")
    rows = validate_rows(rows)
    passed = sum(row['Valid'] for row in rows)
    logger.info(f"{passed} rows passed validation, {len(rows) - passed} rows are malformed")
    rows = convert_amounts(rows)
    logger.info("The amount values have been converted to Decimal")
    malformed_count = count_malformed(rows)
    logger.info("The rows with malformed values have been counted")
    daily = aggregate_daily(rows)
    logger.info("The values from valid rows have been aggregated")
    report = format_report(daily, malformed_count)
    logger.info("The report message has been formed")
    load_dotenv()
    try:
        url = os.environ["SLACK_WEBHOOK_URL"]
        logger.info("Retrieved Slack webhook URL")
    except KeyError:
        url = None
        logger.warning("Slack Webhook URL not found, please, check!")
    if url:
        try:
            r = requests.post(url, json = {"text" : report}, timeout = 10)
            r.raise_for_status()
            logger.info("The report sent to Slack successfully")    
        except requests.exceptions.RequestException as e:
            logger.error(f"Slack request failed: {type(e).__name__}: {e}")
    else:
        logger.warning("No webhook URL — skipping Slack post")
    print(report)

if __name__ == '__main__':
    main()
