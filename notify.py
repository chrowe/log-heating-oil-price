#!/usr/bin/env python3
"""
Send a daily heating oil price update to a phone via ntfy (https://ntfy.sh).

Reads data/irving_oil_prices.csv and posts the latest price plus the change over
the previous 1, 7 and 30 days to the ntfy topic in the NTFY_TOPIC env var.
If data/scrape_log.csv says that day's prices came from the Playwright fallback,
the message says so (#50) and stands out (#91): a warning tag (shown as an
emoji before the title), "Fallback scrape" in place of "Heating oil" unless a
price alert leads the title, and the fallback line at the top with a line per
zip code from data/fallback_log.csv: how long it took, how long the Search button
took (issue #48's wait) and any retries.
If NTFY_TOPIC is not set, nothing is sent.

Optional env vars:
  NTFY_SERVER  ntfy server (default https://ntfy.sh)
  NTFY_TOKEN   access token, for reserved topics or self-hosted servers
  SITE_URL     page opened when the notification is tapped
  TARGET_PRICE alert when the Irving price drops below this, e.g. 4.25

Alerts (issue #5): on a day worth acting on, the same notification starts its
title with the alert and is sent at high priority:
  - a new 30-day low (lower than every price in the 30 days before it),
    headlined with the real span, e.g. "Lowest since Jul 15",
  - the price crossing below TARGET_PRICE (an Actions repository variable),
  - the cheapest dealer changing in either zip code (data/oil_prices_by_dealer.csv),
    which also adds a line per zip above the changes.

Under the target (issue #88): every day the price is under TARGET_PRICE, the
title says so after the lead, e.g. "Lowest since Jul 15 · under $4.50: ..." or
"Heating oil · under $4.50: ...". Only the crossing day is high priority.

Quiet days (issues #5, #88): no notification when the price has moved less
than 1% since the last day that was notified and less than 1% since the day
before (so weekends and tiny moves are skipped, but a slow drift or a 1% day
still gets through), unless there's an alert or a Playwright fallback note.
The last notified day is worked out by replaying the CSV, so no state is kept.
--always sends anyway (notify.yml's test sends use it).

With --failure it sends a high-priority alert that the scrape failed instead
(issue #38). Tapping it opens the failed run's log. If the run fell back to
Playwright today, it adds the same per-zip lines.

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
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

CSV_FILE = 'data/irving_oil_prices.csv'
DEALER_FILE = 'data/oil_prices_by_dealer.csv'
SCRAPE_LOG = 'data/scrape_log.csv'
FALLBACK_LOG = 'data/fallback_log.csv'
OLD_SEARCH_WAIT = 5  # seconds: Playwright's default, which #48 raised to 30
DEFAULT_SITE_URL = 'https://log-heating-oil-price.pages.dev/'
MIN_CHANGE = 0.01  # 1%: smaller moves since the last notification and since yesterday are skipped
PERIODS = [(1, '1 day'), (7, '7 days'), (30, '30 days')]


def read_prices(path=CSV_FILE):
    """(date, price) rows in date order, one per date.

    If a date appears more than once, the last row written for it wins (#15).
    """
    with open(path, newline='') as f:
        by_date = {date.fromisoformat(r['date']): float(r['price'])
                   for r in csv.DictReader(f) if r.get('price')}
    return sorted(by_date.items())


def read_csv(path):
    try:
        with open(path, newline='') as f:
            return list(csv.DictReader(f))
    except FileNotFoundError:
        return []


def fallback_note(latest_day, path=SCRAPE_LOG):
    """A line about the Playwright fallback if the scrape for `latest_day` used it."""
    rows = read_csv(path)
    if not rows:
        return None
    last = rows[-1]
    if last.get('source') != 'playwright' or last.get('date') != latest_day.isoformat():
        return None
    detail = last.get('detail')
    return 'Prices came from the Playwright fallback' + (f' ({detail})' if detail else '')


def seconds(text):
    return f'{float(text):.0f} s'


def attempt_text(row):
    """One Playwright attempt from data/fallback_log.csv, e.g. "ok in 14 s (Search button 6 s)"."""
    result = row.get('result') or '?'
    text = f"{result} in {seconds(row['total_s'])}" if result == 'ok' else \
        f"{result} after {seconds(row['total_s'])}"
    wait = row.get('search_wait_s')
    if wait:
        text += f' (Search button {seconds(wait)}'
        if float(wait) > OLD_SEARCH_WAIT:
            text += f', over the old {OLD_SEARCH_WAIT} s limit'
        text += ')'
    return text


def fallback_lines(day, path=FALLBACK_LOG):
    """A line per zip code for the last run's Playwright attempts on `day` (#91).
    A second run that day starts again at attempt 1, so only its attempts count."""
    by_zip = {}
    for row in read_csv(path):
        if row.get('date') != day.isoformat():
            continue
        if row.get('attempt') == '1':
            by_zip[row['zip']] = []
        by_zip.setdefault(row['zip'], []).append(row)
    lines = []
    for zip_code, attempts in by_zip.items():
        if len(attempts) == 1:
            lines.append(f'{zip_code}: {attempt_text(attempts[0])}')
        else:
            tries = '; '.join(f"try {a['attempt']} {attempt_text(a)}" for a in attempts)
            lines.append(f'{zip_code}: {tries}')
    return lines


def with_fallback(title, body, tags, note, lines):
    """Make a fallback day stand out (#91). Returns (title, body, tags).
    "Fallback scrape" takes the place of "Heating oil" when that still leads
    the title, so a price alert that leads it stays (even a high-priority day
    led by "Heating oil · under $X", the target crossing)."""
    if not note:
        return title, body, tags
    title = title.replace('Heating oil', 'Fallback scrape', 1)
    top = '\n'.join([note] + lines)
    body = f'{top}\n{body}' if body else top
    return title, body, ['warning'] + tags


def vermont_today():
    return datetime.now(ZoneInfo('America/New_York')).date()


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
    # The title says it all, so there's no body line (#88).
    since = last_price_at_or_below(rows, current)
    if since is None:
        title = 'Lowest price on record'
    else:
        title = f'Lowest since {since:%b %-d}' + ('' if since.year == today.year else f', {since.year}')
    return {'title': title, 'line': None, 'high': True}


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
    """An alert on the day the price crosses below `target`, a reminder after.
    Either way it goes in the title after the lead (#88), with no body line."""
    if target is None:
        return None
    current = rows[-1][1]
    if current >= target:
        return None
    crossed = len(rows) < 2 or rows[-2][1] >= target
    return {'title': f'under ${target:.2f}', 'line': None, 'high': crossed,
            'suffix': True}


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
    """Add alert lines above the changes, lead the title with the first high
    alert that isn't the target, and add "· under $X" after the lead when the
    price is under the target (#88). Returns (title, body, high)."""
    if not alerts:
        return title, body, False
    lines = '\n'.join(a['line'] for a in alerts if a['line'])
    if lines:
        body = f'{lines}\n{body}' if body else lines
    leads = [a for a in alerts if a['high'] and not a.get('suffix')]
    lead = leads[0]['title'] if leads else 'Heating oil'
    suffixes = [a['title'] for a in alerts if a.get('suffix')]
    title = title.replace('Heating oil', ' · '.join([lead] + suffixes), 1)
    return title, body, any(a['high'] for a in alerts)


def last_notified(rows, min_change=MIN_CHANGE):
    """(date, price) of the last day before the latest that was notified.

    Replays the CSV: the first day is notified, then each day whose price
    moved at least `min_change` from the last notified price or from the day
    before (#88). Alerts aren't replayed, so a day notified only for an alert
    doesn't count; that only makes the next notification come a little sooner.
    """
    base = rows[0]
    for i in range(1, len(rows) - 1):
        if not moved_less(rows[i][1], base[1], rows[i - 1][1], min_change):
            base = rows[i]
    return base


def moved_less(price, base, yesterday, min_change):
    """True if `price` moved less than `min_change` from both `base` and
    `yesterday`, as the message shows it (rounded to 0.1%), so a day that
    reads "-1.0%" counts as a 1% move (#88)."""
    return all(round(abs(price - p) / p * 100, 1) < min_change * 100 for p in (base, yesterday))


def is_quiet(rows, min_change=MIN_CHANGE):
    """True if the latest price moved less than `min_change` since the last
    notified day and since the day before."""
    if len(rows) < 2:
        return False
    _, base = last_notified(rows, min_change)
    return moved_less(rows[-1][1], base, rows[-2][1], min_change)


def run_url():
    """Link to this GitHub Actions run, or None outside Actions."""
    server = os.environ.get('GITHUB_SERVER_URL')
    repo = os.environ.get('GITHUB_REPOSITORY')
    run_id = os.environ.get('GITHUB_RUN_ID')
    if not (server and repo and run_id):
        return None
    return f'{server}/{repo}/actions/runs/{run_id}'


def build_failure_message(day=None):
    """Return (title, body, tag, click) for a failed scrape (issue #38). If the
    run fell back to Playwright on `day`, add how that went (#91)."""
    url = run_url()
    body = "Today's prices may be missing. Tap to open the run's log."
    if not url:
        body = "Today's prices may be missing. Check the Run script workflow."
    note = fallback_note(day) if day else None
    if note:
        body = '\n'.join([body, note] + fallback_lines(day))
    return 'Heating oil scrape failed', body, 'warning', url


def send(title, body, tags, click=None, priority=None):
    # JSON publishing keeps the non-ASCII arrows out of HTTP headers.
    server = os.environ.get('NTFY_SERVER') or 'https://ntfy.sh'
    payload = {
        'topic': os.environ['NTFY_TOPIC'],
        'title': title,
        'message': body,
        'tags': [tags] if isinstance(tags, str) else tags,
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
        title, body, tag, click = build_failure_message(vermont_today())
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
    note = fallback_note(rows[-1][0])
    title, body, tags = with_fallback(title, body, [tag], note, fallback_lines(rows[-1][0]))
    # A reminder (still under target) doesn't break a quiet day; a high alert does.
    quiet = is_quiet(rows) and not high and not note and '--always' not in argv
    if '--dry-run' in argv:
        print(title)
        print(body)
        if 'warning' in tags:
            print('(warning tag: ntfy shows a warning sign before the title)')
        if high:
            print('(high priority)')
        if quiet:
            print('(quiet day: less than 1% change since the last notification and since yesterday, '
                  'so nothing would be sent)')
        return
    if quiet:
        print('Price moved less than 1% since the last notification and since yesterday; skipping')
        return
    if not os.environ.get('NTFY_TOPIC'):
        print('NTFY_TOPIC not set; skipping notification')
        return
    # 4 = high, as for the failure alert.
    send(title, body, tags, priority=4 if high else None)


if __name__ == '__main__':
    main(sys.argv[1:])
