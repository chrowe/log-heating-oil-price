import assert from "node:assert/strict";
import {test} from "node:test";
import {eiaFrom, priceOnOrBefore, savings, withGaps} from "../docs/eia.js";

const day = s => new Date(`${s}T00:00:00Z`);
const oil = [
  {date: day("2026-11-20"), price: 4.70},
  {date: day("2026-11-21"), price: 4.65},
  {date: day("2026-11-24"), price: 4.40}
];
const eia = [
  {date: day("2026-11-16"), area: "Vermont", price: 5.62},
  {date: day("2026-11-23"), area: "Vermont", price: 5.342},
  {date: day("2026-11-23"), area: "New England", price: 5.394}
];

test("priceOnOrBefore takes the closest earlier day within a week", () => {
  assert.equal(priceOnOrBefore(oil, day("2026-11-23")).price, 4.65);
  assert.equal(priceOnOrBefore(oil, day("2026-11-24")).price, 4.40);
  assert.equal(priceOnOrBefore(oil, day("2026-12-05")), null);
  assert.equal(priceOnOrBefore(oil, day("2026-11-19")), null);
});

test("savings compares the latest EIA week with Irving's price that week", () => {
  const s = savings(oil, eia);
  assert.equal(s.week.toISOString().slice(0, 10), "2026-11-23");
  assert.equal(s.irving.price, 4.65);
  assert.ok(Math.abs(s.saving - 0.692) < 1e-9);
  assert.ok(Math.abs(s.share - 0.692 / 5.342) < 1e-9);
  assert.equal(savings(oil, eia, "New England").average, 5.394);
});

test("savings is null without EIA data or a nearby Irving price", () => {
  assert.equal(savings(oil, []), null);
  assert.equal(savings([], eia), null);
});

test("eiaFrom keeps rows from the start date on", () => {
  assert.equal(eiaFrom(eia, day("2026-11-20")).length, 2);
});

test("withGaps breaks each area's line over the summer", () => {
  const rows = withGaps([
    {date: day("2026-03-30"), area: "Vermont", price: 5.0},
    {date: day("2026-10-05"), area: "Vermont", price: 5.5},
    {date: day("2026-10-12"), area: "Vermont", price: 5.6}
  ]);
  assert.equal(rows.length, 4);
  assert.ok(Number.isNaN(rows[1].price));
  assert.equal(rows[1].date.toISOString().slice(0, 10), "2026-04-06");
});
