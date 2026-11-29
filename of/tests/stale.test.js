import assert from "node:assert/strict";
import {test} from "node:test";
import {ageLabel, daysOld, isStale, vermontToday} from "../docs/stale.js";

const day = s => new Date(`${s}T00:00:00Z`);

test("today is Vermont's day, not UTC's", () => {
  // 11:30 PM in Vermont is already the next day in UTC.
  assert.deepEqual(vermontToday(new Date("2026-11-29T04:30:00Z")), day("2026-11-28"));
  assert.deepEqual(vermontToday(new Date("2026-11-29T05:30:00Z")), day("2026-11-29"));
});

test("a normal day is fresh before and after the 2 PM scrape", () => {
  // Morning: yesterday's price.
  assert.equal(daysOld(day("2026-11-27"), new Date("2026-11-28T14:00:00Z")), 1);
  assert.equal(isStale(1), false);
  // After the scrape: today's price.
  assert.equal(daysOld(day("2026-11-28"), new Date("2026-11-28T20:00:00Z")), 0);
});

test("one missed scrape is stale", () => {
  // Nov 15 was the last price before this month's first gap.
  const days = daysOld(day("2026-11-15"), new Date("2026-11-17T15:00:00Z"));
  assert.equal(days, 2);
  assert.equal(isStale(days), true);
});

test("daylight saving changes don't skew the count", () => {
  assert.equal(daysOld(day("2026-03-07"), new Date("2026-03-09T16:00:00Z")), 2);
  assert.equal(daysOld(day("2026-10-31"), new Date("2026-11-02T16:00:00Z")), 2);
});

test("age labels", () => {
  assert.equal(ageLabel(0), "today");
  assert.equal(ageLabel(1), "yesterday");
  assert.equal(ageLabel(4), "4 days ago");
});
