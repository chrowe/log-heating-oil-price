"""Site data check (issue #93): open the built site in a browser and check
that each page loads its data and draws its charts.

`npm run build` only shows the site compiles. This catches an update that
breaks it in the browser, such as a Plot or d3 change that throws or draws
nothing, before a Dependabot PR auto-merges. The pages fetch their CSVs from
`main` on GitHub, as in production, so this needs the network.

Run it after building the site:
  cd of && npm ci && npm run build && cd ..
  uv run playwright install webkit
  uv run pytest --browser webkit test_site.py
"""
import functools
import threading
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SITE = Path(__file__).parent / 'of' / 'dist'

# Page path: the fewest charts it should draw. "At least", so adding a chart
# doesn't break the check.
PAGES = {
    '/': 1,         # Overview: price chart
    '/seasons': 2,  # season comparison, cheapest months
    '/market': 2,   # EIA comparison, dealers
}

# Plot charts on the page that drew at least one data mark. Axes, grid lines,
# tips, rules and text don't count: Plot draws those (the $0 rule, event
# labels) even with no price data.
COUNT_DRAWN_CHARTS = """() =>
  [...document.querySelectorAll('main svg[class^="plot-"]')].filter(svg =>
    [...svg.querySelectorAll('g[aria-label]')].some(g =>
      !/axis|grid|tip|rule|text/.test(g.getAttribute('aria-label')) &&
      g.querySelector('path, circle, rect, line'))).length
"""


# Harmless: browsers report this when resize() redraws a chart during a
# layout, and the page carries on. Anything else counts as an error.
BENIGN_ERRORS = ('ResizeObserver loop',)


class CleanUrlHandler(SimpleHTTPRequestHandler):
    """Serves /seasons from seasons.html, as Cloudflare Pages does."""

    def translate_path(self, path):
        fs_path = super().translate_path(path)
        if not Path(fs_path).exists() and Path(fs_path + '.html').is_file():
            return fs_path + '.html'
        return fs_path

    def log_message(self, *args):
        pass


@pytest.fixture(scope='module')
def site_url():
    if not (SITE / 'index.html').is_file():
        pytest.fail(f'No built site in {SITE}: run `npm run build` in of/ first')
    handler = functools.partial(CleanUrlHandler, directory=str(SITE))
    server = ThreadingHTTPServer(('127.0.0.1', 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f'http://127.0.0.1:{server.server_port}'
    server.shutdown()


@pytest.mark.parametrize('path, charts', PAGES.items())
def test_page_loads_data_and_draws_charts(page, site_url, path, charts):
    errors = []
    page.on('pageerror', lambda e: None if str(e).startswith(BENIGN_ERRORS) else errors.append(str(e)))
    page.goto(site_url + path)
    try:
        page.wait_for_function(f'({COUNT_DRAWN_CHARTS})() >= {charts}', timeout=30_000)
    except Exception:
        drawn = page.evaluate(COUNT_DRAWN_CHARTS)
        pytest.fail(f'{path} drew {drawn} of {charts} charts. Page errors: {errors}')
    # A cell that throws (e.g. a CSV that didn't load) shows an error box.
    cell_errors = page.locator('.observablehq--error').all_inner_texts()
    assert not cell_errors, f'{path} shows errors: {cell_errors}'
    assert not errors, f'{path} threw: {errors}'


# The combined chart on Overview (issue #86): hovering anywhere over it shows
# the HTML tooltip with a price or "no price" for every line that's on, and a
# range picked in the link or the Start box still draws the chart.
OVERVIEW_SVG = 'main .chart-card svg[class^="plot-"]'
TOOLTIP = 'main .chart-card .hover-tooltip'


def hover_across(page, steps=60):
    """Move the pointer across the chart, left to right and back, and return
    (x, tooltip text) for each stop where the tooltip was hidden or had no
    price in it."""
    box = page.locator(OVERVIEW_SVG).bounding_box()
    y = box['y'] + box['height'] * 0.4
    xs = [box['x'] + 45 + i * (box['width'] - 60) / steps for i in range(steps + 1)]
    bad = []
    for x in xs + xs[::-1]:
        page.mouse.move(x, y)
        tip = page.locator(TOOLTIP)
        text = '' if tip.get_attribute('hidden') is not None else tip.inner_text()
        if '$' not in text and 'no price' not in text:
            bad.append((round(x - box['x']), text))
    return bad


def diagnose(page):
    """What the chart and tooltip look like, for a failure message."""
    box = page.locator(OVERVIEW_SVG).bounding_box()
    x, y = box['x'] + box['width'] / 2, box['y'] + box['height'] * 0.4
    return str(box) + ' scrollY=' + str(page.evaluate('scrollY')) + ' ' + page.evaluate("""([x, y]) => {
      const el = document.elementFromPoint(x, y);
      const path = [];
      for (let e = el; e && path.length < 8; e = e.parentElement) path.push(e.tagName + '.' + (e.getAttribute('class') || ''));
      return path.join(' < ');
    }""", [x, y]) + ' ' + page.evaluate("""() => {
      const tips = [...document.querySelectorAll('.hover-tooltip')];
      const svgs = [...document.querySelectorAll('main .chart-card svg[class^="plot-"]')];
      return JSON.stringify({
        tips: tips.map(t => ({hidden: t.hidden, html: t.outerHTML.slice(0, 300), connected: t.isConnected})),
        svgs: svgs.map(s => ({w: s.getAttribute('width'), marks: [...s.querySelectorAll('g[aria-label]')].map(g => g.getAttribute('aria-label')), parent: s.parentElement.className})),
        search: location.search
      });
    }""")


def wait_for_overview(page, url):
    errors = []
    page.on('pageerror', lambda e: None if str(e).startswith(BENIGN_ERRORS) else errors.append(str(e)))
    page.set_viewport_size({'width': 1200, 'height': 900})
    page.goto(url)
    page.wait_for_function(f'({COUNT_DRAWN_CHARTS})() >= 1', timeout=30_000)
    return errors


@pytest.mark.parametrize('query', ['', '?start=2026-09-06', '?start=2026-10-19', '?start=2026-10-19&end=2026-10-20'])
def test_combined_chart_tooltip_everywhere(page, site_url, query):
    errors = wait_for_overview(page, site_url + '/' + query)
    bad = hover_across(page)
    cell_errors = page.locator('.observablehq--error').all_inner_texts()
    assert not cell_errors, f'shows errors: {cell_errors}'
    assert not errors, f'threw: {errors}'
    assert not bad, f'{len(bad)} stops with an empty or missing tooltip: {bad[:10]} {diagnose(page)}'


def test_combined_chart_start_box(page, site_url):
    """Picking Oct 19 in the Start box redraws the chart with its lines."""
    errors = wait_for_overview(page, site_url + '/')
    start = page.locator('main .range-controls input[type=date]').first
    start.fill('2026-10-19')
    start.dispatch_event('input')
    page.wait_for_function('location.search.includes("start=2026-10-19")', timeout=10_000)
    page.wait_for_timeout(500)
    assert page.evaluate(COUNT_DRAWN_CHARTS) >= 1, 'chart drew nothing after picking Oct 19'
    bad = hover_across(page)
    cell_errors = page.locator('.observablehq--error').all_inner_texts()
    assert not cell_errors, f'shows errors: {cell_errors}'
    assert not errors, f'threw: {errors}'
    assert not bad, f'{len(bad)} stops with an empty or missing tooltip: {bad[:10]}'
