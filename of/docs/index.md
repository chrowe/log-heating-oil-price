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

.dealer-quotes {
  list-style: none;
  padding: 0;
  margin: 0.5rem 0 0;
}

.dealer-quotes li {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
  max-width: none;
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
  ${percentileCard}
  <div class="card">
    <h2>Lowest price ever</h2>
    <p><span class="big">${formatPrice(minPriceRow.price)}</span> on ${formatDate(minPriceRow.date)}</p>
  </div>
  ${dealerCard}
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 504px;">
  <div class="card">${rangeControls}${
    resize((width) => zoomOnBrush(Plot.plot({
      title: "Irving heating oil",
      subtitle: "Daily price (thin line), 30-day average (thick line) and 30-day min–max (shaded). Dashed lines mark major events. Drag across the chart to zoom in.",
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
        // edge. The halo in the card's colour keeps the text readable.
        Plot.ruleX(shownEvents, {x: "date", stroke: "var(--theme-foreground-muted)", strokeDasharray: "4,3"}),
        Plot.text(shownEvents, {filter: d => !inRightHalf(d), ...eventLabel, textAnchor: "start", dx: 4}),
        Plot.text(shownEvents, {filter: inRightHalf, ...eventLabel, textAnchor: "end", dx: -4})
      ]
    })))
  }</div>
  <div class="card">${
    resize((width) => Inputs.table(oil, {sort: "date", reverse: true, format: {date: formatDate, price: formatPrice}})
    )
  }</div>
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 504px;">
  <div class="card">${
    resize((width) => Plot.plot({
      title: "Price by dealer",
      subtitle: "Energy Co-op quotes for 125 gallons, the others for 300. Gaps are days a dealer had no price.",
      width,
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      color: {legend: true},
      marks: [
        Plot.lineY(dealerChartRows, {x: "date", y: "price", stroke: "label", z: "label"}),
        Plot.dot(dealerRows, {
          x: "date", y: "price", stroke: "label", r: 2,
          channels: {dealer: "label", gallons: d => shortGallons(d.gallons)},
          tip: {format: {x: formatDate, y: formatPrice, stroke: false, dealer: true, gallons: true}}
        })
      ]
    }))
  }</div>
</div>

```js
// Dates are "YYYY-MM-DD" strings. Parse them as UTC midnight and always format
// them in UTC, so they don't show up a day early in US time zones.
const parseDate = d3.utcParse("%Y-%m-%d");
const formatDate = d3.utcFormat("%Y-%m-%d");

// Keep full precision in the data (the CSV stores 4 decimals) and round only
// for display, so "$5.10" doesn't show as "$5.1" (issue #18).
const formatPrice = d3.format("$.2f");

const oil = d3.csvParse(
  await fetch("https://raw.githubusercontent.com/chrowe/log-heating-oil-price/main/irving_oil_prices.csv").then(response => response.text()),
  row => ({date: parseDate(row.date), price: +row.price})
);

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
// Every dealer's price, from both zip codes (issue #30). Fetched when the page
// loads, like the Irving CSV, so it isn't stuck at the last site build.
import {cheapestToday, dealerSeries, shortGallons, withGaps} from "./dealers.js";

const dealerRows = dealerSeries(d3.csvParse(
  await fetch("https://raw.githubusercontent.com/chrowe/log-heating-oil-price/main/oil_prices_by_dealer.csv").then(response => response.text()),
  row => ({date: parseDate(row.date), zip: row.zip, dealer: row.dealer, gallons: row.gallons, price: +row.price})
));
const dealerChartRows = withGaps(dealerRows);
const dealerToday = cheapestToday(dealerRows);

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
import {brushToRange, initialRange, presetRange, presets, sameRange, searchWithRange, validRange} from "./range.js";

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
```

```js
// Drag across the price chart to zoom to those dates. Plot has no brush, so
// this puts d3's brush on Plot's SVG and turns pixels into dates with Plot's
// own x scale. The selection is cleared at once, since the chart then redraws
// for the new range. A drag narrower than a day does nothing.
function zoomOnBrush(plot) {
  const x = plot.scale("x");
  const y = plot.scale("y");
  // With a title, Plot returns a <figure>; the chart is its <svg>.
  const svg = plot instanceof SVGSVGElement ? plot : plot.querySelector("svg");
  const layer = d3.select(svg).append("g").attr("class", "range-brush");
  const brush = d3.brushX()
    .extent([[Math.min(...x.range), Math.min(...y.range)], [Math.max(...x.range), Math.max(...y.range)]])
    .on("end", ({selection}) => {
      if (!selection) return;
      layer.call(brush.clear);
      setRange(brushToRange(selection, x.invert, fullRange));
    });
  layer.call(brush);
  return plot;
}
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
const eventLabel = {x: "date", text: "label", frameAnchor: "top", lineAnchor: "top", dy: 2, lineWidth: 7, fontSize: 11, fill: "currentColor", stroke: "var(--theme-background-alt)", strokeWidth: 4};
```

---
