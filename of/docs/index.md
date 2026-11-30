---
title: Overview
---

<link rel="stylesheet" href="./components/style.css">

<style>

.hero {
  display: flex;
  flex-direction: column;
  align-items: center;
  font-family: var(--sans-serif);
  margin: 4rem 0 8rem;
  text-wrap: balance;
  text-align: center;
}

.hero h1 {
  margin: 2rem 0;
  max-width: none;
  font-size: 14vw;
  font-weight: 900;
  line-height: 1;
  background: linear-gradient(30deg, var(--theme-foreground-focus), currentColor);
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  background-clip: text;
}

.hero h2 {
  margin: 0;
  max-width: 34em;
  font-size: 20px;
  font-style: initial;
  font-weight: 500;
  line-height: 1.5;
  color: var(--theme-foreground-muted);
}

@media (min-width: 640px) {
  .hero h1 {
    font-size: 90px;
  }
}

.range-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
}

/* Keep each date's label beside its field, and the inputs and buttons on
   one row where they fit, so the chart keeps its room on a phone. */
.range-controls form {
  width: auto;
  flex-wrap: nowrap;
  margin: 0;
}

.range-controls form > label {
  width: auto;
  margin-right: 0.5em;
}

/* The preset that matches the chart's range looks pressed. */
.range-controls button.active {
  background: var(--theme-foreground-focus);
  border-color: var(--theme-foreground-focus);
  color: var(--theme-background);
}

/* Controls on the left, "Showing ... Reset zoom" on the right. */
.range-bar {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 0.5rem 1rem;
}

.stale-warning {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  border: 1px solid var(--theme-red);
  background: color-mix(in srgb, var(--theme-red) 12%, transparent);
  font-weight: 600;
}

</style>

<div class="hero">
  <h1>Eastrise Oil Price</h1>
  <h2>This is a log of the price of Irving Oil from Eastrise (formerly VSECU)</h2>
  <a href="https://www.eastrise.com/personal/fuel-buying-program/" target="_blank">Source<span style="display: inline-block; margin-left: 0.25rem;">↗︎</span></a>
</div>

${staleWarning}

<div class="grid grid-cols-4">
  <div class="card">
    <h2>Current price <small>(${ageLabel(priceAge)})</small></h2>
    <p><span class="big">${formatPrice(currentPriceRow.price)}</span> on ${formatDate(currentPriceRow.date)}</p>
  </div>
  ${lastSeasonCard}
  ${percentileCard}
  <div class="card">
    <h2>Lowest price ever</h2>
    <p><span class="big">${formatPrice(minPriceRow.price)}</span> on ${formatDate(minPriceRow.date)}</p>
  </div>
  ${cheapestMonthCard}
  ${dealerCard}
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
  <div class="card"><div class="range-bar">${rangeControls}${zoomStatus(chartRange, fullRange, resetRange, formatLongDay)}</div>${
    resize((width) => addZoom(Plot.plot({
      title: "Irving heating oil",
      subtitle: "Daily price (thin line), 30-day average (thick line) and 30-day min–max (shaded). Dashed lines mark major events.",
      width,
      // Set the x range from the chosen range: the average and band need the
      // 29 days before the start, which shouldn't widen the chart.
      x: {domain: [chartRange.start, chartRange.end]},
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      marks: [
        Plot.ruleY([0]),
        Plot.areaY(chartDays, Plot.filter(isShown, Plot.map(
          {y1: Plot.window(trailing30("min")), y2: Plot.window(trailing30("max"))},
          {x: "date", y1: "price", y2: "price", fill: "var(--theme-foreground-focus)", fillOpacity: 0.15}
        ))),
        Plot.lineY(filteredOil, {x: "date", y: "price", sort: "date", stroke: "var(--theme-foreground-focus)", strokeWidth: 1, tip: {format: {y: formatPrice}}}),
        Plot.lineY(chartDays, Plot.filter(isShown, Plot.windowY(trailing30("mean"), {x: "date", y: "price", strokeWidth: 2.5}))),
        // Events (issue #35): a dashed rule on the day, labelled at the top,
        // as in Plot's static annotations examples. Labels in the right half
        // of the chart go on the left of their rule, so they don't run off the
        // edge. Every other label sits lower, so neighbouring events (Feb and
        // Oct 2022) don't overlap on a phone. The halo in the card's colour
        // keeps the text readable.
        Plot.ruleX(shownEvents, {x: "date", stroke: "var(--theme-foreground-muted)", strokeDasharray: "4,3"}),
        ...[false, true].flatMap(right => [0, 1].map(row => Plot.text(shownEvents, {
          filter: d => inRightHalf(d) === right && eventRow(d) === row,
          ...eventLabel, textAnchor: right ? "end" : "start", dx: right ? -4 : 4, dy: 2 + row * 40
        })))
      ]
    }), zoomMainRange, resetRange))
  }${zoomHint()}</div>
  <div class="card">${
    resize((width) => Inputs.table(oil, {sort: "date", reverse: true, format: {date: formatDate, price: formatPrice}})
    )
  }</div>
