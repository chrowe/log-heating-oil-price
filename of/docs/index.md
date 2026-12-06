---
title: Overview
---

<link rel="stylesheet" href="./components/style.css">

<style>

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

/* Line colours (issue #86), from the dataviz skill's validated palette:
   Irving is the site's blue and its average the text colour, as before; EIA
   Vermont pink, New England teal, Co-op green, Trono amber. The solid lines
   are all well apart. EIA lines are also dashed, which is what tells New
   England's teal from Co-op's green. combined.js refers to these by name. */
:root {
  --line-irving: var(--theme-foreground-focus);
  --line-avg: var(--theme-foreground);
  --line-vt: #e24d8b;
  --line-ne: #00a888;
  --line-coop: #008a17;
  --line-trono: #d28e05;
}

@media (prefers-color-scheme: dark) {
  :root {
    --line-coop: #0aac23;
  }
}

.chart-title {
  margin: 0;
}

.chart-subtitle {
  margin: 0.15rem 0 0.75rem;
  max-width: none;
  font-size: 0.85rem;
  color: var(--theme-foreground-muted);
}

/* The toggles are chips: the swatch and name inside a rounded outline, one
   row that wraps cleanly. A line that's off fades out. The checkbox itself
   is hidden but still takes focus and clicks, through its label. */
.line-toggles form {
  width: auto;
  max-width: none;
  margin: 0.6rem 0 0.25rem;
}

