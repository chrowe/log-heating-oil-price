---
title: Market
---

<link rel="stylesheet" href="./components/style.css">

# Market

<p class="page-intro">Irving's price through Eastrise against the market, and every dealer's price in the program, in both zip codes.</p>

${savingsCards}

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
  <div class="card">${zoomStatus(marketZoom, marketRange, resetMarketZoom, formatLongDay)}${
    eia.length === 0 ? html`<p>EIA prices aren't available yet.</p>` :
    resize((width) => addZoom(Plot.plot({
      title: "Irving through Eastrise compared with EIA averages",
      subtitle: "Irving's daily price, and EIA's weekly average residential heating oil price for Vermont and New England. EIA surveys weekly only October to March, so its lines break in summer.",
      width,
      x: {domain: [marketZoom.start, marketZoom.end]},
      y: {grid: true, label: "$", tickFormat: "$.2f"},
      color: {legend: true, domain: ["Irving (Eastrise)", "EIA Vermont", "EIA New England"]},
      marks: [
        Plot.ruleY([0]),
        Plot.lineY(eiaChartRows, {x: "date", y: "price", stroke: d => `EIA ${d.area}`, z: "area", curve: "step-after", strokeWidth: 1.5, clip: true}),
        Plot.lineY(oil, {x: "date", y: "price", stroke: () => "Irving (Eastrise)", strokeWidth: 2, clip: true}),
        Plot.tip([...eia.map(d => ({...d, label: `EIA ${d.area} (week of)`})), ...oil.map(d => ({...d, label: "Irving (Eastrise)"}))], Plot.pointer({
          x: "date", y: "price", filter: d => d.date >= marketZoom.start && d.date <= marketZoom.end,
          channels: {series: "label"}, format: {x: formatDate, y: formatPrice, series: true}
        }))
      ]
    }), zoomMarket, resetMarketZoom))
  }${zoomHint()}</div>
</div>

<div class="grid grid-cols-1" style="grid-auto-rows: 560px;">
  <div class="card">${zoomStatus(dealerZoom, dealerRange, resetDealerZoom, formatLongDay)}${
    resize((width) => addZoom(Plot.plot({
      title: "Price by dealer",
      subtitle: "Energy Co-op quotes for 125 gallons, the others for 300. Gaps are days a dealer had no price.",
      width,
      x: {domain: [dealerZoom.start, dealerZoom.end]},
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
    }), zoomDealers, resetDealerZoom))
  }${zoomHint()}</div>
</div>

```js
// Irving against EIA's weekly averages (issue #36). eia_heating_oil.csv is
// written weekly by eia.yml; loadEia gives [] until it exists.
import {loadEia, loadPrices} from "./components/data.js";
import {savings, withGaps as eiaWithGaps} from "./eia.js";

const oil = await loadPrices();
const eia = await loadEia();
const eiaChartRows = eiaWithGaps(eia);
const marketRange = {start: d3.min(oil, d => d.date), end: d3.max([...oil, ...eia], d => d.date)};
const formatShare = d3.format(".0%");

// One card per area: how much cheaper Irving was than the average in EIA's
// latest week.
const savingsCard = s => s === null ? "" : html`<div class="card">
  <h2>Compared with the ${s.area} average <small>(week of ${formatLongDay(s.week)})</small></h2>
  <p><span class="big">${formatPrice(Math.abs(s.saving))} ${s.saving >= 0 ? "less" : "more"}</span></p>
  <p>Irving through Eastrise was ${formatPrice(s.irving.price)} on ${formatDate(s.irving.date)}, ${formatShare(Math.abs(s.share))} ${s.saving >= 0 ? "below" : "above"} EIA's ${s.area} average of ${formatPrice(s.average)}.</p>
</div>`;
const savingsCards = eia.length === 0 ? "" : html`<div class="grid grid-cols-2">${savingsCard(savings(oil, eia, "Vermont"))}${savingsCard(savings(oil, eia, "New England"))}</div>`;
```

```js
// The EIA chart zooms on its own, like the dealer chart.
const marketZoom = Mutable(marketRange);
function setMarketZoom(range) {
  if (range && !sameRange(range, marketZoom.value)) marketZoom.value = range;
}
const resetMarketZoom = () => setMarketZoom(marketRange);
const zoomMarket = (selection, x) => setMarketZoom(brushToRange(selection, x.invert, marketRange));
```

```js
// Every dealer's price, from both zip codes (issue #30).
import {loadDealers} from "./components/data.js";
import {addZoom, formatLongDay, zoomHint, zoomStatus} from "./components/zoom.js";
import {dealerSeries, shortGallons, withGaps} from "./dealers.js";
import {brushToRange, sameRange} from "./range.js";

const formatDate = d3.utcFormat("%Y-%m-%d");
const formatPrice = d3.format("$.2f");

const dealerRows = dealerSeries(await loadDealers());
const dealerChartRows = withGaps(dealerRows);
const dealerRange = {start: d3.min(dealerRows, d => d.date), end: d3.max(dealerRows, d => d.date)};
```

```js
// The dealer chart zooms on its own (issue #26): the range isn't saved or
// put in the link, and doesn't follow the Overview chart's range.
const dealerZoom = Mutable(dealerRange);
function setDealerZoom(range) {
  if (range && !sameRange(range, dealerZoom.value)) dealerZoom.value = range;
}
const resetDealerZoom = () => setDealerZoom(dealerRange);
const zoomDealers = (selection, x) => setDealerZoom(brushToRange(selection, x.invert, dealerRange));
```
