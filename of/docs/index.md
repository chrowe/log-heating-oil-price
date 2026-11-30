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

/* Keeps its height when empty, so the chart doesn't jump on zoom. */
.zoom-status {
  margin-left: auto;
  min-height: 1.75rem;
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.85rem;
  color: var(--theme-foreground-muted);
}

.zoom-hint {
  margin: 0.25rem 0 0;
  font-size: 0.8rem;
  color: var(--theme-foreground-muted);
}

.month-medians {
  list-style: none;
  padding: 0;
  margin: 0.75rem 0 0;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(4.5rem, 1fr));
  gap: 0.25rem;
}

.month-medians li {
  display: flex;
  justify-content: space-between;
  gap: 0.5rem;
  padding: 0.2rem 0.4rem;
  border-radius: 4px;
  font-variant-numeric: tabular-nums;
}

.month-medians li.cheapest {
  background: color-mix(in srgb, var(--theme-foreground-focus) 25%, transparent);
  font-weight: 600;
}

.box-key {
  margin-top: 0.5rem;
  color: var(--theme-foreground-muted);
}

.box-key p {
  margin: 0.25rem 0 0;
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

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
  <div class="card">${zoomStatus(chartRange, fullRange, resetRange, formatLongDay)}${
    resize((width) => addZoom(Plot.plot({
      title: "Price by dealer",
      subtitle: "Energy Co-op quotes for 125 gallons, the others for 300. Gaps are days a dealer had no price.",
      width,
      // Follows the price chart's range, starting no earlier than the first
      // dealer price so "All" isn't mostly empty.
      x: {domain: dealerDomain},
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      color: {legend: true},
      marks: [
        Plot.lineY(dealerChartRows, {x: "date", y: "price", stroke: "label", z: "label", clip: true}),
        Plot.dot(dealerRows, {
          x: "date", y: "price", stroke: "label", r: 2, clip: true,
          channels: {dealer: "label", gallons: d => shortGallons(d.gallons)},
          tip: {format: {x: formatDate, y: formatPrice, stroke: false, dealer: true, gallons: true}}
        })
      ]
    }), zoomMainRange, resetRange))
  }${zoomHint()}</div>
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
  <div class="card">${zoomStatus(seasonZoom, seasonAxis, resetSeasonZoom, formatSeasonDay)}${
    resize((width) => addZoom(Plot.plot({
      title: "This season compared with past seasons",
      subtitle: "One line per heating season (July to June). The current season is the thick line.",
      width,
      // Zooms on its own (the axis is a day of the season, not a date).
      // Month names only while most of the season is shown.
      x: {type: "utc", domain: [seasonZoom.start, seasonZoom.end], tickFormat: seasonZoom.end - seasonZoom.start > 100 * 864e5 ? "%b" : "%b %-d", label: null},
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      color: {legend: true},
      marks: [
        Plot.ruleY([0]),
        Plot.lineY(seasons.filter(d => !d.current), {x: "x", y: "price", stroke: "season", strokeWidth: 1.25, strokeOpacity: 0.7, clip: true}),
        Plot.lineY(seasons.filter(d => d.current), {x: "x", y: "price", stroke: "season", strokeWidth: 3, clip: true}),
        Plot.tip(seasons, Plot.pointer({
          x: "x", y: "price", stroke: "season",
          channels: {season: "season", date: d => formatDate(d.date)},
          format: {x: false, stroke: false, y: formatPrice, season: true, date: true}
        }))
      ]
    }), zoomSeasons, resetSeasonZoom))
  }${zoomHint()}</div>
</div>

<!-- No fixed row height: the cheapest-month card and the chart's key need room. -->
<div class="grid grid-cols-1">
  ${cheapestMonthCard}
  <div class="card">${
    resize((width) => Plot.plot({
      title: "Price by month, compared with each season's average",
      subtitle: `Each day's price compared with its heating season's average (July–June), ${seasonRange}. The current season is left out until it ends. 2022 (invasion of Ukraine) and 2026 (Iran war) were unusual.`,
      width,
      height: 320,
      // One letter per month on phones (J A S O N ...), where three-letter
      // names run into each other.
      x: {domain: SEASON_MONTHS, label: null, tickFormat: width < 640 ? m => m[0] : undefined},
      y: {grid: true, label: "vs. season average", tickFormat: "+.0%"},
      marks: [
        Plot.ruleY([0]),
        Plot.boxY(monthRows, {x: "month", y: "relative", fill: "var(--theme-foreground-focus)", fillOpacity: 0.3}),
        // Hover or tap a month for its three numbers: the median, the middle
        // half (the box) and the full range (lowest to highest day).
        Plot.tip(monthMedians, Plot.pointerX({x: "month", y: "median", title: d => [
          `${fullMonth[d.month]}`,
          `Median: ${pct(d.median)}`,
          `Middle half: ${pct(d.q1)} to ${pct(d.q3)}`,
          `Full range: ${pct(d.min)} to ${pct(d.max)}`
        ].join("\n")}))
      ]
    }))
  }${boxPlotKey}</div>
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
const firstDealerDate = d3.min(dealerRows, d => d.date);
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
// The dealer chart follows the price chart's range, but starts at the first
// dealer price when the range begins earlier.
const dealerStart = firstDealerDate > chartRange.start && firstDealerDate < chartRange.end ? firstDealerDate : chartRange.start;
const dealerDomain = [dealerStart, chartRange.end];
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
// A drag on the price or dealer chart: pixels to whole days.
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
// Zooming the line charts. Plot has no brush, so addZoom puts d3's brush on
// Plot's SVG: a drag calls onZoom(selection in pixels, Plot's x scale), and
// two clicks or taps within 400 ms (a double-click or double-tap) call
// onReset. Both come through the brush, which takes the pointer over the
// chart, so mouse and touch work the same. The selection is cleared at once,
// since the chart redraws for the new range. A drag narrower than a day does
// nothing (see brushToRange).
function addZoom(plot, onZoom, onReset) {
  const x = plot.scale("x");
  const y = plot.scale("y");
  // With a title, Plot returns a <figure>; the chart is its <svg>.
  const svg = plot instanceof SVGSVGElement ? plot : plot.querySelector("svg");
  const layer = d3.select(svg).append("g").attr("class", "range-brush");
  let lastClick = 0;
  const brush = d3.brushX()
    .extent([[Math.min(...x.range), Math.min(...y.range)], [Math.max(...x.range), Math.max(...y.range)]])
    .on("end", ({selection, sourceEvent}) => {
      if (!sourceEvent) return; // our own brush.clear below
      if (!selection) {
        // A click or tap without a drag.
        const now = Date.now();
        if (now - lastClick < 400) { lastClick = 0; onReset(); } else lastClick = now;
        return;
      }
      layer.call(brush.clear);
      onZoom(selection, x);
    });
  layer.call(brush);
  return plot;
}

// "Showing <start> – <end>" and a Reset zoom button, at the chart's top
// right, only while zoomed in.
function zoomStatus(range, full, reset, format) {
  const zoomed = !sameRange(range, full);
  return html`<div class="zoom-status">${zoomed ? html`<span>Showing ${format(range.start)} – ${format(range.end)}</span><button type="button" onclick=${reset}>Reset zoom</button>` : ""}</div>`;
}
const zoomHint = () => html`<p class="zoom-hint">Drag across the chart to zoom in. Double-click or double-tap it to zoom back out.</p>`;
const formatLongDay = d3.utcFormat("%b %-d, %Y");
const formatSeasonDay = d3.utcFormat("%b %-d");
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
// Which months are usually cheapest? (issue #34). Each day's price relative to
// its heating season's average, so the 2022 and 2026 spikes don't swamp the
// pattern. Only complete seasons with at least 30 priced days are used.
import {SEASON_MONTHS, monthSummary, relativeToSeason} from "./months.js";

const {rows: monthRows, seasons: monthSeasons} = relativeToSeason(oil);
const seasonCount = monthSeasons.length;
const seasonRange = seasonCount === 0 ? "no complete seasons yet"
  : seasonCount === 1 ? monthSeasons[0].label
  : `${monthSeasons[0].label} to ${monthSeasons[seasonCount - 1].label}`;

// The card above the chart: the month with the lowest median, and every
// month's median so the others can be compared at a glance.
const {months: monthMedians, cheapest: cheapestMonth} = monthSummary(monthRows);
const formatRelative = d3.format("+.0%");
const pct = v => formatRelative(v).replace("-", "−");
const fullMonth = {Jul: "July", Aug: "August", Sep: "September", Oct: "October", Nov: "November", Dec: "December", Jan: "January", Feb: "February", Mar: "March", Apr: "April", May: "May", Jun: "June"};
const cheapestMonthCard = cheapestMonth === null ? "" : html`<div class="card">
  <h2>Cheapest month</h2>
  <p><span class="big">${fullMonth[cheapestMonth.month]}</span></p>
  <p>A typical day in ${fullMonth[cheapestMonth.month]} is ${d3.format(".0%")(Math.abs(cheapestMonth.median))} ${cheapestMonth.median < 0 ? "below" : "above"} its season's average price (median, ${seasonRange}). Every month's median:</p>
  <ol class="month-medians">${monthMedians.map(m => html`<li class=${m === cheapestMonth ? "cheapest" : ""}><span>${m.month}</span><span>${formatRelative(m.median).replace("-", "−")}</span></li>`)}</ol>
</div>`;

// How to read the box plot, drawn in the same colours as the chart.
const boxPlotKey = html`<div class="box-key">
  <svg width="300" height="104" viewBox="0 0 300 104" role="img" aria-label="How to read each box">
    <circle cx="14" cy="8" r="3" fill="none" stroke="currentColor"/>
    <line x1="14" y1="20" x2="14" y2="98" stroke="currentColor"/>
    <rect x="4" y="38" width="20" height="40" fill="var(--theme-foreground-focus)" fill-opacity="0.3"/>
    <line x1="4" y1="62" x2="24" y2="62" stroke="currentColor" stroke-width="2"/>
    <g font-size="12" fill="currentColor">
      <text x="36" y="12">Dot: an unusual day, far from the rest</text>
      <text x="36" y="32">Thin line: the range of the other days</text>
      <text x="36" y="50">Box: the middle half of days</text>
      <text x="36" y="66">Middle line: the typical day (median)</text>
    </g>
  </svg>
  <p>0% is the season's average price. −10% means 10% cheaper than that season's average.</p>
  <p>A day counts as unusual when it is more than 1.5 times the box's height above or below the box (Tukey's rule); the thin line stops at the furthest day inside that limit. See <a href="https://observablehq.com/plot/marks/box" target="_blank">Observable Plot's box mark</a> and <a href="https://en.wikipedia.org/wiki/Box_plot" target="_blank">Box plot on Wikipedia</a>.</p>
</div>`;
```

```js
// Season-over-season comparison (issue #31). Each season runs July to June and
// is drawn on a shared July–June axis. Seasons with only a few prices (before
// 2022–23) are left out.
import {sameDayLastSeason, seasonRows} from "./seasons.js";

const seasons = seasonRows(oil);
const lastSeason = sameDayLastSeason(oil);
const formatChange = d3.format("+.0%");
// Card at the top of the page: the latest price against the same day last
// season (issue #31).
const lastSeasonCard = lastSeason === null ? "" : html`<div class="card">
  <h2>Same day last season</h2>
  <p><span class="big">${formatChange(lastSeason.change).replace("-", "−")}</span></p>
  <p>${formatPrice(lastSeason.latest.price)} on ${formatDate(lastSeason.latest.date)}, against ${formatPrice(lastSeason.before.price)} on ${formatDate(lastSeason.before.date)}</p>
</div>`;
```

```js
// The season chart's own zoom (issue #26): a range on its shared July–June
// axis, not saved or put in the link, since it isn't a date range.
const seasonAxis = {start: new Date(Date.UTC(2003, 6, 1)), end: new Date(Date.UTC(2004, 5, 30))};
const seasonZoom = Mutable(seasonAxis);
function setSeasonZoom(range) {
  if (range && !sameRange(range, seasonZoom.value)) seasonZoom.value = range;
}
const resetSeasonZoom = () => setSeasonZoom(seasonAxis);
const zoomSeasons = (selection, x) => setSeasonZoom(brushToRange(selection, x.invert, seasonAxis));
```

---
