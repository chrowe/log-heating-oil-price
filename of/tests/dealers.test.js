import assert from "node:assert/strict";
import {test} from "node:test";
import {cheapestToday, dealerSeries, irvingComparison, shortGallons, withGaps} from "../docs/dealers.js";

const day = s => new Date(`${s}T00:00:00Z`);
const row = (date, zip, dealer, price, gallons = "300 gallons") => ({date: day(date), zip, dealer, gallons, price});

const sample = [
  row("2026-11-27", "05048", "Irving Oil", 4.402),
  row("2026-11-27", "05602", "Energy Co-op of Vermont", 4.7, "125 gallons"),
  row("2026-11-27", "05602", "Irving Oil", 4.402),
  row("2026-11-27", "05602", "Trono Fuels", 4.94),
  row("2026-11-28", "05048", "Irving Oil", 4.5),
  row("2026-11-28", "05602", "Energy Co-op of Vermont", 4.3, "125 gallons"),
  row("2026-11-28", "05602", "Irving Oil", 4.5)
  // Trono missing on the 28th.
];

test("Irving is shown once when both zip codes have the same price", () => {
  const series = dealerSeries(sample);
  assert.deepEqual([...new Set(series.map(d => d.label))].sort(), ["Energy Co-op of Vermont", "Irving Oil", "Trono Fuels"]);
  assert.equal(series.filter(d => d.label === "Irving Oil").length, 2);
});

test("a dealer is split by zip code if its prices ever differ", () => {
  const series = dealerSeries([...sample, row("2026-11-29", "05048", "Irving Oil", 4.1), row("2026-11-29", "05602", "Irving Oil", 4.2)]);
  const labels = new Set(series.map(d => d.label));
  assert.ok(labels.has("Irving Oil (05048)"));
  assert.ok(labels.has("Irving Oil (05602)"));
  assert.ok(!labels.has("Irving Oil"));
});

test("same-day duplicates keep the later row", () => {
  const series = dealerSeries([...sample, row("2026-11-28", "05602", "Energy Co-op of Vermont", 4.25, "125 gallons")]);
  const coop = series.filter(d => d.label === "Energy Co-op of Vermont" && +d.date === +day("2026-11-28"));
  assert.equal(coop.length, 1);
  assert.equal(coop[0].price, 4.25);
});

test("a dealer missing on a scraped day becomes a gap", () => {
  const filled = withGaps(dealerSeries(sample));
  const trono = filled.filter(d => d.label === "Trono Fuels");
  assert.equal(trono.length, 2);
  assert.ok(Number.isNaN(trono.find(d => +d.date === +day("2026-11-28")).price));
});

test("days nobody was scraped are not filled in", () => {
  const filled = withGaps(dealerSeries([row("2026-11-25", "05048", "Irving Oil", 4.6), row("2026-11-27", "05048", "Irving Oil", 4.4)]));
  assert.equal(filled.length, 2);
});

test("cheapest dealer uses the latest day and keeps gallons", () => {
  const today = cheapestToday(dealerSeries(sample));
  assert.deepEqual(today.date, day("2026-11-28"));
  assert.equal(today.cheapest.label, "Energy Co-op of Vermont");
  assert.equal(today.cheapest.gallons, "125 gallons");
  assert.deepEqual(today.quotes.map(d => d.label), ["Energy Co-op of Vermont", "Irving Oil"]);
  assert.equal(today.irvingComparison, "Irving is $0.20 above Energy Co-op of Vermont");
});

test("Irving comparison when Irving is cheapest, tied, or missing", () => {
  const q = (dealer, price) => ({dealer, label: dealer, price});
  assert.equal(irvingComparison([q("Irving Oil", 4.402), q("Trono Fuels", 4.94), q("Energy Co-op of Vermont", 4.7)]),
    "Irving is $0.30 below Energy Co-op of Vermont");
  assert.equal(irvingComparison([q("Irving Oil", 4.702), q("Energy Co-op of Vermont", 4.7)]),
    "Irving is the same price as Energy Co-op of Vermont");
  assert.equal(irvingComparison([q("Trono Fuels", 4.9)]), null);
  assert.equal(irvingComparison([q("Irving Oil", 4.9)]), null);
});

test("no rows gives no card", () => {
  assert.equal(cheapestToday([]), null);
});

test("gallons are shortened for labels", () => {
  assert.equal(shortGallons("125 gallons"), "125 gal");
  assert.equal(shortGallons("300 gallons"), "300 gal");
});