.line-toggles form > div {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.line-toggles label {
  display: inline-flex;
  align-items: center;
  gap: 0.4em;
  margin: 0;
  padding: 0.15rem 0.6rem;
  border: 1px solid var(--theme-foreground-faint);
  border-radius: 999px;
  font-size: 0.85rem;
  line-height: 1.4;
  cursor: pointer;
  user-select: none;
}

.line-toggles input {
  position: absolute;
  opacity: 0;
  width: 1px;
  height: 1px;
  margin: 0;
}

.line-toggles label:has(input:not(:checked)) {
  opacity: 0.4;
  border-style: dashed;
}

.line-toggles label:has(input:focus-visible) {
  outline: 2px solid var(--theme-foreground-focus);
  outline-offset: 1px;
}

/* A short line in the series colour, so the chips are also the legend. EIA
   is dashed like its line; the average is a thick line over a shaded band. */
.line-swatch {
  display: inline-block;
  flex: none;
  width: 1.1em;
  height: 0;
  border-top: 2.5px solid var(--swatch);
}

.line-swatch-eia {
  border-top-style: dashed;
}

.line-swatch-avg {
  height: 0.65em;
  border-top: none;
  background: linear-gradient(var(--swatch), var(--swatch)) center / 100% 3px no-repeat,
    color-mix(in srgb, var(--line-irving) 25%, transparent);
}

/* Reset zoom after the presets, a little apart from them. */
.range-controls .reset-zoom {
  margin-left: 0.25rem;
}

.range-controls .reset-zoom[hidden] {
  display: none;
}

.hover-tooltip {
  position: absolute;
  z-index: 2;
  pointer-events: none;
  padding: 0.4rem 0.6rem;
  border: 1px solid var(--theme-foreground-faintest);
  border-radius: 6px;
  background: var(--theme-background);
  box-shadow: 0 2px 8px rgb(0 0 0 / 0.2);
  font: 12px/1.35 var(--sans-serif);
  white-space: nowrap;
}

.hover-date {
  font-weight: 600;
  margin-bottom: 0.2rem;
}

/* Swatch | name (with a muted note under it) | price, right-aligned. */
.hover-rows {
  display: grid;
  grid-template-columns: auto 1fr auto;
  align-items: baseline;
  gap: 0.15rem 0.5rem;
}

.hover-rows .line-swatch {
  align-self: center;
}

.hover-label small {
  display: block;
  font-size: 11px;
  color: var(--theme-foreground-muted);
}

.hover-value {
  text-align: right;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}

.hover-value.hover-none {
  font-weight: normal;
  color: var(--theme-foreground-muted);
}

.stale-warning {
  padding: 0.75rem 1rem;
  border-radius: 8px;
  border: 1px solid var(--theme-red);
  background: color-mix(in srgb, var(--theme-red) 12%, transparent);
  font-weight: 600;
}

</style>

<p class="page-intro">Irving Oil's price through Eastrise's fuel buying program (formerly VSECU). <a href="https://www.eastrise.com/personal/fuel-buying-program/" target="_blank">Source ↗︎</a></p>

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

<div class="grid grid-cols-1" style="grid-auto-rows: 660px;">
  <div class="card chart-card">
    <h2 class="chart-title">Heating oil prices</h2>
    <p class="chart-subtitle">Tap a name to show or hide its line. Hover or tap the chart for that day's prices. Grey dashes mark major events.</p>
    ${rangeControls}
    ${lineToggles}${
    resize((width) => addHoverTooltip(addZoom(Plot.plot({
      width,
      // Set the x range from the chosen range: the average and band need the
      // 29 days before the start, which shouldn't widen the chart.
      x: {domain: [chartRange.start, chartRange.end]},
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      marks: [
        Plot.ruleY([0]),
        ...(shown.has("avg") ? [
          Plot.areaY(rangeDays, {x: "date", y1: d => d.values.avg?.min ?? NaN, y2: d => d.values.avg?.max ?? NaN, fill: "var(--line-irving)", fillOpacity: 0.15}),
          Plot.lineY(rangeDays, {x: "date", y: d => d.values.avg?.price ?? NaN, stroke: lineColor.avg, strokeWidth: 2.5})
        ] : []),
        ...(shown.has("irving") ? [Plot.lineY(filteredOil, {x: "date", y: "price", sort: "date", stroke: lineColor.irving, strokeWidth: 1})] : []),
        // EIA's weekly averages as dashed steps, broken over the summer
        // (eia.js). The dashes also tell them from the dealers' lines.
        ...chartLineDefs.filter(l => l.kind === "eia" && shown.has(l.key)).map(l => Plot.lineY(
          eiaChartRows.filter(d => d.area === l.area), {x: "date", y: "price", curve: "step-after", stroke: l.color, strokeWidth: 2, strokeDasharray: "6,3", clip: true}
        )),
        // Dealers, broken on days they had no price (dealers.js).
        ...chartLineDefs.filter(l => l.kind === "dealer" && shown.has(l.key)).map(l => Plot.lineY(
          dealerChartRows.filter(d => d.label === l.dealer), {x: "date", y: "price", stroke: l.color, strokeWidth: 2, clip: true}
        )),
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
        }))),
        // One hover rule for every line that's on (issue #86). The tooltip
        // is HTML (components/hover.js), fed by this rule's pointer.
        ...(shownKeys.length === 0 ? [] : [
          Plot.ruleX(rangeDays, Plot.pointerX({x: "date", stroke: "var(--theme-foreground-muted)"}))
        ])
      ]
    }), zoomMainRange, resetRange), renderTooltip))
  }${zoomHint()}</div>
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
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
import {addZoom, formatLongDay, zoomHint} from "./components/zoom.js";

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
// Today's cheapest dealer, from both zip codes (issue #30). The dealers are
// also lines on the combined chart, and have their own chart on Market.
import {cheapestToday, dealerSeries, shortGallons} from "./dealers.js";

const dealerRows = dealerSeries(await loadDealers());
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
import {activePreset, brushToRange, initialRange, presetRange, presets, rangeToParams, sameRange, searchWithRange, validRange} from "./range.js";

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
// Only the range is saved here; the line toggles save their own.
try { window.localStorage.setItem(savedRangeKey, rangeToParams(chartRange, fullRange)); } catch {}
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
// Reset zoom sits right after the presets (Chris, issue #86), shown only
// while zoomed in. The Start and End inputs already show the dates, so this
// chart doesn't repeat them in a "Showing ..." line.
const resetButton = html`<button type="button" class="reset-zoom" hidden onclick=${resetRange}>Reset zoom</button>`;
const rangeControls = html`<div class="range-controls">${startInput}${endInput}${presetButtons}${resetButton}</div>`;
```

```js
// Show the current range in the inputs. Inputs only sets the field, without
// an input event, so this doesn't loop back into setRange.
if (+startInput.value !== +chartRange.start) startInput.value = chartRange.start;
if (+endInput.value !== +chartRange.end) endInput.value = chartRange.end;

