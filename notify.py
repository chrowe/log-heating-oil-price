#!/usr/bin/env python3
"""
Send a daily heating oil price update to a phone via ntfy (https://ntfy.sh).

Reads irving_oil_prices.csv and posts the latest price plus the change over
the previous 1, 7 and 30 days to the ntfy topic in the NTFY_TOPIC env var.
If scrape_log.csv says that day's prices came from the Playwright fallback,
the message says so (#50).
If NTFY_TOPIC is not set, nothing is sent.

Optional env vars:
  NTFY_SERVER  ntfy server (default https://ntfy.sh)
  NTFY_TOKEN   access token, for reserved topics or self-hosted servers
  SITE_URL     page opened when the notification is tapped

With --failure it sends a high-priority alert that the scrape failed instead
(issue #38). Tapping it opens the failed run's log.

Usage:
  python notify.py                      # send
  python notify.py --dry-run            # print the message instead
  python notify.py --failure [--dry-run]
"""

import csv
import json
import os
import sys
import urllib.request
from datetime import date, timedelta

CSV_FILE = 'irving_oil_prices.csv'
SCRAPE_LOG = 'scrape_log.csv'
DEFAULT_SITE_URL = 'https://log-heating-oil-price.pages.dev/'
PERIODS = [(1, '1 day'), (7, '7 days'), (30, '30 days')]


def read_prices(path=CSV_FILE):
    """(date, price) rows in date order, one per date.

    If a date appears more than once, the last row written for it wins (#15).
    """
    with open(path, newline='') as f:
        by_date = {date.fromisoformat(r['date']): float(r['price'])
                   for r in csv.DictReader(f) if r.get('price')}
    return sorted(by_date.items())


def fallback_note(latest_day, path=SCRAPE_LOG):
    """A line about the Playwright fallback if the scrape for `latest_day` used it."""
    try:
        with open(path, newline='') as f:
            rows = list(csv.DictReader(f))
    except FileNotFoundError:
        return None
    if not rows:
        return None
    last = rows[-1]
    if last.get('source') != 'playwright' or last.get('date') != latest_day.isoformat():
        return None
    detail = last.get('detail')
    return 'Prices came from the Playwright fallback' + (f' ({detail})' if detail else '')


def price_on_or_before(rows, day):
    """Latest price recorded on or before `day` (the CSV has gaps)."""
    match = None
    for d, p in rows:
        if d > day:
            break
        match = p
    return match


def arrow(change):
    if change > 0:
        return '▲'
    if change < 0:
        return '▼'
    return '–'


def format_change(current, previous):
    change = current - previous
    pct = change / previous * 100 if previous else 0
    return f'{arrow(change)} ${abs(change):.3f} ({pct:+.1f}%)', change


def build_message(rows):
    """Return (title, body, tag) for the latest price in `rows`."""
    today, current = rows[-1]

    # 1 day compares against the previous entry, whatever its date.
    lines = []
    day_change = None
    if len(rows) > 1:
        text, day_change = format_change(current, rows[-2][1])
        lines.append(f'1 day: {text}')
    for days, label in PERIODS[1:]:
        previous = price_on_or_before(rows, today - timedelta(days=days))
        if previous is not None:
            text, _ = format_change(current, previous)
            lines.append(f'{label}: {text}')

    title = f'Heating oil: ${current:.3f}/gal'
    if day_change is not None:
        title += f' ({arrow(day_change)} ${abs(day_change):.3f})'

    if not day_change:
        tag = 'heavy_minus_sign'
    elif day_change > 0:
        tag = 'chart_with_upwards_trend'
    else:
        tag = 'chart_with_downwards_trend'

    return title, '\n'.join(lines), tag


def run_url():
    """Link to this GitHub Actions run, or None outside Actions."""
    server = os.environ.get('GITHUB_SERVER_URL')
    repo = os.environ.get('GITHUB_REPOSITORY')
    run_id = os.environ.get('GITHUB_RUN_ID')
    if not (server and repo and run_id):
        return None
    return f'{server}/{repo}/actions/runs/{run_id}'


def build_failure_message():
    """Return (title, body, tag, click) for a failed scrape (issue #38)."""
    url = run_url()
    body = "Today's prices may be missing. Tap to open the run's log."
    if not url:
        body = "Today's prices may be missing. Check the Run script workflow."
    return 'Heating oil scrape failed', body, 'warning', url


def send(title, body, tag, click=None, priority=None):
    # JSON publishing keeps the non-ASCII arrows out of HTTP headers.
    server = os.environ.get('NTFY_SERVER') or 'https://ntfy.sh'
    payload = {
        'topic': os.environ['NTFY_TOPIC'],
        'title': title,
        'message': body,
        'tags': [tag],
        'click': click or os.environ.get('SITE_URL') or DEFAULT_SITE_URL,
    }
    if priority:
        payload['priority'] = priority
    headers = {'Content-Type': 'application/json'}
    token = os.environ.get('NTFY_TOKEN')
    if token:
        headers['Authorization'] = f'Bearer {token}'
    req = urllib.request.Request(server.rstrip('/'),
                                 data=json.dumps(payload).encode('utf-8'),
                                 headers=headers, method='POST')
    with urllib.request.urlopen(req, timeout=30) as resp:
        print(f'ntfy responded {resp.status}')


def main(argv):
    if '--failure' in argv:
        title, body, tag, click = build_failure_message()
        if '--dry-run' in argv:
            print(title)
            print(body)
            return
        if not os.environ.get('NTFY_TOPIC'):
            print('NTFY_TOPIC not set; skipping notification')
            return
        # 4 = high: ntfy shows it with a longer vibration and a pop-over.
        send(title, body, tag, click=click, priority=4)
        return
    rows = read_prices()
    title, body, tag = build_message(rows)
    note = fallback_note(rows[-1][0])
    if note:
        body = f'{body}\n{note}' if body else note
    if '--dry-run' in argv:
        print(title)
        print(body)
        return
    if not os.environ.get('NTFY_TOPIC'):
        print('NTFY_TOPIC not set; skipping notification')
        return
    send(title, body, tag)


if __name__ == '__main__':
    main(sys.argv[1:])
