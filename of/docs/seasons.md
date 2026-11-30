---
title: Seasons
---

<link rel="stylesheet" href="./components/style.css">

<style>

.box-key {
  margin-top: 0.5rem;
  color: var(--theme-foreground-muted);
}

.box-key p {
  margin: 0.25rem 0 0;
}

</style>

# Seasons

<p class="page-intro">How this heating season compares with past ones, and which months are usually cheapest.</p>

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

<!-- No fixed row height: the chart's key needs room. -->
<div class="grid grid-cols-1">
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
import {loadPrices} from "./components/data.js";
import {addZoom, zoomHint, zoomStatus} from "./components/zoom.js";
import {brushToRange, sameRange} from "./range.js";

const formatDate = d3.utcFormat("%Y-%m-%d");
const formatPrice = d3.format("$.2f");
const formatSeasonDay = d3.utcFormat("%b %-d");

const oil = await loadPrices();
```

```js
// Season-over-season comparison (issue #31). Each season runs July to June and
// is drawn on a shared July–June axis. Seasons with only a few prices (before
// 2022–23) are left out.
import {seasonRows} from "./seasons.js";

const seasons = seasonRows(oil);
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

```js
// Which months are usually cheapest? (issue #34). Each day's price relative to
// its heating season's average, so the 2022 and 2026 spikes don't swamp the
// pattern. Only complete seasons with at least 30 priced days are used.
import {SEASON_MONTHS, fullMonth, monthSummary, relativeToSeason, seasonSpan} from "./months.js";

const {rows: monthRows, seasons: monthSeasons} = relativeToSeason(oil);
const seasonRange = seasonSpan(monthSeasons);
const {months: monthMedians} = monthSummary(monthRows);
const formatRelative = d3.format("+.0%");
const pct = v => formatRelative(v).replace("-", "−");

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
