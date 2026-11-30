---
title: Market
---

<link rel="stylesheet" href="./components/style.css">

# Market

<p class="page-intro">Every dealer's price in the Eastrise program, in both zip codes.</p>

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
