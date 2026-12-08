#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Wed Jan  4 15:46:00 2023

@author: Chris.Rowe

Scrapes heating oil prices from the Eastrise fuel buying program, one pytest
test per zip code.

The page's HTML already holds every dealer's prices as JSON, so each run first
downloads the page and reads that (#50). If anything about the JSON looks
wrong, the run falls back to driving the page with Playwright. Each run adds a
line to data/scrape_log.csv saying which source was used. Each Playwright attempt
adds a line to data/fallback_log.csv with how long it took (#91).

Set SCRAPE_SOURCE to force one path:
  SCRAPE_SOURCE=json        JSON only; fail instead of falling back
  SCRAPE_SOURCE=playwright  skip the JSON step
"""

from playwright.sync_api import Page, expect
from datetime import date, datetime
from zoneinfo import ZoneInfo
from csv import reader, writer
import json
import os
import re
import time
import urllib.request
import pytest


url = 'https://www.eastrise.com/personal/fuel-buying-program/'
ZIP_CODES = ['05048', '05602']
DEALER_CSV = 'data/oil_prices_by_dealer.csv'
IRVING_CSV = 'data/irving_oil_prices.csv'
SCRAPE_LOG = 'data/scrape_log.csv'
FALLBACK_LOG = 'data/fallback_log.csv'
# The Search button sometimes takes longer than Playwright's 5-second default (#48).
SEARCH_WAIT_MS = 30_000
JSON_VAR = 'vsecuVheatDealers'
# Prices outside this range mean the JSON is wrong, not that oil is that price.
PRICE_RANGE = (1.0, 15.0)
DOWNLOAD_ATTEMPTS = 3
# Rows are dated by the dealers' local day, not the runner's UTC day (#14).
LOCAL_TZ = ZoneInfo('America/New_York')


def local_today(now: datetime | None = None) -> date:
    """Today's date in Vermont. Pass an aware `now` to fix the clock in tests."""
    return (now or datetime.now(LOCAL_TZ)).astimezone(LOCAL_TZ).date()


def parse_price(text):
    """The price in `text` as a float, or None if it has no number (#6).

    Dealers sometimes leave stray characters around a price, such as
    '3.3746&nbsp;' or '$3.37'. "Contact Bournes" and the like give None.
    """
    m = re.search(r'\d+(?:\.\d+)?', str(text))
    return float(m.group()) if m else None


def parse_pricing_row(cells):
    """(gallons, price) from one row of a dealer's pricing table, or None to skip it.

    Rows are skipped if they don't have exactly 3 cells (fuel, gallons, price),
    e.g. one merged "Call for price" cell (#16), aren't oil, or have no price.
    """
    if len(cells) != 3:
        return None
    fuel, gallons, price = [c.strip() for c in cells]
    if not fuel.lower().startswith('oil'):
        return None
    price = parse_price(price)
    if price is None:
        return None
    return gallons, price


class JsonError(Exception):
    """The JSON step failed; the message says why."""


@pytest.fixture(scope='session')
def today():
    """The date for every row and log line in this run (both paths)."""
    return local_today().isoformat()


def download_page():
    # Cloudflare rejects urllib's default User-Agent (error 1010).
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    for attempt in range(1, DOWNLOAD_ATTEMPTS + 1):
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                return resp.read().decode('utf-8', errors='replace')
        except Exception as e:
            if attempt == DOWNLOAD_ATTEMPTS:
                raise JsonError(f'download failed after {attempt} attempts: {e}')
            time.sleep(5 * attempt)


def parse_dealers(html, var=JSON_VAR):
    marker = f'var {var} = '
    start = html.find(marker)
    if start == -1:
        raise JsonError(f'variable {var} not found')
    try:
        dealers, _ = json.JSONDecoder().raw_decode(html, start + len(marker))
    except json.JSONDecodeError as e:
        raise JsonError(f'JSON did not parse: {e}')
    if not isinstance(dealers, list):
        raise JsonError(f'{var} is not a list')
    return dealers


def rows_for_zip(dealers, zip_code):
    """[zip, dealer, gallons, price] rows, matching what the Playwright path keeps."""
    rows = []
    for dealer in dealers:
        for fuel in dealer.get('fuel_data') or []:
            # ZIP+4 entries such as 05602-3541 count for 05602.
            zips = {z.split('-')[0].strip() for z in fuel.get('zip_codes_serviced') or []}
            if zip_code not in zips:
                continue
            for p in fuel.get('prices') or []:
                # The label is what the page shows in the fuel column, which
                # the Playwright path filters on.
                if not str(p.get('fuel_type_label', '')).strip().lower().startswith('oil'):
                    continue
                price = parse_price(p.get('vheat_price'))
                if price is None:
                    # e.g. "Contact Bournes"
                    continue
                rows.append([zip_code, dealer['name'].strip(), p['gallons'].strip(), price])
    return rows


def check_rows(rows_by_zip):
    for zip_code, rows in rows_by_zip.items():
        if not rows:
            raise JsonError(f'no oil prices for {zip_code}')
        for _, dealer, _, price in rows:
            if not PRICE_RANGE[0] <= price <= PRICE_RANGE[1]:
                raise JsonError(f'{dealer} price {price} for {zip_code} is outside {PRICE_RANGE}')
    if not any(r[1] == 'Irving Oil' for r in rows_by_zip[ZIP_CODES[0]]):
        raise JsonError(f'Irving Oil not listed for {ZIP_CODES[0]}')


def json_rows():
    """{zip: rows} for every zip in ZIP_CODES, or raise JsonError."""
    dealers = parse_dealers(download_page())
    try:
        rows_by_zip = {z: rows_for_zip(dealers, z) for z in ZIP_CODES}
    except (AttributeError, KeyError, TypeError) as e:
        raise JsonError(f'unexpected dealer data: {e!r}')
    check_rows(rows_by_zip)
    return rows_by_zip


def save_rows(path, new_rows, replace, key):
    """Write `new_rows` to the CSV at `path` so each day has one set of rows (#15).

    Existing rows for which `replace(row)` is true are dropped first, so a second
    run on the same day replaces that day's rows instead of adding more. Then
    rows with the same `key(row)` are collapsed to the last one written, which
    also cleans up duplicates left by older runs, and rows are put in date order.
    Values from the file are kept as written (e.g. "2.5600" stays as is).
    """
    with open(path, newline='') as f:
        header, *rows = list(reader(f))
    rows = [r for r in rows if r and not replace(r)]
    rows += [[str(v) for v in r] for r in new_rows]
    latest = {}
    for r in rows:
        latest.pop(key(r), None)  # re-insert, so the last one written wins
        latest[key(r)] = r
    rows = sorted(latest.values(), key=lambda r: r[0])  # stable: same-day order kept
    tmp = f'{path}.tmp'
    with open(tmp, 'w', newline='') as f:
        writer(f).writerows([header] + rows)
    os.replace(tmp, path)


def save_dealer_rows(rows, day, zip_code, path=DEALER_CSV):
    """Replace this zip code's rows for `day` in the dealer CSV."""
    save_rows(path, rows,
              replace=lambda r: r[0] == day and r[1] == zip_code,
              key=lambda r: tuple(r[:4]))  # date, zip, dealer, gallons


def save_irving_price(day, price, path=IRVING_CSV):
    """Replace the Irving price for `day`."""
    save_rows(path, [[day, price]],
              replace=lambda r: r[0] == day,
              key=lambda r: r[0])


def log_source(day, source, detail=''):
    os.makedirs(os.path.dirname(SCRAPE_LOG) or '.', exist_ok=True)
    new = not os.path.exists(SCRAPE_LOG)
    with open(SCRAPE_LOG, 'a', newline='') as f:
        w = writer(f)
        if new:
            w.writerow(['date', 'source', 'detail'])
        w.writerow([day, source, detail])


@pytest.fixture(scope='session')
def json_prices(today, pytestconfig):
    """Run the JSON step once per run. Returns {zip: rows}, or None to fall back."""
    forced = os.environ.get('SCRAPE_SOURCE', '').strip().lower()
    if forced == 'playwright':
        log_source(today, 'playwright', 'forced by SCRAPE_SOURCE')
        return None
    try:
        rows_by_zip = json_rows()
    except JsonError as e:
        if forced == 'json':
            pytest.fail(f'JSON step failed: {e}')
        log_source(today, 'playwright', f'JSON: {e}')
        # pytest captures output, which would hide the warning from Actions.
        capture = pytestconfig.pluginmanager.getplugin('capturemanager')
        with capture.global_and_fixture_disabled():
            # Start a new line: pytest has already printed "search.py " on this one,
            # and Actions only reads ::warning:: at the start of a line.
            print(f'\n::warning::Falling back to Playwright (JSON: {e})', flush=True)
        return None
    log_source(today, 'json')
    return rows_by_zip


# Attempts so far per zip code in this pytest session, so a --reruns retry is
# logged as attempt 2 (#91).
_attempts = {}


def next_attempt(zip_code):
    _attempts[zip_code] = _attempts.get(zip_code, 0) + 1
    return _attempts[zip_code]


def attempt_result(error, timing):
    """Short text for data/fallback_log.csv: ok, search timeout, or the error's first line."""
    if error is None:
        return 'ok'
    if 'loaded' in timing and 'search_wait' not in timing:
        return 'search timeout'
    first = (str(error).strip().splitlines() or [type(error).__name__])[0]
    return first[:100]


def log_fallback(day, zip_code, attempt, result, search_wait, total, path=FALLBACK_LOG):
    """One line per Playwright attempt (#91). Times in seconds; search_wait is
    blank when the Search button never got ready."""
    os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
    new = not os.path.exists(path)
    with open(path, 'a', newline='') as f:
        w = writer(f)
        if new:
            w.writerow(['date', 'zip', 'attempt', 'result', 'search_wait_s', 'total_s'])
        w.writerow([day, zip_code, attempt, result,
                    '' if search_wait is None else f'{search_wait:.1f}', f'{total:.1f}'])


def scrape_with_playwright(page: Page, zip_code, today, timing=None):
    """Scrape one zip code by driving the page. Fills `timing['search_wait']`
    with the seconds from the start until the Search button was ready (#48)."""
    timing = {} if timing is None else timing
    start = time.monotonic()
    page.goto(url)
    timing['loaded'] = time.monotonic() - start

    # Fails early if the Eastrise page layout changes. The page sometimes takes
    # longer than Playwright's 5-second default to load (#48), so wait longer here.
    search_button = page.get_by_role("main", name="Main site content").get_by_role("button", name="Search")
    expect(search_button).to_have_attribute("type", "submit", timeout=SEARCH_WAIT_MS)
    timing['search_wait'] = time.monotonic() - start

    page.get_by_label("Zip Code").fill(zip_code)

    page.get_by_role("group", name="Fuel Type(s)").get_by_text("oil").click()

    search_button.click()

    dealers = page.locator("#vheat-find-a-dealer-root div.co-dealer")
    expect(dealers.first).to_be_visible()

    rows = []
    for dealer in dealers.all():
        name = dealer.locator("h3.co-dealer--name").inner_text().strip()
        for tr in dealer.locator("div.co-dealer--pricing tbody tr").all():
            parsed = parse_pricing_row(tr.locator("td").all_inner_texts())
            if parsed is None:
                continue
            gallons, price = parsed
            rows.append([today, zip_code, name, gallons, price])
    return rows


def check_scraped(rows, zip_code):
    """Check before writing anything, so a failed test that gets rerun
    (--reruns in run.yml) doesn't leave half-written rows behind. Returns the
    Irving rows for the home zip code."""
    print(rows)
    assert rows, f"no oil prices found for {zip_code}"
    if zip_code == ZIP_CODES[0]:
        irving = [r for r in rows if r[2] == 'Irving Oil']
        assert irving, "Irving Oil not listed"
        return irving
    return None


@pytest.mark.parametrize('zip_code', ZIP_CODES)
def test_scrape_prices(request, json_prices, today, zip_code):
    if json_prices is not None:
        rows = [[today] + r for r in json_prices[zip_code]]
        irving = check_scraped(rows, zip_code)
    else:
        # Only start a browser when falling back.
        page = request.getfixturevalue('page')
        attempt = next_attempt(zip_code)
        timing = {}
        start = time.monotonic()
        try:
            rows = scrape_with_playwright(page, zip_code, today, timing)
            irving = check_scraped(rows, zip_code)
        except Exception as e:
            log_fallback(today, zip_code, attempt, attempt_result(e, timing),
                         timing.get('search_wait'), time.monotonic() - start)
            raise
        log_fallback(today, zip_code, attempt, 'ok',
                     timing.get('search_wait'), time.monotonic() - start)

    # A second run on the same day replaces that day's rows (#15).
    save_dealer_rows(rows, today, zip_code)

    # Keep the original Irving series (home zip code) going
    if zip_code == ZIP_CODES[0]:
        save_irving_price(today, irving[0][4])
