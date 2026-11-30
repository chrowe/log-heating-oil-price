import assert from "node:assert/strict";
import {test} from "node:test";
import {everyDay, forWindow} from "../docs/average.js";

const day = s => new Date(`${s}T00:00:00Z`);
const rows = list => list.map(([date, price]) => ({date: day(date), price}));
const dates = list => list.map(d => d.date.toISOString().slice(0, 10));

test("adds a blank row for each missing day", () => {
  const days = everyDay(rows([["2023-01-01", 3.0], ["2023-01-04", 3.3]]));
  assert.deepEqual(dates(days), ["2023-01-01", "2023-01-02", "2023-01-03", "2023-01-04"]);
  assert.deepEqual(days.map(d => d.price), [3.0, null, null, 3.3]);
});

test("sorts by date, whatever the row order", () => {
  const days = everyDay(rows([["2023-01-03", 3.2], ["2023-01-01", 3.0], ["2023-01-02", 3.1]]));
  assert.deepEqual(days.map(d => d.price), [3.0, 3.1, 3.2]);
});

test("keeps one row per day, the later one", () => {
  const days = everyDay(rows([["2023-01-01", 3.0], ["2023-01-01", 3.5]]));
  assert.equal(days.length, 1);
  assert.equal(days[0].price, 3.5);
});

test("works across a daylight saving change", () => {
  // UTC dates have no DST, so 2023-03-12 (US spring forward) is one row.
  const days = everyDay(rows([["2023-03-11", 3.0], ["2023-03-13", 3.2]]));
  assert.deepEqual(dates(days), ["2023-03-11", "2023-03-12", "2023-03-13"]);
});

test("no rows gives no days", () => {
  assert.deepEqual(everyDay([]), []);
});

test("forWindow keeps the windowDays - 1 days before the start", () => {
  const days = everyDay(rows([["2023-01-01", 1], ["2023-01-10", 10]]));
  assert.deepEqual(dates(forWindow(days, day("2023-01-05"), 3)), [
    "2023-01-03", "2023-01-04", "2023-01-05", "2023-01-06", "2023-01-07", "2023-01-08", "2023-01-09", "2023-01-10"
  ]);
});