// Mark the preset that matches the range ("All" at the full range), so it's
// clear which one is on and that "All" goes back to everything.
const shownPreset = activePreset(chartRange, fullRange);
resetButton.hidden = sameRange(chartRange, fullRange);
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
// The combined chart's lines (issue #86): Irving, its 30-day average and band,
// EIA's Vermont and New England averages and every other dealer. The rules
// (which lines, each line's value on a day, the tooltip, the link) are in
// combined.js. EIA rows start in 1990; the chart's dates still come from
// Irving's prices (fullRange).
import {loadEia} from "./components/data.js";
import {withGaps as eiaWithGaps} from "./eia.js";
import {withGaps as dealerWithGaps} from "./dealers.js";
import {addHoverTooltip} from "./components/hover.js";
import {chartLines, dailyValues, initialShown, searchWithShown, tooltipRows} from "./combined.js";

const eia = await loadEia();
const eiaChartRows = eiaWithGaps(eia);
const dealerChartRows = dealerWithGaps(dealerRows);
const chartLineDefs = chartLines(dealerRows);
const lineKeys = chartLineDefs.map(l => l.key);
const lineColor = Object.fromEntries(chartLineDefs.map(l => [l.key, l.color]));
// Every day of Irving's data, with each line's value that day, for the
// average, the band and the tooltip.
const allDayValues = dailyValues({oil, eia, dealers: dealerRows, lines: chartLineDefs, start: fullRange.start, end: fullRange.end});
const tooltipFormats = {formatPrice, shortGallons};
```

```js
// A checkbox per line above the chart; every line is on by default (Chris,
// 2026-12-06). On load the choice comes from the link (?hide=vt,ne), then
// this browser, then all on, like the date range. The checkboxes are also the
// legend: each has a swatch in its line's colour.
const savedLinesKey = "chartLines";
function readSavedLines() {
  try { return window.localStorage.getItem(savedLinesKey); } catch { return null; }
}
const lineInput = Inputs.checkbox(chartLineDefs, {
  value: chartLineDefs.filter(l => initialShown(location.search, readSavedLines(), lineKeys).includes(l.key)),
  format: l => html`<span class="line-swatch line-swatch-${l.kind}" style="--swatch: ${l.color}"></span>${l.label}`
});
const lineToggles = html`<div class="line-toggles">${lineInput}</div>`;
const shownLines = Generators.input(lineInput);
```

```js
// The keys of the lines that are on, in line order, and the same as a Set.
const shownKeys = chartLineDefs.filter(l => shownLines.includes(l)).map(l => l.key);
const shown = new Set(shownKeys);
```

```js
// Share and remember the toggles, like the date range: the link gets
// ?hide=<lines that are off> (left out when every line is on), next to start
// and end, and this browser saves the same.
const linesSearch = searchWithShown(location.search, shownKeys, lineKeys);
if (linesSearch !== location.search) {
  history.replaceState(history.state, "", `${location.pathname}${linesSearch}${location.hash}`);
}
try { window.localStorage.setItem(savedLinesKey, searchWithShown("", shownKeys, lineKeys).slice(1)); } catch {}
```

```js
// The tooltip for a hovered day: the date, then one row per line that's on,
// with a swatch, the short name, the price in a right-aligned column and a
// muted note for quotes that aren't for 300 gallons (Co-op's 125).
const renderTooltip = d => html`<div><div class="hover-date">${formatLongDay(d.date)}</div>
<div class="hover-rows">${tooltipRows(d, chartLineDefs, shownKeys, tooltipFormats).map(r => html.fragment`<span class="line-swatch line-swatch-${r.kind}" style="--swatch: ${r.color}"></span><span class="hover-label">${r.label}${r.detail ? html`<small>${r.detail}</small>` : ""}</span><span class="hover-value${r.value === "no price" ? " hover-none" : ""}">${r.value}</span>`)}</div></div>`;
```

```js
// The days inside the chart's range, for the average, band and tooltip. Each
// day's average already uses the 29 days before it (combined.js), so nothing
// before the start is needed.
const rangeDays = allDayValues.filter(d => d.date >= chartRange.start && d.date <= chartRange.end);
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
