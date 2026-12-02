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
  TARGET_PRICE alert when the Irving price drops below this, e.g. 4.25

Alerts (issue #5): on a day worth acting on, the same notification starts its
title with the alert, adds a line about it, and is sent at high priority:
  - a new 30-day low (lower than every price in the 30 days before it),
    headlined with the real span, e.g. "Lowest since Jul 15",
  - the price crossing below TARGET_PRICE (an Actions repository variable;
    every later day under it gets a reminder line at normal priority),
  - the cheapest dealer changing in either zip code (oil_prices_by_dealer.csv).

Quiet days (issue #5): no notification when the price has moved less than 1%
since the last day that was notified (so weekends and tiny moves are skipped,
but a slow drift still gets through), unless there's an alert or a Playwright
fallback note. The last notified day is worked out by replaying the CSV, so
no state is kept. --always sends anyway (notify.yml's test sends use it).

With --failure it sends a high-priority alert that the scrape failed instead
(issue #38). Tapping it opens the failed run's log.

Usage:
  python notify.py                      # send
  python notify.py --dry-run            # print the message instead
  python notify.py --always             # send even on a quiet day
  python notify.py --failure [--dry-run]
"""

import csv
import json
import os
import sys
import urllib.request
from datetime import date, timedelta

CSV_FILE = 'irving_oil_prices.csv'
DEALER_FILE = 'oil_prices_by_dealer.csv'
SCRAPE_LOG = 'scrape_log.csv'
DEFAULT_SITE_URL = 'https://log-heating-oil-price.pages.dev/'
MIN_CHANGE = 0.01  # 1%: smaller moves since the last notification are skipped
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


def new_low(rows, days=30):
    """An alert if the latest price is below every price in the `days` before it.

    A price that stays at the low the next day isn't lower than that low, so
    it alerts once. No alert if there are no prices in the window.
    """
    today, current = rows[-1]
    window = [p for d, p in rows[:-1] if today - timedelta(days=days) <= d < today]
    if not window or current >= min(window):
        return None
    # The alert fires on a 30-day low, but the headline names the real span,
    # e.g. "Lowest since Jul 15", since that says how good the price is.
    since = last_price_at_or_below(rows, current)
    if since is None:
        title = 'Lowest price on record'
        line = f'Lowest price on record (since {rows[0][0]:%b %-d, %Y})'
    else:
        title = f'Lowest since {since:%b %-d}' + ('' if since.year == today.year else f', {since.year}')
        line = f'Lowest since {since:%b %-d, %Y} ({span_text(today - since)}; alerts on a new {days}-day low)'
    return {'title': title, 'line': line, 'high': True}


def span_text(delta):
    """'5 weeks', '4 months', '2 years' for a timedelta of at least 30 days."""
    days = delta.days
    if days < 60:
        return f'{days // 7} weeks'
    if days < 730:
        return f'{round(days / 30.44)} months'
    return f'{days // 365} years'


def last_price_at_or_below(rows, price):
    """The day before the latest one when the price was last this low, or None."""
    for d, p in reversed(rows[:-1]):
        if p <= price:
            return d
    return None


def read_target(value):
    """TARGET_PRICE as a float, or None if it's unset or not a number."""
    try:
        target = float(value)
    except (TypeError, ValueError):
        return None
    return target if target > 0 else None


def under_target(rows, target):
    """An alert on the day the price crosses below `target`, a reminder after."""
    if target is None:
        return None
    current = rows[-1][1]
    if current >= target:
        return None
    crossed = len(rows) < 2 or rows[-2][1] >= target
    return {'title': f'Under your ${target:.2f} target',
            'line': f'Under your ${target:.2f} target',
            'high': crossed}


def read_dealers(path=DEALER_FILE):
    """{zip: {date: {dealer: (price, gallons)}}}, the last row winning per day."""
    by_zip = {}
    try:
        with open(path, newline='') as f:
            for r in csv.DictReader(f):
                if not r.get('price'):
                    continue
                day = date.fromisoformat(r['date'])
                by_zip.setdefault(r['zip'], {}).setdefault(day, {})[r['dealer']] = (float(r['price']), r.get('gallons', ''))
    except FileNotFoundError:
        return {}
    return by_zip


def cheapest(quotes):
    """The dealers tied for the lowest price, and that price."""
    low = min(p for p, _ in quotes.values())
    return {d for d, (p, _) in quotes.items() if p == low}, low


def quote_text(dealer, price, gallons):
    # Energy Co-op quotes for 125 gallons, the others for 300, so say so when
    # a quote isn't for 300.
    note = '' if not gallons or gallons.startswith('300') else f' for {gallons.replace(" gallons", " gal")}'
    return f'{dealer} ${price:.3f}{note}'


def dealer_changes(by_zip, today):
    """An alert if, in any zip, today's cheapest dealer wasn't cheapest last time.

    Compares `today` with the previous day that zip had prices. Ties count: if
    a dealer that was cheapest is still tied for cheapest, nothing changed.
    Nothing if the dealer file has no prices for `today`.
    """
    lines = []
    for zip_code in sorted(by_zip):
        days = by_zip[zip_code]
        if today not in days:
            continue
        earlier = [d for d in days if d < today]
        if not earlier:
            continue
        before = days[max(earlier)]
        now_cheapest, _ = cheapest(days[today])
        was_cheapest, _ = cheapest(before)
        if now_cheapest & was_cheapest:
            continue
        new = sorted(now_cheapest)[0]
        old = sorted(was_cheapest)[0]
        lines.append(f'{zip_code}: {quote_text(new, *days[today][new])} is now cheapest '
                     f'(was {quote_text(old, *before[old])})')
    if not lines:
        return None
    return {'title': 'Cheapest dealer changed', 'line': '\n'.join(lines), 'high': True}


def find_alerts(rows, by_zip, target):
    """Alerts for the latest day, in title order (issue #5)."""
    found = [new_low(rows), under_target(rows, target), dealer_changes(by_zip, rows[-1][0])]
    return [a for a in found if a]


def with_alerts(title, body, alerts):
    """Add alert lines above the changes, and lead the title with the first
    alert that is high priority. Returns (title, body, high)."""
    if not alerts:
        return title, body, False
    lines = '\n'.join(a['line'] for a in alerts)
    body = f'{lines}\n{body}' if body else lines
    high = [a for a in alerts if a['high']]
    if high:
        title = title.replace('Heating oil', high[0]['title'], 1)
    return title, body, bool(high)


def last_notified(rows, min_change=MIN_CHANGE):
    """(date, price) of the last day before the latest that was notified.

    Replays the CSV: the first day is notified, then each day whose price
    moved at least `min_change` from the last notified price. Alerts aren't
    replayed, so a day notified only for an alert doesn't count; that only
    makes the next notification come a little sooner.
    """
    base = rows[0]
    for day in rows[1:-1]:
        if abs(day[1] - base[1]) >= min_change * base[1]:
            base = day
    return base


def is_quiet(rows, min_change=MIN_CHANGE):
    """True if the latest price moved less than `min_change` since the last
    notified day."""
    if len(rows) < 2:
        return False
    _, base = last_notified(rows, min_change)
    return abs(rows[-1][1] - base) < min_change * base


def since_line(rows, min_change=MIN_CHANGE):
    """"Since 2026-11-24: ▼ ..." when the last notified day isn't the day
    before, so small daily moves that add up are visible. Else None."""
    if len(rows) < 3:
        return None
    day, base = last_notified(rows, min_change)
    if day == rows[-2][0]:
        return None
    text, _ = format_change(rows[-1][1], base)
    return f'Since {day.isoformat()}: {text}'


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
    alerts = find_alerts(rows, read_dealers(), read_target(os.environ.get('TARGET_PRICE')))
    title, body, high = with_alerts(title, body, alerts)
    since = since_line(rows)
    if since:
        body = f'{body}\n{since}' if body else since
    note = fallback_note(rows[-1][0])
    if note:
        body = f'{body}\n{note}' if body else note
    # A reminder (still under target) doesn't break a quiet day; a high alert does.
    quiet = is_quiet(rows) and not high and not note and '--always' not in argv
    if '--dry-run' in argv:
        print(title)
        print(body)
        if high:
            print('(high priority)')
        if quiet:
            print('(quiet day: less than 1% change since the last notification, so nothing would be sent)')
        return
    if quiet:
        print('Price moved less than 1% since the last notification; skipping')
        return
    if not os.environ.get('NTFY_TOPIC'):
        print('NTFY_TOPIC not set; skipping notification')
        return
    # 4 = high, as for the failure alert.
    send(title, body, tag, priority=4 if high else None)


if __name__ == '__main__':
    main(sys.argv[1:])
