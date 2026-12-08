"""Browser smoke test for the Playwright fallback (issue #93).

The fallback only runs on days the page JSON fails, so a Playwright update
that breaks it could go unnoticed until the day it's needed. This drives
`scrape_with_playwright` against fixtures/eastrise_page.html, served in place
of the Eastrise page, so it never touches the live site. It also checks that
both paths read the same rows from the same page.

Needs a browser: `uv run playwright install webkit`, then
`uv run pytest --browser webkit test_fallback.py`. PR checks run it in WebKit,
the browser run.yml's fallback uses.
"""
from pathlib import Path

import pytest

import search

FIXTURE = Path(__file__).parent / 'fixtures' / 'eastrise_page.html'
DAY = '2026-12-06'

EXPECTED = {
    '05048': [
        [DAY, '05048', 'Irving Oil', '150-299', 3.519],
        [DAY, '05048', 'Irving Oil', '300+', 3.459],
    ],
    '05602': [
        [DAY, '05602', 'Irving Oil', '150-299', 3.519],
        [DAY, '05602', 'Irving Oil', '300+', 3.459],
        [DAY, '05602', 'Energy Co-op of Vermont', '125+', 3.399],
    ],
}


@pytest.fixture
def eastrise(page):
    """A page whose requests for the Eastrise URL get the fixture, and any
    other request fails, so nothing reaches the network."""
    page.route('**/*', lambda route: route.abort())
    page.route(search.url, lambda route: route.fulfill(
        body=FIXTURE.read_text(), content_type='text/html; charset=utf-8'))
    return page


@pytest.mark.parametrize('zip_code', search.ZIP_CODES)
def test_playwright_reads_dealer_prices(eastrise, zip_code):
    timing = {}
    rows = search.scrape_with_playwright(eastrise, zip_code, DAY, timing)
    assert rows == EXPECTED[zip_code]
    assert 'search_wait' in timing
    search.check_scraped(rows, zip_code)


@pytest.mark.parametrize('zip_code', search.ZIP_CODES)
def test_json_path_reads_the_same_rows(zip_code):
    # Runs without a browser, but lives here because it checks the fixture.
    dealers = search.parse_dealers(FIXTURE.read_text())
    rows = [[DAY] + r for r in search.rows_for_zip(dealers, zip_code)]
    assert rows == EXPECTED[zip_code]