</div>

<p class="page-intro">More charts: <a href="./seasons">Seasons</a> compares this season with past ones and shows which months are cheapest; <a href="./market">Market</a> compares Irving with EIA's Vermont and New England averages and shows every dealer's price.</p>

```js
// Dates are UTC midnight (see components/data.js); format them in UTC too,
// so they don't show up a day early in US time zones.
import {loadDealers, loadPrices} from "./components/data.js";
import {addZoom, formatLongDay, zoomHint, zoomStatus} from "./components/zoom.js";

const formatDate = d3.utcFormat("%Y-%m-%d");

// Keep full precision in the data (the CSV stores 4 decimals) and round only
// for display, so "$5.10" doesn't show as "$5.1" (issue #18).
const formatPrice = d3.format("$.2f");

const oil = await loadPrices();

// Don't rely on the CSV being in date order: pick rows by date and price.
const firstDate = d3.min(oil, d => d.date);
const currentPriceRow = d3.greatest(oil, d => d.date);
// On a tie for the lowest price, show the earliest day it happened.
const minPriceRow = d3.least(oil, (a, b) => a.price - b.price || a.date - b.date);
```

```js
// Warn when the scraper has stopped adding prices (issue #38).
import {ageLabel, daysOld, isStale} from "./stale.js";

const latestDate = d3.max(oil, d => d.date);
const priceAge = daysOld(latestDate);
const staleWarning = isStale(priceAge)
  ? html`<p class="stale-warning">⚠️ No new price since ${formatDate(latestDate)}. The scraper may be failing.</p>`
  : "";
```

```js
// Today's cheapest dealer, from both zip codes (issue #30). The dealer chart
// is on the Market page.
import {cheapestToday, dealerSeries, shortGallons} from "./dealers.js";

const dealerToday = cheapestToday(dealerSeries(await loadDealers()));

// Quoted prices are compared as they are, with the gallons beside each one,
// since Energy Co-op quotes for 125 gallons and the others for 300.
const dealerCard = dealerToday === null ? "" : html`<div class="card grid-colspan-2">
  <h2>Cheapest dealer <small>(${ageLabel(daysOld(dealerToday.date))})</small></h2>
  <p><span class="big">${formatPrice(dealerToday.cheapest.price)}</span> ${dealerToday.cheapest.label} · ${shortGallons(dealerToday.cheapest.gallons)}</p>
  ${dealerToday.irvingComparison ? html`<p>${dealerToday.irvingComparison}.</p>` : ""}
  <ul class="dealer-quotes">${dealerToday.quotes.map(d => html`<li><span>${d.label}</span><span>${formatPrice(d.price)} · ${shortGallons(d.gallons)}</span></li>`)}</ul>
</div>`;
```

