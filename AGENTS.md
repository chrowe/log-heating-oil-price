# AGENTS.md

Notes for AI coding agents working in this repo. See README.md for what the project does.

## What this is for

A personal tool for buying heating oil at the best price. Every day it scrapes dealer prices from the Eastrise fuel buying program, shows the history on a website, and sends a phone notification with the price and how it has changed.

- **Main decision: when to buy oil for my house** (zip 05048, currently from Irving) to get the cheapest price.
- **Second decision: which dealer to use.** My partner lives in 05602 and uses a different dealer, not Irving. That's why the scraper records every dealer in both zip codes: so each of us can compare our options, and compare the two areas.
- **Users:** just me and my partner.
- **Also for fun:** I like knowing the numbers and playing with the data, and the project is a way to learn new tools (it started as a way to learn Python, and the site moved to Observable Framework partly to try it out).

## How I like to work

- **Act like a product manager, not an order-taker.** My requests are often brief. Before building:
  - Work out what I'm trying to achieve and why, given what this app is for.
  - If my intent isn't clear, ask me questions. Don't guess.
  - If there's a better or simpler way to meet the need than what I asked for, suggest it, and explain the trade-off. Don't treat my request as the spec.
- **Use existing tools first.** Before building something, check for an open source tool that already does it and suggest that. I'd rather contribute to an existing project than start a new one.
- **Ask before outward-facing actions I didn't request**, such as closing issues, commenting, or merging. Once I say yes, do it without asking again.
- **In chat, link issues and PRs with their titles.** Write [#41 Roadmap: order of work](https://github.com/chrowe/log-heating-oil-price/issues/41), not a bare "#41". On GitHub, a bare `#41` is fine, because GitHub links it and shows a preview on hover.
- **Check the roadmap for priorities.** [issue #41](https://github.com/chrowe/log-heating-oil-price/issues/41) sets the order of work. Fetch the current list of open issues before suggesting new ones, since issues are often added between sessions.
- **Every PR starts from an issue.** When I ask for a change, don't go straight to a PR. First look for an open issue that covers the work.
  - If there is one, check it says what will be done and has a "Done when" section whose items can each be checked. Suggest updates if it doesn't.
  - If there isn't one, recommend creating one, with a draft I can approve, before writing code.
  - The PR then links the issue ("Closes #N" or "Part of #N").

## Keeping GitHub records accurate

I want issues and PRs to say exactly what happened.

- **Closing keywords only when true.** Put "Closes #N" in a PR description only if merging that PR fully resolves #N and #N is still open. If it does part of the work, write "Part of #N". If the issue is already closed, just link it.
- **Keywords only work in two places**: a PR description when the PR is merged into `main`, and commit messages that land on `main`. Comments never close issues, and editing a merged PR's description doesn't either. If a merged PR finished an issue but didn't reference it, close the issue by hand with a comment that links the PR(s).
- **Say whether a number is a PR or an issue.** In repo files like this one, write `PR #N` or `issue #N`, not a bare `#N`. GitHub numbers issues and PRs from one sequence, so a bare number doesn't say which it is.
- **Reference related issues.** Besides the issue a PR is for, link other open issues the change touches.
- **Close superseded PRs** with a short comment saying what replaced them.
- **Update descriptions when things change.** If a PR's scope changes, or an issue item is done or no longer applies, edit the description so it stays accurate.
- **Issue style:** short sections (Problem or Why, Fix or Idea, Done when), checklists for multi-part work, and links to the related issues. "Done when" is required, and each item must say how to check it. For example, "With a CSV whose last row is old, the site shows the banner", not "Stale data is handled". Don't add a separate "How to test" section. Generic checks are in "Checks before pushing" below.

## Issue status

Use GitHub's issue statuses ([announcement](https://github.blog/changelog/2026-11-23-issue-statuses-and-repository-boards-are-in-public-preview/)) to show where each issue is:

| Status | When |
|---|---|
| Backlog | New issues and ideas we haven't decided to do |
| Todo | Chosen at a planning check-in (a comment on issue #41) and added to that batch's milestone, named "Batch N" (e.g. Batch 1). See "How we pick what's next" in issue #41 |
| In progress | Work has started: a draft PR is open |
| In review | The PR is ready for review |
| Done | The PR is merged |
| Not planned | We decided not to do it. Close with reason "not planned" and a comment saying why |
| Duplicate | Another issue covers it. Close with reason "duplicate" and link the other issue |

- **Let GitHub's automation do the moves where it can.** Linking a draft PR to an issue moves it to In progress, and marking the PR ready for review (or linking an open PR) moves it to In review. So open PRs as drafts while working, and mark them ready when the work and checks are done.
- **"Part of #N" doesn't link a PR to the issue**, so it won't move the status. For partial work, set the status by hand or link the PR from the issue's Development sidebar.
- **If a status didn't change as expected, or your tools can't set it, say so** and ask me to set it, rather than leaving it wrong.

## Repo layout

- `search.py`: scraper, run as a pytest test (`test_scrape_prices`), one run per zip code. Source: https://www.eastrise.com/personal/fuel-buying-program/ (Eastrise was formerly VSECU).
  - JSON first (#50): it downloads the page once with `urllib` and parses the dealer JSON the page embeds (`var vsecuVheatDealers = [...]`). It checks the result (every zip has oil prices, Irving is listed for 05048, prices are $1–$15) before trusting it.
  - Playwright fallback: if the JSON step fails, the run drives the page with Playwright as before, prints a `::warning::` with the reason, and `notify.py` makes that day's notification stand out (issue #91, see `notify.py` below).
  - Each Playwright attempt (a `--reruns` retry is the next attempt) adds a line to `fallback_log.csv` (`date,zip,attempt,result,search_wait_s,total_s`): `result` is `ok`, `search timeout` (the page loaded but the Search button wasn't ready within 30 s, issue #48) or the error's first line; `search_wait_s` is the seconds until the Search button was ready (blank if it never was).
  - `SCRAPE_SOURCE=json` or `SCRAPE_SOURCE=playwright` forces one path, e.g. to compare them.
- `irving_oil_prices.csv`, `oil_prices_by_dealer.csv`, `scrape_log.csv`, `fallback_log.csv`: data. GitHub Actions (`.github/workflows/run.yml`) appends to these and commits to `main` daily. `scrape_log.csv` has one line per run (`date,source,detail`): whether prices came from `json` or `playwright` and, for a fallback, why. Don't edit them by hand, and branch from the latest `main` to avoid CSV conflicts.
- `scheduler/`: a Cloudflare Worker whose Cron Trigger starts `run.yml` with `workflow_dispatch` at 19:04 UTC (issue #51), because GitHub's `schedule` runs hours late. The `schedule` in `run.yml` is only a backup, set after the Worker's time, and it always scrapes but only sends a notification if the Irving price in the CSV changed. A backup that GitHub starts on a later Eastern date than its 19:34 UTC slot is skipped entirely by `run.yml`'s `late-check` job (`late_backup.py`, issue #87); tests in `test_late_backup.py`. The Worker is deployed by hand with `npx wrangler deploy` (not on push) and uses a fine-grained token, Actions read/write on this repo only, stored as the `GITHUB_TOKEN` Worker secret. Agents don't create or handle that token. Test with `node scheduler/test.mjs`.
- `eia.py` (issue #36): saves EIA's weekly residential heating oil prices for Vermont and New England to `eia_heating_oil.csv` (`date,area,price`). It reads EIA's bulk download (`https://api.eia.gov/bulk/PET.zip`, no API key), keeps two SHOPP series (back to 1990) (`W_EPD2F_PRS_SVT_DPG`, `W_EPD2F_PRS_R1X_DPG`) and rewrites the whole CSV, so revisions are picked up. Weekly prices exist only October to March. `.github/workflows/eia.yml` runs it on Thursdays (EIA publishes Wednesdays) in run.yml's concurrency group, and on PRs that change it (no commit). Standard library only. Tests in `test_eia.py`. Cloud sessions can't reach eia.gov, so check changes with the PR's workflow run.
- EIA comparison (issue #36): the Market page reads `eia_heating_oil.csv` with `loadEia()` (an empty list until the CSV exists) and draws Irving's daily price against EIA's weekly Vermont and New England averages as step lines, broken over the summer when EIA doesn't survey weekly (`withGaps` in `of/docs/eia.js`). Two cards compare EIA's latest week with Irving's price that day or the closest earlier day within a week (`savings`). The chart zooms on its own. Tests in `of/tests/eia.test.js`.
- `notify.py`: daily ntfy phone notification. Alerts (issue #5): on a new 30-day low (headlined with the real span, e.g. "Lowest since Jul 15", or "Lowest price on record"), the day the price crosses below `TARGET_PRICE` (an Actions repository variable, passed in by `run.yml` and `notify.yml`; unset means no target alert), or when the cheapest dealer in either zip changes from the previous day with prices, the title starts with the alert, a line is added above the changes, and it's sent at high priority. Days still under the target get a reminder line at normal priority. Both zips are watched because Irving is the only dealer listed for 05048. Quiet days: no notification when the price moved less than 1% (`MIN_CHANGE`) since the last notified day, unless there's an alert or a Playwright fallback note. On a fallback day (issue #91) the notification gets ntfy's `warning` tag (a warning sign before the title), "Fallback scrape" replaces "Heating oil" in the title unless a price alert leads it, and the body starts with the fallback reason and one line per zip from `fallback_log.csv` (time, Search button wait, flagged when over the old 5 s limit, and each retry). Only the day's last run counts: a new run starts again at attempt 1. The last notified day comes from replaying the CSV (`last_notified`), so no state is stored, and a slow drift still gets through. `--always` sends anyway; `notify.yml`'s test sends use it. `notify.py --failure` sends a high-priority alert instead; `run.yml`'s last step runs it when the job fails (issue #38); if that day's run fell back to Playwright, it adds the same per-zip lines. `.github/workflows/notify.yml` sends a real notification on PRs that change it.
- Stale-data warning (issue #38): `of/docs/stale.js` works out how old the latest price is in Vermont's day, and the page shows a warning when it's 2 or more days old. Tests: `cd of && node --test`.
- Percentile card (issue #32): `of/docs/percentile.js` works out the share of days that cost more than the latest price, over the last 90 days (the big number) and the last 365 days. A window of N days is the latest date and the N - 1 before it. One row per date, full-precision prices. Tests: `cd of && node --test`.
- 30-day average and min–max band (issue #33): `of/docs/average.js` adds a blank row for every day with no price, so Plot's window transform (`k: 30`, `anchor: "end"`, `strict: false`) averages over 30 days, not 30 rows. Each day uses itself and the 29 before it. The chart works out the windows on data from 29 days before the range's start, draws only from the start on (`Plot.filter` after the window), and sets the x domain to the chart's date range (issue #26). Tests in `of/tests/average.test.js`.
- Dealer comparison (issue #30): `of/docs/dealers.js` merges `oil_prices_by_dealer.csv` into one series per dealer (Irving once, unless its price ever differs by zip), adds gaps for days a dealer had no price, and picks the latest day's cheapest dealer. Quotes are compared as they are, with the gallons shown, because Energy Co-op quotes for 125 gallons and the others for 300. Tests in `of/tests/dealers.test.js`.
- Event labels (issue #35): `of/docs/data/events.csv` (`date,label`) is a hand-kept list of major events. `of/docs/events.js` parses it (UTC dates, bad rows skipped) and keeps the events inside the chart's date range. The price chart draws each as a dashed rule with its label at the top (Plot's static annotation pattern), every other label a row lower so close events don't overlap, so keep labels short. Events are only for things that moved prices, not name changes. Tests in `of/tests/events.test.js` also check every row of the CSV.
- Chart date range (issue #26): the price chart shows a range `{start, end}` held in one `Mutable` cell in `of/docs/index.md`. Dragging on the chart (d3's `brushX` on Plot's SVG, pixels to dates with `plot.scale("x").invert`) zooms to the selection; the Start and End inputs and the 1M / 3M / 1Y / All buttons (All is the reset) set it too. It is shared as `?start=YYYY-MM-DD&end=YYYY-MM-DD` (updated with `history.replaceState`) and saved in `localStorage`. On load the URL wins, then the saved range, then all the data. An end that matches the data's first or latest date is left out of the URL and saved range, so a range running to the latest price keeps up with new days. The price chart and its event labels follow the range; the cards and table don't. `addZoom` in `of/docs/components/zoom.js` puts the brush on any Plot chart: a drag zooms and a double-click or double-tap (two clicks through the brush within 400 ms) resets. While zoomed, each chart shows "Showing <start> – <end>" and a Reset zoom button, and the preset matching the range is highlighted (`activePreset`). The season comparison chart (Seasons page) and the dealer chart (Market page) each zoom on their own, and their zoom isn't saved or put in the URL. The rules (parsing, clamping, presets, which source wins) are in `of/docs/range.js`, tested in `of/tests/range.test.js`.
- Cheapest months (issue #34): `of/docs/months.js` shows each day's price relative to its heating season's average (July 1 to June 30, named by the year it starts, in UTC), so the 2022 and 2026 spikes don't swamp the pattern. It uses only complete seasons with at least 30 priced days, so the season still under way is left out until June 30. The Seasons page draws it as a box plot by month, in July to June order. Tests in `of/tests/months.test.js`. `monthSummary` gives each month's median, middle half and full range (the chart's tooltip) and the cheapest month for a small card in the Overview's top row; a key under the chart explains the box plot's parts.
- Season comparison (issue #31): `of/docs/seasons.js` labels each day with its heating season (July 1 to June 30, e.g. "2025–26") and maps it onto a fixed July 2003–June 2004 axis (2004 is a leap year, so February 29 fits) so every season shares month labels. Past seasons with fewer than 30 priced days are left out (before 2022–23); the current season is always shown. `sameDayLastSeason` compares the latest price with the same date a year earlier, or the closest earlier day within a week; it is shown as a "Same day last season" card at the top of the page. Tests in `of/tests/seasons.test.js`.
- `.github/workflows/claude-code-review.yml`: Claude reviews every non-draft PR from a branch in this repo and posts inline comments. It skips PRs from forks and from Dependabot, which don't get the repo secret below. Treat its findings like any other review: fix them or reply explaining why not. It also skips PRs that change `claude-code-review.yml` itself, because the action only runs when that file matches `main`. If your PR edits it, tell Chris in the PR description and in chat that it needs a manual review. `.github/workflows/claude.yml` answers `@claude` mentions in issues and PRs. Both use the `CLAUDE_CODE_OAUTH_TOKEN` repo secret (issue #44).
- Pages (issue #40): the site has three pages, linked from a menu at the top of every page (the `header` function in `of/observablehq.config.ts`, which highlights the current page; the sidebar is off). `pages` there only sets the order of the previous / next links. **Overview** (`of/docs/index.md`) has the cards, the price chart and the table. **Seasons** (`of/docs/seasons.md`) has the season comparison and cheapest months charts. **Market** (`of/docs/market.md`) has the EIA comparison (issue #36) and the dealer chart. Each page loads its data with `loadPrices()` / `loadDealers()` from `of/docs/components/data.js` (fetched from `main` on page load), puts zoom on its charts with `of/docs/components/zoom.js`, and links the shared styles in `of/docs/components/style.css`. Styles only one page uses stay in that page's `<style>`.
- `of/`: the website, an Observable Framework project. Cloudflare Pages builds it from `of/` (only changes under `of/` trigger a build).
  - Production: https://log-heating-oil-price.pages.dev/
  - Every branch gets a preview at `https://<branch-name-with-slashes-as-dashes>.log-heating-oil-price.pages.dev/`.
  - The page loads its data from the CSV on `main` (raw.githubusercontent.com), so previews always show `main`'s data.
- The old Panel/Pyodide site and GitHub Pages hosting are gone (PR #28). Don't bring them back.
- `run.yml` installs webkit only when it's needed (issue #56). It first runs the scrape with `SCRAPE_SOURCE=json`, which needs no browser. Only if that step fails does it install webkit, reset the data CSVs, and run the normal scrape, which tries the JSON again and falls back to Playwright, logging why. So the `scrape_log.csv` reason comes from that second JSON attempt. Running "Run script" by hand with **Skip the JSON step** ticked (the `fallback` input) scrapes with Playwright only (`SCRAPE_SOURCE=playwright`), to check the fallback and its notification on a day the JSON works; it saves the day's prices like any run.
- `run.yml` and `pr-checks.yml` pin the uv version (`version:` input of `setup-uv`). Dependabot bumps the action but not that input, so update both by hand together (issue #20).

## Tooling

- Python: [uv](https://docs.astral.sh/uv/) (`pyproject.toml`, `uv.lock`). Run `uv sync`. The Python version comes from `requires-python` in `pyproject.toml` (3.13.x). Don't add a root `.python-version`: Cloudflare Pages sees it and compiles Python on every site build (issue #23).
- Website: npm with `package-lock.json`. In `of/`, run `npm ci`, not `npm install`.

## Checks before pushing

- Python changes: `uv lock --check` and `uv run pytest --collect-only -q search.py`. A real scrape hits the live site, so only run it when the scraper changes. The JSON path needs no browser; testing the fallback (`SCRAPE_SOURCE=playwright`) needs `playwright install webkit`.
- Notifier changes: `python3 notify.py --dry-run`.
- Website changes: `cd of && npm ci && npm run build && node --test`, with no warnings. Then check the Cloudflare preview for the PR.
