"""
Fetches the standup data from the published Google Sheet CSV URL.
Returns a list of dicts, one per row.

Usage:
    python tools/fetch_sheet.py
"""

import os
import csv
import io
import requests
from dotenv import load_dotenv

load_dotenv()

def fetch_sheet() -> list[dict]:
    url = os.environ["GOOGLE_SHEET_CSV_URL"]
    response = requests.get(url, timeout=15)
    response.raise_for_status()

    reader = csv.DictReader(io.StringIO(response.text))
    rows = [row for row in reader]
    return rows


if __name__ == "__main__":
    rows = fetch_sheet()
    print(f"Fetched {len(rows)} rows")
    for row in rows:
        print(row)