```js
// How the latest price compares with recent days (issue #32). The big number
// is the share of the last 90 days that cost more, so a higher number means a
// better deal. The second line is the same over the last 365 days.
import {formatShare, shareHigher} from "./percentile.js";

const last90 = shareHigher(oil, 90);
const last365 = shareHigher(oil, 365);
const percentileCard = last90 === null ? "" : html`<div class="card">
  <h2>How it compares</h2>
  <p><span class="big">${formatShare(last90.share)}</span> of the last 90 days cost more than ${formatPrice(last90.latest.price)}</p>
  <p>${formatShare(last365.share)} of the last 365 days cost more</p>
</div>`;
```

```js
// The price chart's date range (issue #26), {start, end}, kept here and
// nowhere else. On load it comes from the link (?start=&end=), then the range
// saved in this browser, then all the data; the rules are in range.js. Only
// this cell can assign chartRange.value, so the brush, inputs and buttons
// call setRange. Other cells see chartRange as the current {start, end}.
import {activePreset, brushToRange, initialRange, presetRange, presets, sameRange, searchWithRange, validRange} from "./range.js";

const fullRange = {start: firstDate, end: currentPriceRow.date};
const savedRangeKey = "chartRange";

// localStorage can throw (blocked in some private windows); then there's
// just no saved range. It's read as window.localStorage so Framework doesn't
// make it a cell input, which would throw before the try.
function readSavedRange() {
  try { return window.localStorage.getItem(savedRangeKey); } catch { return null; }
}

const chartRange = Mutable(initialRange(location.search, readSavedRange(), fullRange).range);

// Ignore ranges that aren't usable (see validRange) or haven't changed, so a
// half-typed date doesn't move the chart and nothing redraws for no reason.
function setRange(range) {
  const next = range && validRange(range, fullRange);
  if (next && !sameRange(next, chartRange.value)) chartRange.value = next;
}
const currentRange = () => chartRange.value;
const resetRange = () => setRange(fullRange);
// A drag on the price chart: pixels to whole days.
const zoomMainRange = (selection, x) => setRange(brushToRange(selection, x.invert, fullRange));
```

```js
// Share and remember the range: write it to the URL (replaceState, so moving
// the range doesn't fill the back button's history) and to localStorage.
// Ends that match the data's ends are left out, so a range that runs to the
// latest price keeps doing so on later days.
const rangeSearch = searchWithRange(location.search, chartRange, fullRange);
if (rangeSearch !== location.search) {
  history.replaceState(history.state, "", `${location.pathname}${rangeSearch}${location.hash}`);
}
try { window.localStorage.setItem(savedRangeKey, rangeSearch.slice(1)); } catch {}
```

```js
// Start and End inputs and preset buttons above the chart. The inputs are
// made once, not per range, so typing in one isn't interrupted by a redraw;
// the next cell sets their values when the range changes elsewhere.
const startInput = Inputs.date({label: "Start", min: firstDate, max: currentPriceRow.date});
const endInput = Inputs.date({label: "End", min: firstDate, max: currentPriceRow.date});
const onDateInput = () => setRange({start: startInput.value, end: endInput.value});
startInput.addEventListener("input", onDateInput);
endInput.addEventListener("input", onDateInput);

// A date that couldn't be used (End before Start, say) is left alone while
// someone is typing, then replaced with the chart's date when they leave the field.
const showRange = () => {
  startInput.value = currentRange().start;
  endInput.value = currentRange().end;
};
startInput.addEventListener("focusout", showRange);
endInput.addEventListener("focusout", showRange);

// "All" is the reset: it shows all the data and clears the dates from the URL.
const presetButtons = Inputs.button(presets.map(name => [name, () => setRange(presetRange(name, fullRange))]));
const rangeControls = html`<div class="range-controls">${startInput}${endInput}${presetButtons}</div>`;
```

