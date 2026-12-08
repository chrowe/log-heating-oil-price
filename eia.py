#!/usr/bin/env python3
"""
Save EIA's weekly residential heating oil prices for Vermont and New England
to data/eia_heating_oil.csv (issue #36).

Source: EIA's free bulk download of all petroleum series (no API key):
https://www.eia.gov/opendata/bulkfiles.php. PET.zip holds one JSON object per
line, one per series, with every data point. The CSV is rewritten from it on
every run, so EIA's revisions (prices can change the week after they're
published) are picked up.

Weekly prices are collected October to March only, so the CSV has no rows for
April to September.

Usage:
  python eia.py                 # download and write the CSV
  python eia.py --file PET.zip  # use a zip already downloaded
"""

import csv
import io
import json
import os
import sys
import urllib.request
import zipfile
from datetime import date

BULK_URL = 'https://api.eia.gov/bulk/PET.zip'
CSV_FILE = 'data/eia_heating_oil.csv'

# Weekly residential No. 2 heating oil price, $/gal, from EIA's State Heating
# Oil and Propane Program (SHOPP).
SERIES = {
    'PET.W_EPD2F_PRS_SVT_DPG.W': 'Vermont',
    'PET.W_EPD2F_PRS_R1X_DPG.W': 'New England',
}


def parse_series(lines, series=SERIES):
    """[(date, area, price)] for the wanted series, from bulk-file JSON lines.

    Lines are bytes or str. Points without a number (EIA writes "NA" or
    null for missing weeks) are skipped.
    """
    rows = []
    found = set()
    for line in lines:
        # Most of the file is other series: skip them without parsing JSON.
        if not any(s.encode() in line if isinstance(line, bytes) else s in line for s in series):
            continue
        record = json.loads(line)
        area = series.get(record.get('series_id'))
        if area is None:
            continue
        found.add(record['series_id'])
        for period, value in record.get('data', []):
            if not isinstance(value, (int, float)):
                continue
            day = date(int(period[:4]), int(period[4:6]), int(period[6:8]))
            rows.append((day, area, float(value)))
    missing = set(series) - found
    if missing:
        raise ValueError(f'Series not found in the bulk file: {", ".join(sorted(missing))}')
    return sorted(rows)


def read_bulk(source):
    """JSON lines from PET.zip (a path or file object)."""
    with zipfile.ZipFile(source) as z:
        name = next(n for n in z.namelist() if n.lower().endswith('.txt'))
        with z.open(name) as f:
            yield from f


def download(url=BULK_URL):
    print(f'Downloading {url}')
    req = urllib.request.Request(url, headers={'User-Agent': 'log-heating-oil-price'})
    with urllib.request.urlopen(req, timeout=300) as resp:
        return io.BytesIO(resp.read())


def check(rows):
    """Refuse data that doesn't look right, so a bad download can't wipe the CSV."""
    if len(rows) < 100:
        raise ValueError(f'Only {len(rows)} prices; expected years of weekly data')
    # The series go back to 1990, when heating oil was under $1.
    bad = [r for r in rows if not 0.25 <= r[2] <= 15]
    if bad:
        raise ValueError(f'Prices outside $0.25-$15: {bad[:3]}')


def write_csv(rows, path=CSV_FILE):
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    with open(path, 'w', newline='') as f:
        w = csv.writer(f)
        w.writerow(['date', 'area', 'price'])
        for day, area, price in rows:
            w.writerow([day.isoformat(), area, f'{price:.3f}'])


def main(argv):
    source = argv[argv.index('--file') + 1] if '--file' in argv else download()
    rows = parse_series(read_bulk(source))
    check(rows)
    write_csv(rows)
    latest = max(r[0] for r in rows)
    print(f'Wrote {len(rows)} prices to {CSV_FILE}; latest week {latest}:')
    for day, area, price in rows:
        if day == latest:
            print(f'  {area}: ${price:.3f}')


if __name__ == '__main__':
    main(sys.argv[1:])
