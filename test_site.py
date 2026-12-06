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