```js
// Show the current range in the inputs. Inputs only sets the field, without
// an input event, so this doesn't loop back into setRange.
if (+startInput.value !== +chartRange.start) startInput.value = chartRange.start;
if (+endInput.value !== +chartRange.end) endInput.value = chartRange.end;

// Mark the preset that matches the range ("All" at the full range), so it's
// clear which one is on and that "All" goes back to everything.
const shownPreset = activePreset(chartRange, fullRange);
presetButtons.querySelectorAll("button").forEach((button, i) => {
  button.classList.toggle("active", presets[i] === shownPreset);
  button.setAttribute("aria-pressed", presets[i] === shownPreset);
});
```

```js
// The chart shows only days inside the range.
const filteredOil = oil.filter(d => d.date >= chartRange.start && d.date <= chartRange.end);
```

```js
// 30-day average and min–max band on the price chart (issue #33). Each day
// uses itself and the 29 days before it. everyDay adds a blank row for each
// day with no price, so 30 rows are 30 days, and strict: false makes Plot skip
// the blanks. A window with no prices at all leaves a gap.
import {everyDay, forWindow} from "./average.js";

const allDays = everyDay(oil);
const trailing30 = reduce => ({k: 30, anchor: "end", strict: false, reduce});
```

```js
// Work out the windows on days from 29 days before the range's start, then
// draw only the days from the start on (Plot.filter runs after the window).
// Days after the end are dropped; trailing windows don't need them.
const chartDays = forWindow(allDays, chartRange.start, 30).filter(d => d.date <= chartRange.end);
const isShown = d => d.date >= chartRange.start;
```

```js
// Major events on the price chart (issue #35), kept by hand in data/events.csv.
// Only events inside the chart's date range are drawn.
import {eventsInRange, parseEvents} from "./events.js";

const events = parseEvents(await FileAttachment("data/events.csv").csv());
```

```js
// Kept apart from the cell above so changing the range doesn't load the CSV again.
const shownEvents = eventsInRange(events, chartRange.start, chartRange.end);
const chartMiddle = new Date((+chartRange.start + +chartRange.end) / 2);
const inRightHalf = d => d.date > chartMiddle;
const eventRow = d => shownEvents.indexOf(d) % 2;
const eventLabel = {x: "date", text: "label", frameAnchor: "top", lineAnchor: "top", lineWidth: 7, fontSize: 11, fill: "currentColor", stroke: "var(--theme-background-alt)", strokeWidth: 4};
```

```js
// The cheapest month card (issue #34); the box plot is on the Seasons page.
import {fullMonth, monthSummary, relativeToSeason, seasonSpan} from "./months.js";

const {rows: monthRows, seasons: monthSeasons} = relativeToSeason(oil);
const seasonRange = seasonSpan(monthSeasons);
const {cheapest: cheapestMonth} = monthSummary(monthRows);
const cheapestMonthCard = cheapestMonth === null ? "" : html`<div class="card">
  <h2>Cheapest month</h2>
  <p><span class="big">${fullMonth[cheapestMonth.month]}</span></p>
  <p>A typical day is ${d3.format(".0%")(Math.abs(cheapestMonth.median))} ${cheapestMonth.median < 0 ? "below" : "above"} its season's average price (median, ${seasonRange}). <a href="./seasons">By month</a></p>
</div>`;
```

```js
// The latest price against the same day last season (issue #31). The season
// chart is on the Seasons page.
import {sameDayLastSeason} from "./seasons.js";

const lastSeason = sameDayLastSeason(oil);
const formatChange = d3.format("+.0%");
const lastSeasonCard = lastSeason === null ? "" : html`<div class="card">
  <h2>Same day last season</h2>
  <p><span class="big">${formatChange(lastSeason.change).replace("-", "−")}</span></p>
  <p>${formatPrice(lastSeason.latest.price)} on ${formatDate(lastSeason.latest.date)}, against ${formatPrice(lastSeason.before.price)} on ${formatDate(lastSeason.before.date)}</p>
</div>`;
```


---
